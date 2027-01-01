"""공개 자료 수집. 자료마다 예비 경로가 있고, 실패하면 저장된 값을 지키며 이유를 남긴다."""
import csv, io, json, os, re, time, urllib.parse, urllib.request, zipfile
from datetime import datetime, timezone
from . import cal
# 프로그램임을 밝힌다. 브라우저인 척하면 FRED가 응답을 멈춘다 (2027-01-01 실제 실행에서 확인).
UA = 'pilot-dashboard/1.0 (+https://github.com/cgv0805/pilot)'
SLOW = {}  # 이번 실행에서 두 번 멈춘 곳은 더 기다리지 않는다

def get(url, tries=3, binary=False, timeout=20, accept='*/*'):
    err = None; host = urllib.parse.urlsplit(url).netloc
    for i in range(tries):
        if SLOW.get(host, 0) >= 2: err = err or RuntimeError('응답 없음'); break
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': accept})
            with urllib.request.urlopen(req, timeout=timeout) as r: b = r.read()
            return b if binary else b.decode('utf-8', 'replace')
        except Exception as e:
            err = e
            if isinstance(e, TimeoutError) or 'timed out' in str(e): SLOW[host] = SLOW.get(host, 0) + 1
            if i < tries-1: time.sleep((15 if '429' in str(e) else 3)*(i+1))
    raise RuntimeError(f'{host}: {type(err).__name__} {err}'[:160])

def epoch(day): return int(datetime.fromisoformat(day+'T00:00:00+00:00').timestamp())

def parse_yahoo(text, ticker, target):
    """마감된 날짜만 남긴다. 장중 가격은 종가로 쓰지 않는다."""
    from zoneinfo import ZoneInfo
    r = json.loads(text)['chart']['result'][0]; m = r['meta']
    if m['symbol'] != ticker: raise ValueError('종목 불일치')
    q = r['indicators']['quote'][0]; a = (r['indicators'].get('adjclose') or [{}])[0].get('adjclose') or q['close']
    tz = ZoneInfo(m['exchangeTimezoneName']); out = {}
    for t, c, h, x in zip(r['timestamp'], q['close'], q['high'], a):
        d = datetime.fromtimestamp(t, tz).date().isoformat()
        if d <= target and c and x and c > 0: out[d] = (float(c), float(max(h or c, c)), float(x))
    at = datetime.fromtimestamp(m['regularMarketTime'], timezone.utc)
    if target in out and at.astimezone(cal.NY).date().isoformat() == target and at < cal.close_time(target): del out[target]
    return out

def yahoo(ticker, start, target):
    err = None
    for host in ('query1', 'query2'):
        try:
            u = f'https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?period1={epoch(start)}&period2={epoch(cal.shift(target, 2))}&interval=1d&events=div%2Csplits'
            return parse_yahoo(get(u, 2), ticker, target)
        except Exception as e: err = e
    raise RuntimeError(f'Yahoo {ticker}: {err}')

def parse_fred(text):
    out = {}
    for line in text.strip().splitlines()[1:]:
        p = line.split(',')
        if len(p) == 2 and re.fullmatch(r'\d{4}-\d\d-\d\d', p[0]):
            try: out[p[0]] = float(p[1])
            except ValueError: pass
    if not out: raise ValueError('FRED 응답이 비어 있음')
    return out

