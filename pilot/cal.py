"""미국 주식시장 달력. 정규 휴장일을 계산하고, 마감이 확정된 마지막 거래일을 알려 준다."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
NY = ZoneInfo('America/New_York')
CLOSED = {'2007-01-02', '2012-10-29', '2012-10-30', '2018-12-05', '2025-01-09'}
D = date.fromisoformat

def shift(day, n): return (D(day) + timedelta(days=n)).isoformat()

def easter(y):
    a, b, c = y % 19, y // 100, y % 100
    h = (19*a + b - b//4 - (b - (b+8)//25 + 1)//3 + 15) % 30
    l = (32 + 2*(b % 4) + 2*(c//4) - h - c % 4) % 7
    n = h + l - 7*((a + 11*h + 22*l)//451) + 114
    return date(y, n//31, n % 31 + 1)

def is_session(day):
    d = D(day); w, m, n = d.weekday(), d.month, d.day
    if day in CLOSED or w > 4: return False
    if w == 0 and ((m <= 2 and 15 <= n <= 21) or (m == 5 and n >= 25) or (m == 9 and n <= 7)): return False
    if w == 3 and m == 11 and 22 <= n <= 28: return False
    for mm, dd in ((1, 1), (6, 19), (7, 4), (12, 25)):
        if mm == 6 and d.year < 2022: continue
        h = date(d.year, mm, dd)
        if d == h or (h.weekday() == 6 and d == h + timedelta(1)) or (h.weekday() == 5 and mm != 1 and d == h - timedelta(1)): return False
    return d != easter(d.year) - timedelta(2)

def step(day, k=1):
    day = shift(day, k)
    while not is_session(day): day = shift(day, k)
    return day

def close_time(day):
    d = D(day)
    early = day[5:] in ('07-03', '12-24') or (d.weekday() == 4 and d.month == 11 and 23 <= d.day <= 29)
    return datetime(d.year, d.month, d.day, 13 if early else 16, tzinfo=NY)

def last_closed(now=None, wait=45):
    """마감 후 wait분이 지난 가장 최근 거래일."""
    now = now or datetime.now(timezone.utc)
    day = now.astimezone(NY).date().isoformat()
    if is_session(day) and now >= close_time(day) + timedelta(minutes=wait): return day
    return step(day, -1)

def bond_holiday(day):
    d = D(day)
    return (d.month == 10 and d.weekday() == 0 and 8 <= d.day <= 14) or day[5:] == '11-11' or \
           (d.month == 11 and ((d.day == 12 and d.weekday() == 0) or (d.day == 10 and d.weekday() == 4)))
