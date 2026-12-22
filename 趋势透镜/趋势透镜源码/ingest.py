import csv
import io
import json
import math
import re
from decimal import Decimal
from datetime import date, datetime
from pathlib import Path
from zipfile import ZipFile

import openpyxl
import xlrd

MAX_FILE = 16 * 1024 * 1024
MAX_POINTS = 100000


def text(cell):
    if isinstance(cell, datetime):
        return cell.date().isoformat()
    if isinstance(cell, date):
        return cell.isoformat()
    if isinstance(cell, float) and cell.is_integer():
        return str(int(cell))
    return '' if cell is None else str(cell).strip()


def decode(data):
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        return data.decode('utf-16')
    try:
        return data.decode('utf-8-sig')
    except UnicodeDecodeError:
        return data.decode('gb18030')


def collect(rows):
    result = []
    count = 0
    for row in rows:
        count += len(row)
        if count > 1500000 or len(row) > 4096 or len(result) > MAX_POINTS + 100:
            raise ValueError('表格太大，请拆分文件或移除空白区域的格式。')
        result.append([text(value) for value in row])
    return result


def excel_cell(value, style):
    if isinstance(value, (int, float)) and '%' in style and not ('"%"' in style or '\\%' in style):
        return str(Decimal(str(value)) * 100) + '%'
    return value


def read_file(filename, data, sheet=''):
    if not data or len(data) > MAX_FILE:
        raise ValueError('文件不能为空或超过 16 MB。')
    ext = Path(filename).suffix.lower()
    sheets = ['数据']
    if ext == '.xlsx':
        with ZipFile(io.BytesIO(data)) as archive:
            if sum(info.file_size for info in archive.infolist()) > 96 * 1024 * 1024:
                raise ValueError('工作簿解压后过大，请拆分。')
        book = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True, keep_links=False)
        try:
            sheets = [tab.title for tab in book.worksheets]
            tab = book[sheet or sheets[0]]
            rows = collect([excel_cell(cell.value, cell.number_format or '') for cell in row] for row in tab.rows)
        finally:
            book.close()
    elif ext == '.xls':
        book = xlrd.open_workbook(file_contents=data, on_demand=True, formatting_info=True)
        try:
            sheets = book.sheet_names()
            tab = book.sheet_by_name(sheet or sheets[0])
            def value(cell, rownum, colnum):
                if cell.ctype == xlrd.XL_CELL_DATE:
                    return xlrd.xldate_as_datetime(cell.value, book.datemode)
                if cell.ctype == xlrd.XL_CELL_ERROR:
                    return '#ERROR'
                if cell.ctype == xlrd.XL_CELL_NUMBER:
                    style = book.format_map.get(book.xf_list[tab.cell_xf_index(rownum, colnum)].format_key)
                    return excel_cell(cell.value, style.format_str if style else '')
                return cell.value
            rows = collect([value(cell, index, pos) for pos, cell in enumerate(tab.row(index))] for index in range(tab.nrows))
        finally:
            book.release_resources()
    elif ext in ('.csv', '.tsv'):
        source = decode(data)
        try:
            dialect = csv.Sniffer().sniff(source[:8192], delimiters=',\t;|')
        except csv.Error:
            dialect = 'excel-tab' if ext == '.tsv' else 'excel'
        rows = collect(csv.reader(io.StringIO(source), dialect))
    elif ext == '.json':
        source = json.loads(decode(data))
        if isinstance(source, dict):
            source = source.get('data', source.get('records'))
        if not isinstance(source, list) or not source:
            raise ValueError('JSON 应为非空对象数组或带表头的二维数组。')
        if all(isinstance(row, dict) for row in source):
            fields = list(dict.fromkeys(key for row in source for key in row))
            rows = [fields] + collect([row.get(key) for key in fields] for row in source)
        elif all(isinstance(row, list) for row in source):
            rows = collect(source)
        else:
            raise ValueError('JSON 行结构不一致。')
    else:
        raise ValueError('请选择 xlsx、xls、csv、tsv 或 json 文件。')
    return sheets, rows


def period(value):
    token = re.sub(r'月(?=\d{1,2}日?$)', '-', value.strip().upper())
    token = token.replace('年', '-').replace('月', '').replace('日', '').replace('/', '-').rstrip('-')
    if re.fullmatch(r'\d{8}', token):
        token = f'{token[:4]}-{token[4:6]}-{token[6:]}'
    if re.fullmatch(r'\d{4}', token):
        return '年', token
    match = re.fullmatch(r'(\d{4})-?(?:Q|第)([1-4一二三四])季度?', token) or re.fullmatch(r'(\d{4})-?Q([1-4])', token)
    if match:
        return '季', match[1] + 'Q' + match[2].translate(str.maketrans('一二三四', '1234'))
    match = re.fullmatch(r'(\d{4})-(\d{1,2})[~至—–](?:(\d{4})-)?(\d{1,2})', token)
    if match:
        start = date(int(match[1]), int(match[2]), 1)
        end = date(int(match[3] or match[1]), int(match[4]), 1)
        if end <= start:
            raise ValueError('期间终点应晚于起点')
        return '期间', f'{start:%Y-%m}~{end:%Y-%m}'
    match = re.fullmatch(r'(\d{4})(?:-(\d{1,2})|(\d{2}))(?:-(\d{1,2}))?', token)
    if match:
        point = date(int(match[1]), int(match[2] or match[3]), int(match[4] or 1))
        return ('日', point.isoformat()) if match[4] else ('月', point.strftime('%Y-%m'))
    raise ValueError(f'不能识别时间「{value[:45]}」')


def looks_time(value):
    try:
        period(value)
        return True
    except ValueError:
        return False