def fred(sid, start):
    try: return parse_fred(get(f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}'))
    except Exception:
        key = os.environ.get('FRED_API_KEY')  # 선택: 무료 키가 있으면 공식 API를 예비로 쓴다
        if not key: raise
        j = json.loads(get(f'https://api.stlouisfed.org/fred/series/observations?series_id={sid}&observation_start={start}&file_type=json&api_key={key}'))
        return {o['date']: float(o['value']) for o in j['observations'] if o['value'] != '.'}

def parse_cboe(text):
    out = {}
    for r in csv.reader(io.StringIO(text)):
        m = re.fullmatch(r'(\d\d)/(\d\d)/(\d{4})', r[0]) if len(r) >= 5 else None
        if m: out[f'{m[3]}-{m[1]}-{m[2]}'] = float(r[4])
    if len(out) < 100: raise ValueError('Cboe 형식')
    return out

def parse_naver(text, target):
    f = lambda v: float(str(v).replace(',', '')); out = {}
    for r in json.loads(text):
        d = r['localTradedAt'][:10]
        if r['stockExchangeType']['nationCode'] == 'USA' and d <= target and cal.is_session(d) and datetime.fromisoformat(r['localTradedAt']) >= cal.close_time(d):
            c = f(r['closePrice']); out[d] = (c, max(c, f(r['highPrice'])), c)
    if not out: raise ValueError('네이버 응답이 비어 있음')
    return out

def naver(path, target): return parse_naver(get(f'https://api.stock.naver.com/{path}/price?pageSize=20&page=1', 2), target)

def parse_analysis(text, target):
    j = json.loads(text)
    if j['status'] != 200: raise ValueError('응답 상태')
    return {r['t']: (float(r['c']), max(float(r['c']), float(r['h'])), float(r['a'])) for r in j['data'] if r['t'] <= target}

def analysis(symbol, target): return parse_analysis(get(f'https://api.stockanalysis.com/api/symbol/e/{symbol}/history?range=5Y', 2), target)

def parse_h41(html):
    """연준 H.4.1 원문. FRED가 막혔을 때 쓴다. (날짜, 자산, 재무부 계좌, 역레포) 백만 달러"""
    def cell(i):
        m = re.search(rf'<t[dh]\b[^>]*\bid=["\']{i}["\'][^>]*>(.*?)</t[dh]>', html, re.S | re.I)
        if not m: raise ValueError('H.4.1 칸 ' + i)
        return re.sub(r'\s+', ' ', re.sub(r'<[^>]*>|&nbsp;|&#160;|&#x0*a0;', ' ', m[1], flags=re.I)).strip()
    day = datetime.strptime(cell('t7h1c3').replace('.', ''), '%A %b %d, %Y').date()
    def amount(row, label):
        if not re.match(label, cell(row+'c1'), re.I): raise ValueError('H.4.1 행 ' + row)
        return float(cell(row+'c3').replace(',', ''))
    if day.weekday() != 2 or cell('t8h1c3') != cell('t7h1c3'): raise ValueError('H.4.1 날짜')
    return day.isoformat(), amount('t7r25', 'Total assets$'), amount('t8r7', r'U\.S\. Treasury, General Account'), amount('t8r3', 'Reverse repurchase agreements')

def parse_treasury(xml):
    out = {}
    for row in re.findall(r'<m:properties\b[^>]*>(.*?)</m:properties>', xml, re.S):
        d = re.search(r'<d:NEW_DATE\b[^>]*>(\d{4}-\d\d-\d\d)', row)
        v = {k: re.search(rf'<d:BC_{t}\b[^>]*>\s*([-\d.]+)\s*<', row) for k, t in (('m3', '3MONTH'), ('y2', '2YEAR'), ('y10', '10YEAR'))}
        if d and all(v.values()): out[d[1]] = {k: float(x[1]) for k, x in v.items()}
    return out

def treasury(year):
    return parse_treasury(get(f'https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={year}'))

def parse_gli(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z: rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), 'utf-8-sig')))
    h = rows[0]; r = next(r for r in rows if r[h.index('Series')] == 'Q:USD:3P:N:A:I:B:771')
    return {q.replace('-', ''): float(x) for q, x in zip(h, r) if re.fullmatch(r'\d{4}-Q\d', q) and x}

def gli(): return parse_gli(get('https://data.bis.org/static/bulk/WS_GLI_csv_col.zip', binary=True, timeout=60))

# ---------- 저장된 자료에 합치기 ----------
def missing(have, target, back=0):
    day = max(d for d in have if d <= target); out = []
    while day < target:
        day = cal.step(day); out.append(day)
    return out

def merge_close(have, sources, target, tol=.0005):
    """신호용 종가. 빈 날짜만 채우고, 이미 저장된 과거는 고치지 않는다. 두 출처가 다르면 알린다."""
    notes = []; used = None
    for name, load in sources:
        need = missing(have, target)
        if not need: break
        try: got = load(cal.shift(need[0], -12))
        except Exception as e: notes.append(str(e)); continue
        bad = [d for d in got if d in have and abs(got[d]/have[d]-1) > tol]
        if bad: notes.append(f'{name} 값 불일치 {bad[-1]}'); continue
        for d in need:
            if d not in got: break
            have[d] = got[d]; used = name
    return used, notes, missing(have, target)

