"""화면이 읽는 site/data.json을 만든다."""
import json, statistics as st
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
from . import cal, engine, liquidity, store, watch
KST = ZoneInfo('Asia/Seoul')
POS = {0: (0, 0, 0), 1: (1, 0, 0), 1.5: (.5, .5, 0), 2: (0, 1, 0), 2.25: (0, .75, .25), 3: (0, 0, 1)}
SINCE = '2010-03-01'

def simulate(dates, factors, level, cost=.001, cash=.025):
    a = [0., 0., 0., 1.]; at = None; nav = []
    for i, d in enumerate(dates):
        if i: a = [a[j]*factors[i][j] for j in range(3)] + [a[3]*(1+cash)**((cal.D(d)-cal.D(dates[i-1])).days/365.25)]
        v = sum(a)
        if level[i] != at:
            w = POS[level[i]]; v -= cost*sum(abs(a[j]-v*w[j]) for j in range(3)); a = [v*x for x in w] + [v*(1-sum(w))]; at = level[i]
        nav.append(v)
    return nav

def mdd(x):
    hi = lo = 0
    for v in x: hi = max(hi, v); lo = min(lo, v/hi-1)
    return lo

def performance(out, raw):
    o = [x for x in out if x['bar']['next'] >= SINCE]; q = [raw[k] for k in ('QQQ', 'QLD', 'TQQQ')]
    o = [x for x in o if all(x['bar']['next'] in p and x['bar']['date'] in p for p in q)]
    ds = [x['bar']['next'] for x in o]; fac = [[p[x['bar']['next']][2]/p[x['bar']['date']][2] for p in q] for x in o]; n = len(ds)
    nav = dict(pilot=simulate(ds, fac, [x['direct'] for x in o]), isa=simulate(ds, fac, [x['isa'] for x in o]),
        qqq=simulate(ds, fac, [1]*n), qld=simulate(ds, fac, [2]*n), tqqq=simulate(ds, fac, [3]*n))
    years = []
    for y in range(int(ds[0][:4]), int(ds[-1][:4])+1):
        ix = [i for i, d in enumerate(ds) if d[:4] == str(y)]; b = ix[0]-1 if ix[0] else 0
        years.append(dict(year=y, **{k: round((v[ix[-1]]/v[b]-1)*100, 1) for k, v in nav.items()}, **{k+'_dd': round(mdd(v[b:ix[-1]+1])*100, 1) for k, v in nav.items()}))
    first = [i for i in range(n) if i == 0 or ds[i][:7] != ds[i-1][:7]]; duel = []
    for yr in (1, 3, 5):
        row = dict(years=yr)
        pairs = []
        for i in first:
            e = str(int(ds[i][:4])+yr) + ds[i][4:]
            j = next((j for j in range(i, n) if ds[j] >= e), None)
            if j: pairs.append((i, j))
        row['n'] = len(pairs)
        for k in ('qqq', 'qld', 'tqqq'): row[k] = round(100*sum(nav['pilot'][j]/nav['pilot'][i] > nav[k][j]/nav[k][i] for i, j in pairs)/len(pairs))
        duel.append(row)
    return dict(dates=ds, level=[x['direct'] for x in o], nav={k: [float('%.5g' % x) for x in v] for k, v in nav.items()}, years=years, duel=duel), nav

def reason(x):
    a, s, r = x['before'], x['state'], []
    if a['macro'] != s['macro']: r.append('월말 거시 경보 ' + ('발동' if s['macro'] else '해제'))
    if a['hot'] != s['hot']: r.append('주봉 과열 ' + ('발동' if s['hot'] else '해제'))
    if s['stop'] is not None and a['stop'] is None: r.append('공포 진정으로 조기 재진입')
    if a['stop'] is not None and s['stop'] is None and not s['base']: r.append('조기 재진입 취소')
    for k in ('200', '250'):
        if a['up'+k] != s['up'+k]: r.append(f'{k}일선 ' + ('상승' if s['up'+k] else '하락') + ' 판정')
    if a['brake'] != s['brake']: r.append('낙폭 제한 ' + ('켜짐' if s['brake'] else '꺼짐'))
    for k, t in (('bubble', '거품'), ('inversion', '장단기 금리 역전'), ('short', '단기금리 급등'), ('crash', '고점 대비 25% 하락')):
        if bool(a[k]) != bool(s[k]): r.append(f'{t} 경보 ' + ('켜짐' if s[k] else '꺼짐'))
    return ' · '.join(r) or 'VIX 10일 평균 %.1f' % x['bar']['vix10']

