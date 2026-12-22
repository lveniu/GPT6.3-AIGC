from collections import Counter
from datetime import date, timedelta
from math import isfinite


def shift(stamp, freq, steps, year=False):
    try:
        if year:
            shifted = '~'.join(f'{int(part[:4]) + steps:04}{part[4:]}' for part in stamp.split('~'))
            if freq == '日':
                date.fromisoformat(shifted)
            return shifted
        if freq == '年':
            return str(int(stamp) + steps)
        if freq == '日':
            return (date.fromisoformat(stamp) + timedelta(days=steps)).isoformat()
        if freq in ('月', '季'):
            count = 12 if freq == '月' else 4
            carry, ordinal = divmod(int(stamp[5:]) - 1 + steps, count)
            return f'{int(stamp[:4]) + carry:04}' + (f'-{ordinal+1:02}' if count == 12 else f'Q{ordinal+1}')
    except (ValueError, OverflowError):
        return None
    return None


def length(stamp):
    if '~' not in stamp:
        return 1
    start, end = stamp.split('~')
    return (int(end[:4]) - int(start[:4])) * 12 + int(end[5:]) - int(start[5:]) + 1


def subtract(current, base):
    if current is None or base is None:
        return None
    result = current - base
    return round(result, 12) if isfinite(result) and abs(result) > 1e-10 else (result if isfinite(result) else None)


def relative(current, base, offset=100):
    if current is None or not base:
        return None
    result = current / base * 100 - offset
    return round(result, 10) if isfinite(result) else None


def analyze(records, descriptor, options):
    metric, unit, scope, freq = descriptor
    series = {}
    for entity, stamp, value, row, col, raw, source in records:
        series.setdefault(entity, {})[stamp] = [value, row, col, raw, source]
    entities = sorted(series)
    if not entities:
        raise ValueError('该版本没有所选指标，请重新选择。')
    selection = set(options.get('entities') or entities)
    chosen = [name for name in entities if name in selection]
    if not chosen:
        raise ValueError('所选对象在此版本中均不存在，请重选。')
    observed = sorted({stamp for points in series.values() for stamp in points})
    periods = observed
    if freq != '期间':
        periods = [observed[0]]
        while periods[-1] < observed[-1]:
            if len(periods) >= 10000:
                raise ValueError('时间跨度超过 1 万期，请先拆分。')
            periods.append(shift(periods[-1], freq, 1))
    first, last = options.get('start') or periods[0], options.get('end') or periods[-1]
    window = int(options.get('window') or 0)
    if window > 0:
        coverage = Counter(stamp for entity in chosen for stamp, point in series[entity].items() if point[0] is not None)
        full = [index for index, stamp in enumerate(periods) if coverage[stamp] == len(chosen)]
        if not full:
            raise ValueError('所选对象没有共同完整期，请切换固定区间。')
        last, first = periods[full[-1]], periods[max(0, full[-1]-window+1)]
    if first not in periods or last not in periods or first > last:
        raise ValueError('时间范围与当前版本不匹配，请重选区间。')
    dates = periods[periods.index(first):periods.index(last)+1]
    if len(dates) * len(chosen) > 120000:
        raise ValueError('对比矩阵过大，请缩小范围。')
    compare = options.get('compare', 'prev')
    previous = [shift(stamp, freq, -1) for stamp in dates]
    yearly = [shift(stamp, freq, -1, True) for stamp in dates]
    results = []
    for entity in chosen:
        points = series[entity]
        def value(stamp):
            return points[stamp][0] if stamp in points else None
        base = value(first)
        values = [value(stamp) for stamp in dates]
        previous_values = [value(stamp) for stamp in previous]
        yearly_values = [value(stamp) for stamp in yearly]
        ref = yearly_values if compare == 'year' else previous_values
        delta = [subtract(num, base) if length(stamp) == length(first) else None for num, stamp in zip(values, dates)]
        recent = [subtract(num, prior) for num, prior in zip(values, ref)]
        tail = recent[-1]
        turns = [old * new < 0 if old is not None and new is not None else False for old, new in zip(recent, recent[1:])]
        streak = 0
        for num in reversed(recent):
            if num is None or num >= 0:
                break
            streak += 1
        flags = []
        if (delta[-1] or 0) > 0 and (tail or 0) < 0:
            flags.append('reverse')
        if streak >= int(options.get('streak') or 3):
            flags.append('fall')
        if turns and turns[-1] and sum(turns) == 1:
            flags.append('turn')
        results.append(dict(name=entity, raw=values, delta=delta, recent=recent,
                            growth=[relative(num, base) if diff is not None else None for num, diff in zip(values, delta)],
                            index=[relative(num, base, 0) if diff is not None else None for num, diff in zip(values, delta)],
                            yoy=[relative(num, prior) for num, prior in zip(values, yearly_values)],
                            mom=[relative(num, prior) for num, prior in zip(values, previous_values)],
                            rank=[None]*len(dates), flags=flags, streak=streak,
                            details=[points.get(stamp) for stamp in dates], prior=previous_values, annual=yearly_values))
    for index in range(len(dates)):
        values = {item['raw'][index] for item in results if item['raw'][index] is not None}
        ranks = {num: rank for rank, num in enumerate(sorted(values, reverse=True), 1)}
        for item in results:
            item['rank'][index] = ranks.get(item['raw'][index])
    counts = {flag: sum(flag in item['flags'] for item in results) for flag in ('reverse', 'fall', 'turn')}
    counts.update(total=len(results), rising=sum((item['delta'][-1] or 0) > 0 for item in results),
                  intervalValid=sum(item['delta'][-1] is not None for item in results),
                  recentValid=sum(item['recent'][-1] is not None for item in results),
                  bothValid=sum(item['delta'][-1] is not None and item['recent'][-1] is not None for item in results),
                  latest=sum((item['recent'][-1] or 0) > 0 for item in results),
                  missing=sum(item['raw'].count(None) for item in results))
    rule = options.get('rule')
    def keep(item):
        if not rule:
            return True
        if rule == 'custom':
            num = item[options.get('field') or 'delta'][-1]
            limit = float(options.get('threshold') or 0)
            return num is not None and (num < limit if options.get('op') == '<' else num > limit)
        return rule in item['flags']
    return dict(descriptor=descriptor, periods=periods, dates=dates, entities=entities, previous=previous, yearly=yearly,
                counts=counts, rows=[item for item in results if keep(item)], options=options, formula='1.0')