def merge_etf(have, got, target):
    """수정종가는 배당과 분할 때 과거까지 바뀐다. 겹치는 첫날의 비율로 옛 값을 맞춘다."""
    common = sorted(set(have) & set(got))
    if not common: raise ValueError('겹치는 날짜 없음')
    d0 = common[0]; day = d0
    while day < max(got):
        day = cal.step(day)
        if day not in got: raise ValueError('거래일 누락 ' + day)
    kc, ka = got[d0][0]/have[d0][0], got[d0][2]/have[d0][2]
    old = {d: (x[0]*kc, x[1]*kc, x[2]*ka) for d, x in have.items() if d < d0}
    have.clear(); have.update(old); have.update({d: x for d, x in got.items() if d >= d0})

def check_factors(raw, days):
    for p, d in zip(days, days[1:]):
        if all(d in raw[k] and p in raw[k] for k in ('QQQ', 'QLD', 'TQQQ')):
            q, l, t = (raw[k][d][2]/raw[k][p][2]-1 for k in ('QQQ', 'QLD', 'TQQQ'))
            if abs(l-2*q) > .05 or abs(t-3*q) > .07: return d
    return None

def week_rows(daily, target):
    w = {}
    for d in sorted(daily):
        if '2008-01-01' <= d <= target: w[cal.D(d).isocalendar()[:2]] = dict(date=d, close=round(daily[d][0], 4))
    return list(w.values())