def scenarios(out, inp):
    """다음 종가를 여러 값으로 바꿔 넣어 배율이 달라지는 지점을 찾는다. VIX는 오늘 값 그대로 둔다."""
    last = out[-1]; d = last['bar']['next']; e = cal.step(d); c = inp.close; b0 = last['bar']; s = last['state']; qs = [inp.q[k] for k in inp.qd[-199:]]
    v = [inp.v[x] for x in inp.days[-19:]]; weekend = cal.D(d).isocalendar()[:2] != cal.D(e).isocalendar()[:2]; res = []; flips = {}
    for i in range(-150, 151):
        x = c[-1]*(1+i/1000); seg = c[-999:] + [x]
        b = dict(b0, ndx=x, ma200=sum(seg[-200:])/200, ma250=sum(seg[-250:])/250, ma1000=sum(seg)/1000, high252=max(seg[-252:]), low61=min(c[-61:]),
            vix=b0['vix'], vix10=(sum(v[-9:])+b0['vix'])/10, vix20=max(v+[b0['vix']]), gap=None, month=None)
        if weekend and len(qs) == 199: q = qs[-1]*(1+i/1000); b['gap'] = q/((sum(qs)+q)/200)-1
        try: s2, _, lv, _ = engine.decide(s, b)
        except engine.Wait: s2, lv = s, None
        for k in ('up200', 'up250'):  # 평균선 판정이 바뀌는 가장 가까운 지점
            if s2[k] != s[k] and (k not in flips or abs(i) < abs(flips[k]['i'])): flips[k] = dict(i=i, line=k[2:], up=s2[k], at=i/10, price=round(x), level=lv)
        if not res or res[-1]['level'] != lv: res.append(dict(level=lv, lo=i/10, hi=i/10, price=round(x)))
        res[-1]['hi'] = i/10
    return dict(date=d, segments=res, flips=sorted(flips.values(), key=lambda f: -f['i']), vix_calm=round(180-sum(v[-9:]), 1), vix_high=round(280-sum(v[-9:]), 1), month_end=d[:7] != e[:7])

def votes(x):
    """두 평균선이 각각 몇 배에 표를 던졌는지"""
    s, b = x['state'], x['bar']; alarm = bool(s['bubble'] or s['inversion'] or s['short'] or s['crash']); calm = b['vix10'] < 18
    above = 1.5 if b['vix10'] >= 28 or s['brake'] else 3.0; below = (1.5 if calm else 0.0) if alarm else (3.0 if calm else 2.25)
    v = [min(above if s[k] else below, 2.25 if s['bubble'] else 3.0) for k in ('up200', 'up250')]
    return dict(v200=v[0], v250=v[1], mean=sum(v)/2, base=s['base'], alarm=alarm, guard=sum(v)/2 > 2.25 and s['base'] == 2.25 and s['brake'] and not s['up200'] and not s['up250'])

def outlook(out, inp):
    """QQQ가 하루 또는 한 달(21거래일) 동안 움직일 때의 계좌 수익률과 배율. 비용과 추적오차는 뺀 근삿값이다."""
    import math
    c0, d0, b0 = inp.close[-1000:], inp.days[-1], out[-1]['bar']; v0 = [inp.v[x] for x in inp.days[-20:]]; q0 = [inp.q[k] for k in inp.qd[-200:]]
    pr = [(math.log(inp.close[i]/inp.close[i-1]), math.log(inp.v[inp.days[i]]/inp.v[inp.days[i-1]])) for i in range(len(inp.days)-2520, len(inp.days))]
    mx, my = st.fmean(a for a, _ in pr), st.fmean(b for _, b in pr); beta = sum((a-mx)*(b-my) for a, b in pr)/sum((a-mx)**2 for a, _ in pr)
    def path(total, n, k):
        g = (1+total)**(1/n); c, v, q = list(c0), list(v0), list(q0); s = out[-1]['state']; d = d0
        held = (out[-2]['direct'], out[-2]['isa']); sig = (out[-1]['direct'], out[-1]['isa']); val = [1., 1., 1.]; seq = [sig[0]]
        for _ in range(n):
            d = cal.step(d); e = cal.step(d); c.append(c[-1]*g); q.append(q[-1]*g); v.append(max(9, min(90, v[-1]*math.exp(k*math.log(g)))))
            val = [val[0]*max(0, 1+held[0]*(g-1)), val[1]*max(0, 1+held[1]*(g-1)), val[2]*g]; held = sig
            b = dict(b0, ndx=c[-1], ma200=sum(c[-200:])/200, ma250=sum(c[-250:])/250, ma1000=sum(c[-1000:])/1000, high252=max(c[-252:]), low61=min(c[-62:-1]), vix=v[-1], vix10=sum(v[-10:])/10, vix20=max(v[-20:]), gap=None, month=None)
            if cal.D(d).isocalendar()[:2] != cal.D(e).isocalendar()[:2]: b['gap'] = q[-1]/(sum(q[-200:])/200)-1
            s, _, a, i = engine.decide(s, b); sig = (a, i)
            if seq[-1] != a: seq.append(a)
        return [round(total*100, 1), *(round((x-1)*100, 1) for x in val), sig[0], sig[1], round(v[-1], 1), seq]
    return dict(beta=round(beta, 2), **{f'{n}_{m}': [path(x/200, k, b) for x in range(-lim*2, lim*2+1)] for n, k, lim in (('day', 1, 15), ('month', 21, 20)) for m, b in (('move', beta), ('hold', 0))})

