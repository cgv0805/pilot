"""data 폴더의 CSV 읽기와 쓰기."""
import csv, os
from pathlib import Path
ROOT = Path(os.environ.get('PILOT_DATA') or Path(__file__).resolve().parents[1]/'data')
num = lambda s: None if s in ('', None) else float(s)
def rows(name):
    p = ROOT/(name+'.csv')
    if not p.exists(): return []
    with p.open(encoding='utf-8', newline='') as f: return list(csv.DictReader(f))
def save(name, head, data):
    ROOT.mkdir(exist_ok=True); p = ROOT/(name+'.csv'); t = p.with_suffix('.tmp')
    with t.open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n'); w.writerow(head)
        w.writerows([['' if x is None else format(x, '.10g') if isinstance(x, float) else x for x in r] for r in data])
    t.replace(p)
def load():
    raw = {k: {r['date']: float(r['close']) for r in rows(k)} for k in ('ndx', 'vix')}
    for k in ('QQQ', 'QLD', 'TQQQ'): raw[k] = {r['date']: (float(r['close']), float(r['high']), float(r['adj'])) for r in rows(k)}
    raw['rates'] = {r['date']: {k: num(r[k]) for k in ('m3', 'y2', 'y10', 'baa')} for r in rows('rates')}
    raw['fed'] = {r['date']: tuple(float(r[k]) for k in ('assets', 'tga', 'rrp')) for r in rows('fed')}
    for k in ('sp500_w', 'soxx_w', 'assets_m', 'hy'): raw[k] = rows(k)
    return raw
def dump(raw):
    for k in ('ndx', 'vix'): save(k, ['date', 'close'], sorted(raw[k].items()))
    for k in ('QQQ', 'QLD', 'TQQQ'): save(k, ['date', 'close', 'high', 'adj'], [[d, *x] for d, x in sorted(raw[k].items())])
    save('rates', ['date', 'm3', 'y2', 'y10', 'baa'], [[d, *(x.get(k) for k in ('m3', 'y2', 'y10', 'baa'))] for d, x in sorted(raw['rates'].items())])
    save('fed', ['date', 'assets', 'tga', 'rrp'], [[d, *x] for d, x in sorted(raw['fed'].items())])
    for k in ('sp500_w', 'soxx_w', 'assets_m', 'hy'):
        if raw[k]: save(k, list(raw[k][0]), [list(r.values()) for r in raw[k]])
