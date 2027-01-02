"""월말마다 네 조건의 상태를 굳혀 두고 6개월 뒤 실제와 맞춘다. 배율 판정에는 쓰지 않는다.
조건의 정의는 pilot-lab #29 계획 1판. 한 번 저장한 달은 다시 계산하지 않는다."""
import statistics as st
from bisect import bisect_right
from . import cal, liquidity as L
START = '2026-12'
HEAD = ['month', 'recorded', 'gap', 'low', 'late', 'ma200', 'credit', 'y2_3m', 'm3', 'slope']

def forecast(V, Y, i):
    """i번째 달에 알 수 있던 것만으로 만든 (예상 - 과거 평균, 기울기). V는 표준화 준비 12개월을 포함한 재료"""
    z = []
    for t in range(12, i+1):
        h = V[max(0, t-120):t]; s = 0
        for j, k in enumerate(L.KEYS):
            col = [x[j] for x in h]; s += L.WEIGHT[k]*max(-3, min(3, (V[t][j]-st.fmean(col))/st.pstdev(col)))/60
        z.append(s)
    tr = [(z[t-12], Y[t]) for t in range(12, i-6) if Y[t] is not None]
    if len(tr) < 36: return None
    a, b = [x for x, _ in tr], [y for _, y in tr]; ma, mb = st.fmean(a), st.fmean(b)
    k = sum((x-ma)*(y-mb) for x, y in tr)/sum((x-ma)**2 for x in a)
    return k*(z[-1]-ma), k

def outcome(month, qqq, qd):
    def after(m):
        i = bisect_right(qd, m+'-31'); return qd[i] if i < len(qd) else None
    a, b = after(month), after(L.add(month, 6))
    return (qqq[b][2]/qqq[a][2]-1)*100 if a and b else None

def state(month, z7, raw):
    M = [r['month'] for r in z7]; i = M.index(month); V = [[float(r[k]) for k in L.KEYS] for r in z7[:i+1]]; qd = sorted(raw['QQQ']); Y = [outcome(m, raw['QQQ'], qd) for m in M[:i+1]]
    gap, slope = forecast(V, Y, i)
    two = L.KEYS.index('two'); W = [[x if j == two else p for j, (x, p) in enumerate(zip(V[t], V[t-1]))] for t in range(1, i+1)]
    late, _ = forecast(W, Y[1:], i-1)
    nd = sorted(raw['ndx']); e = bisect_right(nd, month+'-31'); last200 = [raw['ndx'][d] for d in nd[e-200:e]]
    R = raw['rates']
    def mean(m):
        v = [x['baa'] for d, x in R.items() if d[:7] == m and x.get('baa') is not None]
        if len(v) < 10: raise LookupError('회사채 금리')
        return st.fmean(v)
    def end(k, m):
        ks = sorted(d for d, x in R.items() if d <= m+'-31' and x.get(k) is not None)
        if ks[-1] < cal.shift(L.month_end(m), -7): raise LookupError(k)
        return R[ks[-1]][k]
    return dict(month=month, gap=round(gap, 4), low=int(gap <= -5), late=int(late <= -5), ma200=int(last200[-1] < st.fmean(last200)), credit=int(mean(L.add(month, -1)) > mean(L.add(month, -4))),
        y2_3m=round(end('y2', month)-end('y2', L.add(month, -3)), 4), m3=end('m3', month), slope=round(slope, 4))

def update(rows, z7, raw, stamp):
    """Z7이 굳은 달까지 빠진 달을 채운다. 자료가 모자라면 다음 실행에서 다시 한다"""
    have = {r['month'] for r in rows}; note = ''
    for m in [r['month'] for r in z7 if r['month'] >= START and r['month'] not in have]:
        try: rows.append(dict(state(m, z7, raw), recorded=stamp))
        except LookupError as e: note = f'{m} 기록 대기: {e}'; break
    return note

def report(rows, qqq):
    qd = sorted(qqq); out = []
    for r in rows:
        y = outcome(r['month'], qqq, qd); out.append(dict(month=r['month'], low=int(r['low']), late=int(r['late']), ma200=int(r['ma200']), credit=int(r['credit']), due=L.add(r['month'], 6), real=None if y is None else round(y, 1)))
    done = [x for x in out if x['real'] is not None and x['low']]
    tally = lambda k: [sum(x['real'] < 0 for x in done if x[k]), sum(1 for x in done if x[k])]
    last = rows[-1] if rows else None
    return dict(rows=out[-12:], tally={k: tally(k) for k in ('low', 'late', 'ma200', 'credit')}, m3=last and float(last['m3']), slope=last and float(last['slope']))
