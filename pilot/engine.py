"""PILOT 1.0.1 판정. 1.0과의 차이는 하나: 두 추세가 모두 하락이고 낙폭 제한이 켜져 있으면 새로 3배에 들어가지 않는다."""
import math
from . import cal
LEVELS = (3.0, 2.25, 1.5, 0.0)
START = '1996-01-03'

class Wait(Exception):
    """판정에 꼭 필요한 자료가 아직 없다. 빈칸을 0으로 채우지 않는다."""

def initial():
    return dict(up200=False, up250=False, brake=False, crash=False, hot=False, macro=False,
                bubble=0, inversion=0, short=0, base=0.0, stop=None)

def decide(prev, b, guard=True):
    s = dict(prev); n = b['ndx']
    for k, ma in (('up200', b['ma200']), ('up250', b['ma250'])):
        if n > ma*1.01: s[k] = True
        elif n < ma*.97: s[k] = False
    dd = 1 - n/b['high252']
    s['brake'] = dd >= .15 or (s['brake'] and dd >= .08)
    s['crash'] = dd >= .25 or (s['crash'] and not (n > b['ma250']*1.01 and dd < .08))
    s['bubble'] = 756 if n >= 2*b['ma1000'] else max(0, s['bubble']-1)
    s['inversion'] = 504 if b['curve'] < 0 else max(0, s['inversion']-1)
    s['short'] = 252 if b['rise'] >= 1 else max(0, s['short']-1)
    alarm = s['bubble'] > 0 or s['inversion'] > 0 or s['short'] > 0 or s['crash']
    if b['gap'] is not None: s['hot'] = b['gap'] >= .15 or (s['hot'] and b['gap'] >= .10)
    if b['month'] is not None: s['macro'] = bool(b['month'])
    above = 1.5 if b['vix10'] >= 28 or s['brake'] else 3.0
    calm = b['vix10'] < 18
    below = (1.5 if calm else 0.0) if alarm else (3.0 if calm else 2.25)
    mean = sum(min(above if s[k] else below, 2.25 if s['bubble'] else 3.0) for k in ('up200', 'up250'))/2
    if guard and s['brake'] and not s['up200'] and not s['up250'] and prev['base'] < 3: mean = min(mean, 2.25)
    base = next(x for x in LEVELS if x <= mean)
    stop = s['stop']
    if base > 0 or prev['base'] > 0: stop = None
    elif stop is not None:
        if n < stop or s['bubble'] > 0: stop = None
    elif b['vix20'] >= 35 and b['vix'] <= .8*b['vix20'] and not s['bubble'] and n >= b['low61']:
        if b['baa'] is None: raise Wait('Baa 회사채 스프레드')
        if b['baa'] < 4: stop = b['low61']
    s['base'], s['stop'] = base, stop
    tripod = base if stop is None else 1.5
    direct = min(tripod, 1.0) if s['hot'] or s['macro'] else tripod
    return s, tripod, direct, min(direct, 2.0)

