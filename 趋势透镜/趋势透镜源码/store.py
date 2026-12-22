import hashlib
import json
from pathlib import Path
from uuid import uuid4

import duckdb

from analysis import analyze
from ingest import normalize

ASSETS = Path(__file__).resolve().parent
PORTAL = 'https://data.stats.gov.cn/dg/website/page.html#/pc/national/fsYearData'


def dump(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def changes(before, after):
    old = {tuple(row[:6]): row[6] for row in before if row[6] is not None}
    new = {tuple(row[:6]): row[6] for row in after if row[6] is not None}
    counts = dict(added=0, revised=0, removed=0)
    examples = {key: [] for key in counts}
    for key in sorted(old.keys() | new.keys()):
        if old.get(key) == new.get(key):
            continue
        category = 'added' if key not in old else 'removed' if key not in new else 'revised'
        counts[category] += 1
        if len(examples[category]) < 10:
            examples[category].append([*key, old.get(key), new.get(key)])
    return {**counts, 'examples': examples}


class Store:
    def __init__(self, directory):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.db = duckdb.connect(str(self.directory / 'trendlens.duckdb'), config={'threads': 2})
        self.db.execute('''CREATE TABLE IF NOT EXISTS snapshots (
            dataset VARCHAR, rev INTEGER, title VARCHAR, filename VARCHAR, digest VARCHAR,
            mapping VARCHAR, payload BLOB, stamp TIMESTAMP DEFAULT current_timestamp, PRIMARY KEY(dataset, rev));
            CREATE TABLE IF NOT EXISTS observations (
            dataset VARCHAR, rev INTEGER, metric VARCHAR, unit VARCHAR, scope VARCHAR, freq VARCHAR,
            entity VARCHAR, period VARCHAR, amount DOUBLE, rownum INTEGER, colname VARCHAR, original VARCHAR, refurl VARCHAR);
            CREATE TABLE IF NOT EXISTS presets (title VARCHAR PRIMARY KEY, options VARCHAR)''')
        self.seed()

    def seed(self):
        for key, name, unit, scope in [('population', '常住人口', '万人', '年末常住人口'),
                                       ('birthrate', '出生率', '‰', '年度人口出生率'),
                                       ('retail', '社会消费品零售额', '亿元', '')]:
            if self.latest(key):
                continue
            file = ASSETS / 'samples' / (name + '.csv')
            source = '国家统计局 · ' + (PORTAL if scope else '社会消费品零售总额月报（原文见各数据点）')
            self.import_file(file.name, file.read_bytes(), name, dict(metric=name, unit=unit, scope=scope, source=source), key, 0, True)
            if key != 'retail':
                preset = dict(dataset=key, window=11 if key == 'population' else 10, compare='prev',
                              chart='line' if key == 'population' else 'heat', mode='delta' if key == 'population' else 'recent',
                              rule='reverse' if key == 'population' else '', descriptor=[name, unit, scope, '年'])
                self.save('长期增加 · 最近下降' if key == 'population' else '出生率 · 逐年变化', preset)

    def latest(self, dataset):
        return self.db.execute('SELECT coalesce(max(rev),0) FROM snapshots WHERE dataset=?', [dataset]).fetchone()[0]

    def save(self, name, options):
        if not name.strip() or not self.latest(options.get('dataset')):
            raise ValueError('请指定模板名称和已有数据集。')
        self.db.execute('INSERT OR REPLACE INTO presets VALUES (?,?)', [name.strip(), dump(options)])

    def library(self):
        datasets = {}
        for key, rev, title, filename, digest, mapping, stamp in self.db.execute('''
            SELECT dataset,rev,title,filename,digest,mapping,strftime(stamp,'%Y-%m-%d %H:%M:%S')
            FROM snapshots ORDER BY stamp,rev''').fetchall():
            descriptors = self.db.execute('''SELECT metric,unit,scope,freq FROM observations WHERE dataset=? AND rev=?
                GROUP BY ALL ORDER BY count(*) DESC,metric,unit,scope,freq''', [key, rev]).fetchall()
            datasets.setdefault(key, dict(id=key, title=title, versions=[]))['versions'].insert(0,
                dict(rev=rev, file=filename, hash=digest, mapping=json.loads(mapping), stamp=stamp, descriptors=descriptors))
        presets = [dict(title=name, options=json.loads(config)) for name, config in self.db.execute('SELECT * FROM presets ORDER BY title').fetchall()]
        return dict(datasets=list(datasets.values()), presets=presets, path=str(self.directory))

    def original(self, dataset, rev):
        record = self.db.execute('SELECT filename,payload FROM snapshots WHERE dataset=? AND rev=?', [dataset, rev]).fetchone()
        if record is None:
            raise ValueError('找不到原始文件。')
        return record

    def import_file(self, filename, data, title, options, dataset='', expected=0, commit=False):
        if not title.strip():
            raise ValueError('数据集名称不能为空。')
        mapping, rows, stats = normalize(filename, data, options)
        digest = hashlib.sha256(data).hexdigest()
        active = self.latest(dataset) if dataset else 0
        if expected != active:
            raise ValueError('版本已更新，请关闭导入窗口并重新预览。')
        if not dataset:
            for key, metadata in self.db.execute('SELECT dataset,mapping FROM snapshots WHERE digest=?', [digest]).fetchall():
                if json.loads(metadata) == mapping:
                    return dict(duplicate=True, dataset=key, rev=self.latest(key), **stats)
            if self.db.execute('SELECT 1 FROM snapshots WHERE title=?', [title.strip()]).fetchone():
                raise ValueError('已有同名数据集，请改名或使用「刷新数据」。')
            dataset = uuid4().hex
        before, changed_fields = [], []
        if active:
            title, old_hash, metadata = self.db.execute('SELECT title,digest,mapping FROM snapshots WHERE dataset=? AND rev=?', [dataset, active]).fetchone()
            old_mapping = json.loads(metadata)
            if old_hash == digest and old_mapping == mapping:
                return dict(duplicate=True, dataset=dataset, rev=active, **stats)
            changed_fields = [key for key in mapping if mapping[key] != old_mapping.get(key)]
            before = self.db.execute('SELECT metric,unit,scope,freq,entity,period,amount FROM observations WHERE dataset=? AND rev=?', [dataset,active]).fetchall()
        rev = active + 1
        summary = dict(dataset=dataset, rev=rev, changed=changed_fields, hash=digest, **stats, **changes(before,rows))
        if not commit:
            return summary
        self.db.begin()
        try:
            self.db.execute('INSERT INTO snapshots(dataset,rev,title,filename,digest,mapping,payload) VALUES (?,?,?,?,?,?,?)',
                            [dataset, rev, title.strip(), filename, digest, dump(mapping), data])
            self.db.execute('''INSERT INTO observations SELECT ?,?,
                value->>0,value->>1,value->>2,value->>3,value->>4,value->>5,
                (value->>6)::DOUBLE,(value->>7)::INTEGER,value->>8,value->>9,value->>10
                FROM json_each(?::JSON)''', [dataset, rev, dump(rows)])
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return summary

    def query(self, options):
        dataset = options['dataset']
        library = self.library()
        target = next((item for item in library['datasets'] if item['id'] == dataset), None)
        if target is None:
            raise ValueError('找不到数据集。')
        rev = options.get('rev') or target['versions'][0]['rev']
        version = next((item for item in target['versions'] if item['rev'] == rev), None)
        if version is None:
            raise ValueError('找不到快照版本。')
        descriptor = options.get('descriptor') or version['descriptors'][0]
        records = self.db.execute('''SELECT entity,period,amount,rownum,colname,original,refurl FROM observations
            WHERE dataset=? AND rev=? AND metric=? AND unit=? AND scope=? AND freq=? ORDER BY rownum''',
            [dataset, rev, *descriptor]).fetchall()
        result = dict(title=target['title'], version=version, **analyze(records, descriptor, options))
        if rev > 1 and options.get('rule'):
            previous = self.db.execute('''SELECT entity,period,amount,rownum,colname,original,refurl FROM observations
                WHERE dataset=? AND rev=? AND metric=? AND unit=? AND scope=? AND freq=? ORDER BY rownum''',
                [dataset, rev - 1, *descriptor]).fetchall()
            try:
                prior = analyze(previous, descriptor, options)
            except ValueError as error:
                result['changeNote'] = f'V{rev - 1} 不可比较：{error}'
            else:
                old = {row['name'] for row in prior['rows']}
                new = {row['name'] for row in result['rows']}
                result['changeNote'] = (f'相较 V{rev - 1}，进入：' + ('、'.join(sorted(new - old)) or '无')
                                        + '；退出：' + ('、'.join(sorted(old - new)) or '无'))
        return result