def describe(filename, data, sheet='', header=1):
    sheets, rows = read_file(filename, data, sheet)
    if not rows and sheets:
        rows = [[]]
    if not 1 <= header <= len(rows):
        raise ValueError(f'表头行超出范围，共 {len(rows)} 行。')
    names = rows[header - 1]
    columns = [name if name and names.count(name) == 1 else f'{name or "列"} [{index+1}]' for index, name in enumerate(names)]
    def guess(pattern):
        return next((col for col in columns if re.fullmatch(pattern, col, re.I)), '')
    times = [col for col in columns if looks_time(col)]
    mapping = dict(sheet=sheet or sheets[0], header=header, layout='wide' if times else 'long',
                   entity=guess('地区|省份?|对象|地区名称|名称|城市|区服|服务器|entity|region|name|object|id'),
                   time=guess('时间|年度?|年份|日期|月份?|周期|统计期|time|period|date|year|month'),
                   value=guess('数量|数值|值|金额|value|amount|count'), metricCol=guess('指标|指标名称|metric'),
                   unitCol=guess('单位|unit'), scopeCol=guess('口径|统计口径|scope'), sourceCol=guess('来源|source'),
                   metric=Path(filename).stem, unit='', scope='', source='', denominator='', times=times)
    if not mapping['entity'] and times:
        mapping['entity'] = next((col for col in columns if col not in times), '')
    if not times and not mapping['value']:
        choices = [col for col in columns if col not in mapping.values()]
        if len(choices) == 1:
            mapping['value'] = choices[0]
    return dict(sheets=sheets, columns=columns, preview=rows[header:header+6], mapping=mapping, size=len(rows)-header), rows[header:]


def number(value):
    if value.lower() in ('', '-', '--', '—', '…', '...', 'na', 'n/a', 'null', 'nan', '..'):
        return None
    if ',' in value and not re.fullmatch(r'[+-]?\d{1,3}(,\d{3})+(\.\d+)?', value):
        raise ValueError('数字分组不合法：' + value[:40])
    result = float(value.replace(',', '').rstrip('%‰'))
    if not math.isfinite(result):
        raise ValueError('数值超出范围')
    return result


def normalize(filename, data, options):
    info, rows = describe(filename, data, options.get('sheet', ''), int(options.get('header', 1)))
    mapping = {**info['mapping'], **options}
    indices = {col: index for index, col in enumerate(info['columns'])}
    wide = mapping['layout'] == 'wide'
    fields = mapping['times'] if wide else [mapping['value']]
    required = fields + ([] if wide else [mapping['time']])
    required += [mapping[key] for key in ('entity', 'metricCol', 'unitCol', 'scopeCol', 'sourceCol', 'denominator') if mapping.get(key)]
    if not fields or any(key not in indices for key in required):
        raise ValueError('请检查列映射，宽表至少要选择一个有效时间列。')
    if len(indices) != len(info['columns']):
        raise ValueError('表头有重名，请重命名后再导入。')
    points, duplicates, missing = {}, 0, 0
    implicit_units = {}
    if not mapping['unitCol'] and not mapping['unit'] and not mapping.get('denominator'):
        for row in rows:
            metric_index = indices.get(mapping['metricCol'], len(row))
            metric = row[metric_index] if metric_index < len(row) else mapping['metric'].strip()
            for col in fields:
                raw = row[indices[col]] if indices[col] < len(row) else ''
                if raw.endswith(('%', '‰')):
                    implicit_units.setdefault(metric, raw[-1])
    for rownum, row in enumerate(rows, int(mapping['header']) + 1):
        if not any(row):
            continue
        def cell(col):
            return row[indices[col]] if indices[col] < len(row) else ''
        def field(key, fallback):
            return cell(mapping[key]) if mapping.get(key) else fallback
        entity = field('entity', '整体')
        metric = field('metricCol', mapping['metric'].strip())
        unit = field('unitCol', mapping['unit'].strip() or implicit_units.get(metric, ''))
        scope = field('scopeCol', mapping['scope'].strip())
        if not entity or not metric:
            raise ValueError(f'第 {rownum} 行的对象或指标为空。')
        for col in fields:
            try:
                freq, stamp = period(col if wide else field('time', ''))
                raw = cell(col)
                value = number(raw)
                if mapping.get('denominator'):
                    divisor = number(field('denominator', ''))
                    raw += ' ÷ ' + field('denominator', '') + ' × 100'
                    value = value * 100 / divisor if value is not None and divisor else None
                    if value is not None and not math.isfinite(value):
                        raise ValueError('比率超出范围')
                    unit = '%'
                elif raw.endswith(('%', '‰')):
                    if unit and unit != raw[-1]:
                        raise ValueError('数值后缀与所选单位不符')
                    unit = raw[-1]
            except ValueError as error:
                raise ValueError(f'第 {rownum} 行「{col}」：{error}') from error
            key = (metric, unit, scope, freq, entity, stamp)
            if key in points:
                if points[key][6] != value:
                    raise ValueError(f'第 {rownum} 行与第 {points[key][7]} 行冲突：{entity} / {metric} / {stamp}。请核对口径。')
                duplicates += 1
                continue
            missing += value is None
            points[key] = [*key, value, rownum, col, raw, field('sourceCol', '')]
            if len(points) > MAX_POINTS:
                raise ValueError('单个快照最多 10 万个观测，请拆分文件。')
    if len(points) <= missing:
        raise ValueError('未读到有效数值。请检查表头、映射或公式缓存。')
    return mapping, list(points.values()), dict(duplicates=duplicates, blanks=missing, valid=len(points)-missing)