class Inputs:
    """원자료에서 하루치 입력을 만든다. 시차 규칙은 1.0 명세와 같다."""
    def __init__(self, raw):
        self.n, self.v, self.r, self.f = raw['ndx'], raw['vix'], raw['rates'], raw['fed']
        self.q = {d: x[2] for d, x in raw['QQQ'].items()}
        self.days = sorted(self.n); self.qd = sorted(self.q); self.qi = {d: i for i, d in enumerate(self.qd)}
        self.keys = {k: sorted(d for d, x in self.r.items() if x.get(k) is not None) for k in ('m3', 'y2', 'y10', 'baa')}
        self.fk = sorted(self.f); self.close = [self.n[d] for d in self.days]

    def at(self, keys, cutoff, stale, what):
        from bisect import bisect_right
        i = bisect_right(keys, cutoff) - 1
        if i < 0 or keys[i] < cal.shift(cutoff, -stale): raise Wait(what)
        return keys[i]

    def net(self, d): a, t, r = self.f[d]; return a - t - r

    def month_flag(self, d, detail=False):
        h1 = self.at(self.fk, cal.shift(d, -4), 7, '연준 대차대조표'); h0 = self.at(self.fk, cal.shift(d, -95), 7, '연준 대차대조표')
        if h0 != cal.shift(h1, -91): raise Wait('연준 대차대조표(13주 전)')
        y1 = self.at(self.keys['y2'], cal.shift(d, -1), 5, '미국 2년물'); y0 = self.at(self.keys['y2'], cal.shift(d, -92), 5, '미국 2년물')
        dn, bp = self.net(h1) - self.net(h0), round((self.r[y1]['y2'] - self.r[y0]['y2'])*100, 4)
        flag = int(dn < 0 and bp > 0)
        return dict(flag=flag, net=dn, bp=bp, fed=h1, rate=y1) if detail else flag

    def flow_now(self, d):
        """가장 최근 관측과 91일 전의 비교. 화면용이며 배율 판정에는 쓰지 않는다"""
        h1 = self.at(self.fk, d, 14, '연준 대차대조표'); h0 = self.at(self.fk, cal.shift(h1, -91), 7, '연준 대차대조표')
        k = self.keys['y2']; y1 = self.at(k, d, 7, '미국 2년물'); y0 = self.at(k, cal.shift(y1, -91), 7, '미국 2년물'); yb = self.at(k, cal.shift(y1, -1), 7, '미국 2년물')
        bp = lambda a, b: round((self.r[a]['y2'] - self.r[b]['y2'])*100, 1)
        return dict(net=round((self.net(h1) - self.net(h0))/1e6, 6), bp=bp(y1, y0), day=bp(y1, yb), level=round(self.net(h1)/1e6, 3), y2=self.r[y1]['y2'], fed=h1, fed0=h0, rate=y1, rate0=y0)

    def bar(self, i, strict=False):
        days, c = self.days, self.close; d = days[i]
        e = days[i+1] if i+1 < len(days) else cal.step(d)
        avg = lambda k: math.fsum(c[i-k+1:i+1])/k
        try: vx = [self.v[x] for x in days[i-19:i+1]]
        except KeyError as x: raise Wait('VIX 종가 ' + x.args[0])
        p = days[i-1]
        r1 = self.at(self.keys['y2'], p, 4, '국채 금리'); r0 = self.at(self.keys['m3'], days[i-253], 4, '국채 금리')
        # 전일 금리를 기다린다. 그 뒤 날짜가 이미 나왔다면 그날은 채권시장이 쉰 것이다.
        if strict and r1 != p and not cal.bond_holiday(p) and self.keys['y2'][-1] < p: raise Wait('국채 금리 ' + p)
        now = self.r[r1]
        if now.get('y10') is None or now.get('m3') is None: raise Wait('국채 금리 ' + r1)
        gap = month = None
        if cal.D(d).isocalendar()[:2] != cal.D(e).isocalendar()[:2]:
            if d < '2009-10-16': gap = c[i]/avg(200) - 1
            else:
                j = self.qi.get(d)
                if j is None: raise Wait('QQQ 주간 종가 ' + d)
                gap = self.q[d]/(math.fsum(self.q[k] for k in self.qd[j-199:j+1])/200) - 1
        if d >= '2003-05-01' and d[:7] != e[:7]: month = self.month_flag(d)
        return dict(date=d, next=e, ndx=c[i], ma200=avg(200), ma250=avg(250), ma1000=avg(1000), high252=max(c[i-251:i+1]),
            low61=min(c[i-61:i]), vix=vx[-1], vix10=round(math.fsum(vx[-10:])/10, 6), vix20=max(vx),
            curve=round(now['y10']-now['y2'], 5), rise=round(now['m3']-self.r[r0]['m3'], 5), baa=now.get('baa'), rate_date=r1, gap=gap, month=month)

def replay(raw, guard=True, strict_from='2026-12-15'):
    """처음부터 다시 계산한다. 자료가 모자라면 그 전날까지만 돌려주고 이유를 알린다."""
    inp = Inputs(raw); s = initial(); out = []; why = None
    for i in range(inp.days.index(START), len(inp.days)):
        try:
            b = inp.bar(i, inp.days[i] >= strict_from)
            s2, tri, dr, isa = decide(s, b, guard)
        except Wait as w: why = str(w); break
        out.append(dict(bar=b, before=s, state=s2, tripod=tri, direct=dr, isa=isa)); s = s2
    return out, why, inp