def update(raw, now=None):
    """한 번의 갱신. (상태표, 알림)을 돌려준다."""
    target = cal.last_closed(now); rep = []; today = target
    def note(name, ok, last, src, msg=''): rep.append(dict(name=name, ok=ok, last=last, source=src, note=msg))
    f = lambda sid: (lambda s: fred(sid, s))
    y = lambda t: (lambda s: {d: x[0] for d, x in yahoo(t, s, target).items()})
    used, n, miss = merge_close(raw['ndx'], [('Yahoo Finance', y('^NDX')), ('네이버', lambda s: {d: x[0] for d, x in naver('index/.NDX', target).items()}), ('FRED', f('NASDAQ100'))], target)
    note('나스닥100', not miss, max(raw['ndx']), used or '저장값', '; '.join(n) if miss else '')
    used, n, miss = merge_close(raw['vix'], [('Cboe', lambda s: parse_cboe(get('https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv'))), ('Yahoo Finance', y('^VIX')), ('네이버', lambda s: {d: x[0] for d, x in naver('index/.VIX', target).items()}), ('FRED', f('VIXCLS'))], target, .003)
    note('VIX', not miss, max(raw['vix']), used or '저장값', '; '.join(n) if miss else '')
    for k in ('QQQ', 'QLD', 'TQQQ'):
        msg, src = '', '저장값'
        if missing(raw[k], target):
            try: merge_etf(raw[k], yahoo(k, cal.shift(target, -420), target), target); src = 'Yahoo Finance'
            except Exception as e:
                msg = str(e)
                try: merge_etf(raw[k], {d: x for d, x in analysis(k, target).items() if d >= cal.shift(target, -420)}, target); src = 'Stock Analysis'
                except Exception as e1:
                    try:
                        g = naver('stock/' + dict(QQQ='QQQ.O', QLD='QLD', TQQQ='TQQQ.O')[k], target)
                        for d in missing(raw[k], target):
                            p = raw[k][cal.step(d, -1)]
                            if d not in g: break
                            raw[k][d] = (g[d][0], g[d][1], g[d][0]*p[2]/p[0]); src = '네이버'
                    except Exception as e2: msg += f' / {e1} / {e2}'
        miss = missing(raw[k], target); note(k, not miss, max(raw[k]), src, msg if miss else '')
    days = sorted(raw['QQQ'])[-8:]; bad = check_factors(raw, days)
    if bad: note('ETF 등락률 검사', False, bad, '', '2배·3배 ETF 등락이 QQQ와 맞지 않음')
    # 금리: 재무부와 FRED를 함께 받아 빈칸을 채운다
    R = raw['rates']; src = []; errs = []
    start = cal.shift(max(d for d, x in R.items() if x.get('y2') is not None), -12)
    for yr in sorted({start[:4], target[:4]}):
        try:
            for d, x in treasury(yr).items():
                if d >= start: R.setdefault(d, {}); R[d].update({k: v for k, v in x.items() if R[d].get(k) is None})
            src.append('미 재무부')
        except Exception as e: errs.append(str(e))
    for k, sid in (('m3', 'DGS3MO'), ('y2', 'DGS2'), ('y10', 'DGS10'), ('baa', 'BAA10Y')):
        try:
            for d, x in fred(sid, start).items():
                R.setdefault(d, {})
                if R[d].get(k) is None: R[d][k] = x
            src.append('FRED')
        except Exception as e: errs.append(str(e))
    need = cal.step(target, -1); last = max(d for d, x in R.items() if all(x.get(k) is not None for k in ('m3', 'y2', 'y10')))
    ok = last >= need or cal.bond_holiday(need); note('미국 국채 금리', ok, last, ' · '.join(dict.fromkeys(src)) or '저장값', '; '.join(errs) if not ok else '')
    last = max(d for d, x in R.items() if x.get('baa') is not None); note('Baa 스프레드', last >= cal.shift(target, -7), last, 'FRED')
    try:
        s = cal.shift(max(raw['fed']), -14); a, t, r = (fred(i, s) for i in ('WALCL', 'WDTGAL', 'WLRRAL'))
        for d in a:
            if d in t and d in r: raw['fed'][d] = (a[d], t[d], r[d])
        msg = ''
    except Exception as e:
        msg = str(e)
        try: d, *x = parse_h41(get('https://www.federalreserve.gov/releases/h41/current/')); raw['fed'][d] = tuple(x); msg = ''
        except Exception as e2: msg += f' / {e2}'
    last = max(raw['fed']); ok = last >= cal.shift(target, -14); note('연준 대차대조표', ok, last, 'FRED', msg)
    spx = None
    for key, tick, label in (('sp500_w', '^GSPC', 'S&P 500'), ('soxx_w', 'SOXX', 'SOXX')):
        msg = ''
        if raw[key][-1]['date'] < target:
            try:
                got = yahoo(tick, '2000-01-01' if key == 'sp500_w' else '2007-12-31', target); x = week_rows(got, target); spx = got if key == 'sp500_w' else spx
                if len(x) >= len(raw[key]) - 1: raw[key] = x
                else: msg = '응답 기간이 짧음'
            except Exception as e: msg = str(e)
        last = raw[key][-1]['date']; note(label, last >= cal.shift(target, -4), last, 'Yahoo Finance', msg)
    if raw['assets_m'][-1]['month'] < target[:7] or raw['assets_m'][0]['month'] > '2001-01' or cal.step(target)[:7] != target[:7] or cal.D(target).weekday() == 4:
        try:
            got = {k: {} for k in ('dollar', 'gold', 'sp500')}
            for k, tick in (('dollar', 'DX-Y.NYB'), ('gold', 'GC=F'), ('sp500', '^GSPC')):
                for d, x in sorted((spx if k == 'sp500' and spx else yahoo(tick, '2000-01-01', target)).items()): got[k][d[:7]] = x[0]
            ms = sorted(set.intersection(*(set(v) for v in got.values())))
            if len(ms) >= len(raw['assets_m']): raw['assets_m'] = [dict(month=m, **{k: round(got[k][m], 2) for k in got}) for m in ms]
            msg = ''
        except Exception as e: msg = str(e)
        last = raw['assets_m'][-1]['month']; note('달러·금', last >= cal.shift(target, -40)[:7], last, 'Yahoo Finance', msg)
    try:
        old = {r['date']: float(r['value']) for r in raw['hy']}; old.update(fred('BAMLH0A0HYM2', cal.shift(target, -400))); msg = ''
        raw['hy'] = [dict(date=d, value=x) for d, x in sorted(old.items())]
    except Exception as e: msg = str(e)
    last = raw['hy'][-1]['date']; note('하이일드 스프레드', last >= cal.shift(target, -8), last, 'FRED', msg)
    return target, rep
