import io
import re

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from store import ASSETS, dump


def html_report(result):
    static = ASSETS / 'static'
    css = (static / 'app.css').read_text('utf-8')
    script = (static / 'app.js').read_text('utf-8')
    script = re.sub('</script', r'<\\/script', script, flags=re.I)
    payload = dump(result).replace('<', r'\u003c')
    return (f'<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>趋势透镜 · 离线报告</title><style>{css}</style><body><div id="root"></div>'
            f'<script>window.REPORT={payload};</script><script>{script}</script></body></html>').encode()


def excel_report(result):
    workbook = Workbook(write_only=True)
    metric, unit, scope, freq = result['descriptor']
    version = result['version']
    dates = result['dates']
    point = {'‰': '千分点', '%': '百分点'}.get(unit, unit)
    heading = Font(name='Microsoft YaHei', bold=True, color='FFFFFF', size=10)
    tint = PatternFill('solid', fgColor='173753')
    positive = Font(name='Microsoft YaHei', color='007868', size=10)
    negative = Font(name='Microsoft YaHei', color='C34524', size=10)

    def append(sheet, values, header=False, colored=()):
        cells = []
        for index, value in enumerate(values):
            cell = WriteOnlyCell(sheet, value=value)
            if isinstance(value, str):
                cell.data_type = 's'
            if header:
                cell.font = heading
                cell.fill = tint
            elif isinstance(value, (float, int)):
                if isinstance(value, float) and not value.is_integer():
                    cell.number_format = '#,##0.00####'
                elif isinstance(value, float):
                    cell.number_format = '#,##0'
                if index in colored and value != 0:
                    cell.font = positive if value > 0 else negative
            cells.append(cell)
        sheet.append(cells)

    def create(title, headers, widths, count):
        sheet = workbook.create_sheet(title)
        sheet.freeze_panes = 'B2'
        sheet.sheet_view.showGridLines = False
        for index, width in enumerate(widths, 1):
            sheet.column_dimensions[get_column_letter(index)].width = width
        sheet.row_dimensions[1].height = 24
        sheet.auto_filter.ref = f'A1:{get_column_letter(len(headers))}{count+1}'
        append(sheet, headers, True)
        return sheet

    rows = result['rows']
    label = '同比差' if result['options'].get('compare') == 'year' else '相邻期差'
    summary = create('区间对比', ['对象', '期初 '+dates[0], '期末 '+dates[-1], f'区间差 ({point})', '区间增幅 (%)',
                            f'{label} ({point})', '同比 (%)', '环比 (%)', '期初=100', '期末排名'],
                     [25, 25, 25, 21, 18, 22, 16, 16, 16, 14], len(rows))
    detail = create('逐期明细', ['对象', '时间', f'原值 ({unit})', '区间差', '区间增幅 (%)', label, '上期值', '上年同期值',
                             '同比 (%)', '环比 (%)', '期初=100', '排名', '原始行', '原始列', '原文或算式', '来源'],
                    [25, 23, 18, 15, 18, 16, 15, 15, 15, 15, 16, 12, 12, 21, 26, 70], len(rows)*len(dates))
    for row in rows:
        append(summary, [row['name'], row['raw'][0]] + [row[key][-1] for key in
               ('raw', 'delta', 'growth', 'recent', 'yoy', 'mom', 'index', 'rank')], colored=(3, 4, 5, 6, 7))
        for index, stamp in enumerate(dates):
            source = row['details'][index] or [None, None, None, None, None]
            append(detail, [row['name'], stamp] + [row[key][index] for key in
                   ('raw', 'delta', 'growth', 'recent', 'prior', 'annual', 'yoy', 'mom', 'index', 'rank')]
                   + source[1:4] + [source[4] or version['mapping']['source']], colored=(3, 4, 5, 8, 9))
    notes = [('数据集', result['title']), ('指标', metric), ('单位', unit), ('口径', scope), ('频率', freq),
             ('快照', version['rev']), ('导入时间', version['stamp']), ('文件', version['file']),
             ('来源', version['mapping']['source']), ('工作表', version['mapping']['sheet']), ('SHA-256', version['hash']),
             ('公式版本', result['formula']), ('区间差', '本期减期初；区间增幅为区间差除以期初，乘 100。'),
             ('同比 / 环比', '分别与上年同期 / 上一期比较；相对变化以百分数值列示。缺失或分母为 0 时留空。'),
             ('排名', '对象筛选后、规则筛选前的逐期原值降序密集排名。'), ('查询条件', dump(result['options']))]
    sheet = create('来源与口径', ['项目', '内容'], [22, 100], len(notes))
    for pair in notes:
        append(sheet, pair)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def export(result, kind):
    if kind == 'xlsx':
        return excel_report(result)
    if kind == 'html':
        return html_report(result)
    if kind == 'json':
        return dump(result).encode()
    raise ValueError('请使用 xlsx、html 或 json。')