def channel(rows, label, unit):
    import math
    # 끝난 주만 쓴다. 다음 거래일이 같은 주이면 아직 진행 중인 주다
    W = [(r['date'], float(r['close'])) for r in rows]; wk = lambda d: (cal.D(d).toordinal()-1)//7; fits = {}
    while wk(W[-1][0]) == wk(cal.step(W[-1][0])): W.pop()
    # 'all'은 모든 자산이 2008년부터로 같다. 그보다 긴 기록이 있으면 'max'에 따로 둔다
    n08 = sum(d >= '2008-01-01' for d, _ in W)-1
    for key, n in (('all', n08), ('10y', 520), ('5y', 260), *([('max', len(W)-1)] if len(W)-1 > n08 else [])):
        w = W[-n-1:]; o = wk(w[0][0]); x = [wk(d)-o for d, _ in w]; y = [math.log(p) for _, p in w]
        mx, my = st.fmean(x[:-1]), st.fmean(y[:-1]); k = sum((a-mx)*(b-my) for a, b in zip(x[:-1], y))/sum((a-mx)**2 for a in x[:-1]); a0 = my-k*mx
        s = math.sqrt(sum((b-a0-k*a)**2 for a, b in zip(x[:-1], y))/(n-2))
        fits[key] = dict(start=w[0][0], n=n, a=a0, k=k, s=s, z=round((y[-1]-a0-k*x[-1])/s, 2), growth=round((math.exp(52*k)-1)*100, 1), gap=round((math.exp(y[-1]-a0-k*x[-1])-1)*100, 1), origin=o)
    return dict(label=label, unit=unit, dates=[d for d, _ in W], close=[float('%.6g' % p) for _, p in W], fits=fits)

def fear(raw):
    """공포 점수: TQQQ 낙폭 30 · 주봉 RSI 20 · 일봉 RSI 10 · VIX 15 · 200일선 이격 15를 90점 만점에서 100점으로 환산."""
    P = sorted(raw['TQQQ'].items()); c = [x[0] for _, x in P]; h = [x[1] for _, x in P]; V = raw['vix']; vd = sorted(V); vi = {d: i for i, d in enumerate(vd)}
    def rsi(v):
        u = d = 0
        for i in range(1, len(v)):
            x = v[i]-v[i-1]
            if i <= 14:
                u += max(0, x)/14; d += max(0, -x)/14
            else: u = (u*13+max(0, x))/14; d = (d*13+max(0, -x))/14
        return 100-100/(1+u/d) if d else 100
    out = []; weeks = []; q = lambda x: min(100, max(0, x))
    for i, (d, _) in enumerate(P):
        if i and cal.D(d).isocalendar()[:2] != cal.D(P[i-1][0]).isocalendar()[:2]: weeks.append(c[i-1])
        if i < 252 or d not in vi: continue
        j = vi[d]; vm = sum(V[k] for k in vd[j-49:j+1])/50; dd = (1-c[i]/max(h[i-251:i+1]))*100; gap = (c[i]/(sum(c[i-199:i+1])/200)-1)*100
        out.append((d, (.3*q(dd/12*100) + .2*q((70-rsi(weeks[-200:]+[c[i]]))/40*100) + .1*q((70-rsi(c[max(0, i-250):i+1]))/40*100) + .15*q((V[d]/vm-1)/.4*100) + .15*q(-gap/12*100))/.9))
    now = out[-1][1]
    return dict(date=out[-1][0], score=round(now), higher=round(100*sum(x >= now for _, x in out)/len(out)), n=len(out))

def watched(raw):
    try: return watch.report(store.rows('watch'), raw['QQQ'])
    except Exception: return None

