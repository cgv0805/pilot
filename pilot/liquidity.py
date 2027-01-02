"""유동성 지표 Z7과 6개월 선행 그래프. 배율 판정에는 쓰지 않는다."""
import statistics as st
from bisect import bisect_right
from . import cal, fetch
KEYS = ('two', 'ppi', 'gli', 'ncp', 'usM2', 'loan', 'cn')
WEIGHT = dict(two=-28, ppi=-28, gli=-29, ncp=22, usM2=7, loan=-3, cn=3)
NAME = dict(two='미국 2년물 금리 (13주 변화)', ppi='미국 생산자물가 (3개월)', gli='미국 밖 달러 신용 (1년)', ncp='기업어음 잔액 (13주)', usM2='미국 M2 (1년)', loan='미국 기업대출 (3개월)', cn='중국 민간 신용 (1년)')
UNIT = dict(two='%p', cn='%p')

def add(month, k):
    t = int(month[:4])*12 + int(month[5:]) - 1 + k
    return '%d-%02d' % (t//12, t % 12 + 1)

def quarter(month, lag):
    m = add(month, -lag); y, k = int(m[:4]), int(m[5:]); q = (k-1)//3 + 1
    if k % 3: q -= 1
    return '%dQ%d' % ((y, q) if q else (y-1, 4))

def month_end(month):
    """그 달의 마지막 거래일"""
    return cal.step(add(month, 1) + '-01', -1)

def compute(month, rates, s):
    """월말에 알 수 있었던 값만 쓴다. s: FRED와 BIS 원자료"""
    sig = month_end(month); ks = sorted(d for d, x in rates.items() if x.get('y2') is not None)
    def y2(cut):
        i = bisect_right(ks, cut) - 1
        if ks[i] < cal.shift(cut, -7): raise LookupError('2년물')
        return rates[ks[i]]['y2']
    fri = cal.shift(sig, -7); fri = cal.shift(fri, -((cal.D(fri).weekday() - 4) % 7))
    out = dict(two=y2(fri) - y2(cal.shift(fri, -91)))
    cp = sorted(s['COMPAPER']); i = bisect_right(cp, cal.shift(sig, -14)) - 1
    if cp[i] < cal.shift(sig, -28): raise LookupError('기업어음')
    out['ncp'] = 100*(s['COMPAPER'][cp[i]]/s['COMPAPER'][cp[i-13]] - 1)
    ref = add(month, -2)
    for k, sid, lag in (('ppi', 'PPIACO', 3), ('loan', 'BUSLOANS', 3), ('usM2', 'M2NS', 12)):
        out[k] = 100*(s[sid][ref+'-01']/s[sid][add(ref, -lag)+'-01'] - 1)
    out['gli'] = s['GLI'][quarter(month, 5)]
    q = quarter(month, 7); d = lambda q: '%s-%02d-01' % (q[:4], int(q[5])*3 - 2)
    out['cn'] = s['QCNPAM770A'][d(q)] - s['QCNPAM770A'][d('%d%s' % (int(q[:4])-1, q[4:]))]
    return [out[k] for k in KEYS]

def update(rows, raw, target, load=None):
    """새로 끝난 달을 한 번 계산해 굳힌다. 나중에 통계가 수정돼도 당시 값을 지킨다."""
    nxt = add(rows[-1]['month'], 1)
    if target < month_end(nxt): return dict(name='유동성 지표', ok=True, last=rows[-1]['month'], source='FRED · BIS', note='')
    try:
        if load: s = load()
        else:
            start = cal.shift(target, -900); s = {k: fetch.fred(k, start) for k in ('COMPAPER', 'PPIACO', 'BUSLOANS', 'M2NS', 'QCNPAM770A')}; s['GLI'] = fetch.gli()
        while target >= month_end(nxt):
            v = compute(nxt, raw['rates'], s); rows.append(dict(month=nxt, **dict(zip(KEYS, v)), source='자동 수집')); nxt = add(nxt, 1)
        msg, ok = '', True
    except Exception as e: msg, ok = f'{nxt} 자료 대기: {type(e).__name__} {e}'[:160], target < cal.shift(month_end(nxt), 20)
    return dict(name='유동성 지표', ok=ok, last=rows[-1]['month'], source='FRED · BIS', note=msg)

def report(rows, qqq):
    V = [[float(r[k]) for k in KEYS] for r in rows]; M = [r['month'] for r in rows]
    qd = sorted(qqq); S = []
    for i in range(12, len(V)):
        h = V[max(0, i-120):i]; c = []
        for j, k in enumerate(KEYS):
            col = [x[j] for x in h]; sd = st.pstdev(col); c.append(WEIGHT[k]*max(-3, min(3, (V[i][j]-st.fmean(col))/sd))/60)
        S.append((M[i], sum(c), c))
    def after(month):
        i = bisect_right(qd, month+'-31'); return qd[i] if i < len(qd) else None
    Y = []
    for m, z, _ in S:
        a, b = after(m), after(add(m, 6)); Y.append((qqq[b][2]/qqq[a][2]-1)*100 if a and b else None)
    P = []
    for i, (m, z, _) in enumerate(S):
        tr = [(S[j][1], Y[j]) for j in range(max(0, i-6)) if Y[j] is not None]
        if len(tr) < 36: continue
        a, b = [t[0] for t in tr], [t[1] for t in tr]; ma, mb = st.fmean(a), st.fmean(b)
        k = sum((p-ma)*(q-mb) for p, q in tr)/sum((p-ma)**2 for p in a); sd = st.pstdev(q-(mb+k*(p-ma)) for p, q in tr)
        P.append(dict(month=m, end=add(m, 6), pred=mb+k*(z-ma), base=mb, band=1.28*sd, real=Y[i]))
    E = [p for p in P if p['real'] is not None]
    stats = dict(n=len(E), mae=st.fmean(abs(p['pred']-p['real']) for p in E), mae0=st.fmean(abs(p['base']-p['real']) for p in E),
        down=sum(p['pred'] < 0 for p in E), hit=sum(p['pred'] < 0 and p['real'] < 0 for p in E), falls=sum(p['real'] < 0 for p in E), cover=sum(abs(p['pred']-p['real']) < p['band'] for p in E)/len(E)*100)
    # 예상이 과거 평균과 5%p 넘게 다를 때 실제로 어땠는지. 6개월씩 겹치므로 겹치지 않는 묶음도 센다
    zone = lambda p: 'low' if p['pred']-p['base'] <= -5 else 'high' if p['pred']-p['base'] >= 5 else 'mid'
    order = {m: i for i, m in enumerate(x[0] for x in S)}; zones = {}
    for key in ('low', 'mid', 'high'):
        g = [p for p in E if zone(p) == key]; n = 0; prev = -9
        for p in g:
            if order[p['month']]-prev >= 6: n += 1; prev = order[p['month']]
        zones[key] = dict(n=len(g), groups=n, mean=round(st.fmean(p['real'] for p in g), 1), falls=sum(p['real'] < 0 for p in g))
    # '낮음'이 얼마나 견디는지: 가장 긴 연속 구간을 뺐을 때와, 처음 낮아진 달만 셌을 때 (도리스 반례, pilot-lab #28)
    runs = []
    for i, p in enumerate(P):
        if zone(p) != 'low': continue
        if runs and runs[-1][-1] == i-1: runs[-1].append(i)
        else: runs.append([i])
    done = [[i for i in r if P[i]['real'] is not None] for r in runs]; big = max(done, key=len); tally = lambda ix: [sum(P[i]['real'] < 0 for i in ix), len(ix)]
    check = dict(all=tally([i for r in done for i in r]), rest=tally([i for r in done if r is not big for i in r]), first=tally([r[0] for r in done if r]),
        big=[P[big[0]]['month'], P[big[-1]]['month']], streak=len(runs[-1]) if runs[-1][-1] == len(P)-1 else 0)
    last = S[-1]
    return dict(score=[[m, round(z, 6)] for m, z, _ in S], lead=[[p['end'], round(p['pred'], 1), round(p['band'], 1), None if p['real'] is None else round(p['real'], 1)] for p in P],
        stats={k: round(v, 2) for k, v in stats.items()}, zones=zones, check=check, zone=zone(P[-1]), base=round(P[-1]['base'], 1), month=last[0], gauge=max(0, min(100, 50+20*last[1])),
        parts=[dict(name=NAME[k], value=round(V[-1][j], 2), unit=UNIT.get(k, '%'), push=round(last[2][j], 2)) for j, k in enumerate(KEYS)])