def build(raw, target, rep, now=None, path=None):
    now = now or datetime.now(timezone.utc); out, why, inp = engine.replay(raw); L = out[-1]; b, s = L['bar'], L['state']; perf, _ = performance(out, raw)
    ch = [x for i, x in enumerate(out) if i and x['direct'] != out[i-1]['direct'] and x['bar']['next'] >= SINCE]
    changes = [dict(signal=x['bar']['date'], exec=x['bar']['next'], frm=out[out.index(x)-1]['direct'], to=x['direct'], isa=x['isa'], why=reason(x), ndx=round(x['bar']['ndx'])) for x in ch[-30:]]
    # 처음 계산된 판정을 그대로 남긴다
    led = store.rows('ledger'); last = led[-1]['signal']; fresh = []
    for x in out:
        if x['bar']['date'] > last:
            r = dict(signal=x['bar']['date'], execution=x['bar']['next'], direct=x['direct'], isa=x['isa'], published=now.isoformat(timespec='seconds'), source='새 앱 1.0.1'); led.append(r); fresh.append(r)
    now_of = {x['bar']['date']: x for x in out}
    differ = [r['signal'] for r in led if r['signal'] in now_of and (float(r['direct']) != now_of[r['signal']]['direct'])]
    late = sum(bool(r['published']) and datetime.fromisoformat(r['published']) > cal.close_time(r['execution']) for r in led)
    macro = None
    try: macro = inp.month_flag(target, True)
    except engine.Wait: pass
    flow = inp.flow_now(target)
    fk = sorted(raw['fed']); net = [[d, round(inp.net(d)/1e6, 3)] for d in fk]
    am = raw['assets_m']; yoy = [[r['month'], *(round((float(r[k])/float(am[i-12][k])-1)*100, 1) for k in ('dollar', 'gold', 'sp500'))] for i, r in enumerate(am) if i >= 12]
    hy = raw['hy']; h0 = [r for r in hy if r['date'] <= cal.shift(hy[-1]['date'], -91)]
    ndxw = {}
    for d in inp.days: ndxw[cal.D(d).isocalendar()[:2]] = dict(date=d, close=inp.n[d])
    qw = {}
    for d, x in sorted(raw['QQQ'].items()): qw[cal.D(d).isocalendar()[:2]] = dict(date=d, close=x[0])
    qw = [r for r in qw.values() if r['date'] >= '2008-01-01']
    due = [cal.step(target)]
    while len(due) < 12: due.append(cal.step(due[-1]))
    data = dict(version='1.0.1', built=now.isoformat(timespec='seconds'), target=target, waiting=why, ok=not why and b['date'] == target,
        # 앱이 스스로 늦었는지 판단하도록 앞으로의 마감 시각을 함께 보낸다 (서머타임 반영)
        closes=[dict(date=d, at=cal.close_time(d).astimezone(timezone.utc).isoformat(timespec='minutes')) for d in [b['next'], *[x for x in due if x > b['next']]]],
        signal=dict(date=b['date'], exec=b['next'], direct=L['direct'], isa=L['isa'], prev=out[-2]['direct'], prev_isa=out[-2]['isa'], why=reason(L), since=ch[-1]['bar']['next'], since_signal=ch[-1]['bar']['date']),
        bar={k: (round(v, 4) if isinstance(v, float) else v) for k, v in b.items()}, state=s, drawdown=round((b['ndx']/b['high252']-1)*100, 1), next=scenarios(out, inp), votes=votes(L), outlook=outlook(out, inp), fear=fear(raw),
        prices={k: dict(date=max(raw[k]), close=round(raw[k][max(raw[k])][0], 2), chg=round((lambda d: raw[k][d[-1]][2]/raw[k][d[-2]][2]-1)(sorted(raw[k]))*100, 2)) for k in ('QQQ', 'QLD', 'TQQQ')},
        recent=dict(dates=inp.days[-500:], close=[round(x, 1) for x in inp.close[-500:]], ma200=[round(sum(inp.close[i-199:i+1])/200, 1) for i in range(len(inp.close)-500, len(inp.close))], ma250=[round(sum(inp.close[i-249:i+1])/250, 1) for i in range(len(inp.close)-500, len(inp.close))], level=[x['direct'] for x in out[-500:]] ),
        perf=perf, changes=changes, ledger=dict(rows=led[-25:][::-1], n=len(led), late=late, differ=differ),
        channels=dict(QQQ=channel(qw, 'QQQ', '$'), SP500=channel(raw['sp500_w'], 'S&P 500', ''), SOXX=channel(raw['soxx_w'], 'SOXX', '$'), NDX=channel(list(ndxw.values()), '나스닥100', '')),
        liq=liquidity.report(store.rows('z7'), raw['QQQ']), watch=watched(raw), macro=macro and dict(macro, net=round(macro['net']/1e6, 6)), flow=flow, net=net, yoy=yoy,
        hy=dict(date=hy[-1]['date'], value=float(hy[-1]['value']), before=float(h0[-1]['value']) if h0 else None), sources=rep)
    store.save('ledger', ['signal', 'execution', 'direct', 'isa', 'published', 'source'], [[float(r[k]) if k in ('direct', 'isa') else r[k] for k in ('signal', 'execution', 'direct', 'isa', 'published', 'source')] for r in led])
    p = Path(path or Path(__file__).resolve().parents[1]/'site'/'data.json'); p.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    return data, fresh
