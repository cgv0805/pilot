"""수집 형식, 서머타임, 휴장일, 예비 경로, 자료 누락을 가상 응답으로 시험한다."""
import copy, io, json, os, tempfile, unittest, zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock
from pilot import build, cal, engine, fetch, liquidity, store
U = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
NYSE = dict(  # 뉴욕증권거래소 공식 달력 (2027-01-01 확인)
 y2027='01-01 01-18 02-15 03-26 05-31 06-18 07-05 09-06 11-25 12-24', y2028='01-17 02-21 04-14 05-29 06-19 07-04 09-04 11-23 12-25', y2029='01-01 01-15 02-19 03-30 05-28 06-19 07-04 09-03 11-22 12-25')
def frozen():
    raw = store.load()
    for k in ('ndx', 'vix', 'QQQ', 'QLD', 'TQQQ', 'rates', 'fed'): raw[k] = {d: copy.copy(x) for d, x in raw[k].items() if d <= '2026-12-31'}
    raw['rates'].pop('2026-12-31', None)
    for k in ('sp500_w', 'soxx_w', 'hy'): raw[k] = [r for r in raw[k] if r['date'] <= '2026-12-31']
    raw['assets_m'] = [r for r in raw['assets_m'] if r['month'] <= '2026-12']; return raw
class Web:
    """가짜 인터넷. down에 있는 주소는 실패한다."""
    def __init__(self, raw, day, down=(), live=False):
        self.raw, self.day, self.down, self.live = raw, day, down, live; self.px = {}
        for k, t, m in (('ndx', '^NDX', 1), ('vix', '^VIX', -5), ('QQQ', 'QQQ', 1), ('QLD', 'QLD', 2), ('TQQQ', 'TQQQ', 3)):
            b = {d: (x if isinstance(x, tuple) else (x, x, x)) for d, x in raw[k].items()}; d = max(b)
            while d < day: n = cal.step(d); b[n] = tuple(v*(1+m*.01) for v in b[d]); d = n
            self.px[t] = b
        w = lambda rows: {r['date']: (float(r['close']),)*3 for r in rows}
        self.px['^GSPC'] = w(raw['sp500_w']); self.px['SOXX'] = w(raw['soxx_w'])
    def __call__(self, url, tries=3, binary=False, timeout=30, accept='*/*'):
        if any(x in url for x in self.down): raise RuntimeError('차단')
        if 'yahoo' in url:
            t = url.split('/chart/')[1].split('?')[0].replace('%5E', '^'); a = datetime.fromtimestamp(int(url.split('period1=')[1].split('&')[0]), timezone.utc).date().isoformat()
            if t not in self.px: raise RuntimeError('없음')
            b = [(d, x) for d, x in sorted(self.px[t].items()) if d >= a]; ts = [int((cal.close_time(d)-timedelta(hours=6)).timestamp()) for d, _ in b]
            at = cal.close_time(self.day) - timedelta(hours=2) if self.live else cal.close_time(self.day)
            return json.dumps(dict(chart=dict(result=[dict(meta=dict(symbol=t, exchangeTimezoneName='America/New_York', regularMarketTime=int(at.timestamp())), timestamp=ts, indicators=dict(quote=[dict(close=[x[0] for _, x in b], high=[x[1] for _, x in b])], adjclose=[dict(adjclose=[x[2] for _, x in b])]))])))
        if 'fredgraph' in url:
            s = url.split('id=')[1].split('&')[0]; k = dict(DGS3MO='m3', DGS2='y2', DGS10='y10', BAA10Y='baa').get(s)
            if k: last = self.raw['rates'][max(self.raw['rates'])][k]; return 'observation_date,x\n2026-12-25,\n' + '\n'.join(f'{d},{last}' for d in sorted(self.px['^NDX']) if '2026-12-30' < d < self.day)
            if s == 'NASDAQ100': return 'observation_date,x\n' + '\n'.join(f'{d},{x[0]}' for d, x in sorted(self.px['^NDX'].items())[-30:])
            if s == 'VIXCLS': return 'observation_date,x\n' + '\n'.join(f'{d},{x[0]}' for d, x in sorted(self.px['^VIX'].items())[-30:])
            j = dict(WALCL=0, WDTGAL=1, WLRRAL=2).get(s)
            if j is not None: return 'observation_date,x\n' + '\n'.join(f'{d},{x[j]}' for d, x in sorted(self.raw['fed'].items())[-3:])
            if s == 'BAMLH0A0HYM2': return 'observation_date,x\n2026-12-31,3.5\n'
        if 'VIX_History' in url: return 'DATE,OPEN,HIGH,LOW,CLOSE\n' + '\n'.join(f'{d[5:7]}/{d[8:]}/{d[:4]},1,1,1,{x[0]}' for d, x in sorted(self.px['^VIX'].items())[-300:])
        raise RuntimeError('차단 ' + url[:60])
def run(web, raw, now):
    with mock.patch.object(fetch, 'get', web): return fetch.update(raw, U(now))
class T(unittest.TestCase):
    def test_holidays(self):
        for y, s in NYSE.items():
            d = y[1:]+'-01-01'; got = []
            while d[:4] == y[1:]:
                if cal.D(d).weekday() < 5 and not cal.is_session(d): got.append(d[5:])
                d = cal.shift(d, 1)
            self.assertEqual(' '.join(got), s)
        for d in '2027-11-26 2028-07-03 2028-11-24 2029-07-03 2029-11-23 2029-12-24'.split(): self.assertEqual(cal.close_time(d).hour, 13)
    def test_dst(self):
        """겨울에는 한국시간 오전 6시, 여름에는 오전 5시 마감"""
        k = lambda d: cal.close_time(d).astimezone(build.KST).strftime('%m-%d %H:%M')
        self.assertEqual([k(d) for d in ('2027-03-12', '2027-03-15', '2027-11-05', '2027-11-08', '2027-11-26')], ['03-13 06:00', '03-16 05:00', '11-06 05:00', '11-09 06:00', '11-27 03:00'])
        self.assertEqual(cal.last_closed(U('2027-07-06T20:30:00')), '2027-07-02'); self.assertEqual(cal.last_closed(U('2027-07-06T20:50:00')), '2027-07-06')
        self.assertEqual(cal.last_closed(U('2027-01-04T20:50:00')), '2026-12-31'); self.assertEqual(cal.last_closed(U('2027-01-04T21:50:00')), '2027-01-04')
    def test_normal_day(self):
        raw = frozen(); t, rep = run(Web(frozen(), '2027-01-04'), raw, '2027-01-04T22:17:00'); self.assertEqual(t, '2027-01-04')
        out, why, _ = engine.replay(raw); self.assertIsNone(why); self.assertEqual(out[-1]['bar']['date'], '2027-01-04'); self.assertEqual(out[-1]['bar']['next'], '2027-01-05')
        self.assertTrue(all(r['ok'] for r in rep if r['name'] in ('나스닥100', 'VIX', 'QQQ', 'QLD', 'TQQQ', '미국 국채 금리')), rep)
    def test_backup_and_gap(self):
        """Yahoo와 Cboe가 막혀도 FRED로 판정한다. 사흘 밀려도 순서대로 채운다."""
        raw = frozen(); run(Web(frozen(), '2027-01-07', ('yahoo', 'cboe')), raw, '2027-01-07T23:50:00')
        self.assertEqual([d for d in sorted(raw['ndx']) if d > '2026-12-31'], ['2027-01-04', '2027-01-05', '2027-01-06', '2027-01-07']); self.assertIsNotNone(raw['vix'].get('2027-01-07'))
    def test_rate_wait(self):
        """전일 금리가 아직 없으면 판정을 미루고 이유를 알린다."""
        raw = frozen(); run(Web(frozen(), '2027-01-05', ('fred', 'treasury')), raw, '2027-01-05T22:17:00'); out, why, _ = engine.replay(raw)
        self.assertEqual(out[-1]['bar']['date'], '2026-12-31'); self.assertIn('국채 금리 2026-12-31', why)
    def test_all_down(self):
        raw = frozen(); t, rep = run(Web(frozen(), '2027-01-04', ('http',)), raw, '2027-01-04T22:17:00'); self.assertEqual(max(raw['ndx']), '2026-12-31'); self.assertFalse(rep[0]['ok'])
    def test_intraday_not_used(self):
        raw = frozen(); run(Web(frozen(), '2027-01-04', ('cboe', 'fred', 'naver'), live=True), raw, '2027-01-04T18:00:00'); self.assertNotIn('2027-01-04', raw['ndx'])
        raw = frozen(); run(Web(frozen(), '2027-01-04', ('cboe', 'fred', 'naver'), live=True), raw, '2027-01-04T22:17:00'); self.assertNotIn('2027-01-04', raw['ndx'])
    def test_split(self):
        """3대1 분할로 과거 가격이 바뀌어도 수익률은 그대로다."""
        raw = frozen(); w = Web(frozen(), '2027-01-04'); a = raw['TQQQ']['2024-01-03'][2]/raw['TQQQ']['2012-01-03'][2]
        w.px['TQQQ'] = {d: tuple(v/3 for v in x) for d, x in w.px['TQQQ'].items()}; run(w, raw, '2027-01-04T22:17:00')
        self.assertAlmostEqual(raw['TQQQ']['2024-01-03'][2]/raw['TQQQ']['2012-01-03'][2], a, 9); self.assertLess(raw['TQQQ']['2012-01-03'][0]*2.9, frozen()['TQQQ']['2012-01-03'][0])
    def test_parsers(self):
        x = '<m:properties><d:NEW_DATE m:type="Edm.DateTime">2026-12-30T00:00:00</d:NEW_DATE><d:BC_3MONTH m:type="Edm.Double">4.46</d:BC_3MONTH><d:BC_2YEAR>4.83</d:BC_2YEAR><d:BC_10YEAR>5.06</d:BC_10YEAR></m:properties>'
        self.assertEqual(fetch.parse_treasury(x), {'2026-12-30': dict(m3=4.46, y2=4.83, y10=5.06)})
        b = io.BytesIO()
        with zipfile.ZipFile(b, 'w') as z: z.writestr('a.csv', 'FREQ,TITLE,Series,2026-Q1,2026-Q2\nQ,"a, b",Q:USD:3P:N:A:I:B:771,7.303,8.052\n')
        self.assertEqual(fetch.parse_gli(b.getvalue()), {'2026Q1': 7.303, '2026Q2': 8.052})
        n = lambda t, c: dict(localTradedAt=t, closePrice=c, highPrice='30,000', stockExchangeType=dict(nationCode='USA'))
        self.assertEqual(fetch.parse_naver(json.dumps([n('2027-01-04T12:00:00-05:00', '1'), n('2026-12-31T16:00:00-05:00', '27,264.36')]), '2027-01-04'), {'2026-12-31': (27264.36, 30000.0, 27264.36)})
        self.assertEqual(fetch.parse_analysis('{"status":200,"data":[{"t":"2026-12-31","o":1,"h":669.5,"c":662.5,"a":662.5}]}', '2026-12-31')['2026-12-31'][2], 662.5)
        self.assertEqual([liquidity.quarter(m, 5) for m in ('2026-12', '2027-02', '2027-01')], ['2026Q2', '2026Q3', '2026Q2'])
    def test_whole_run(self):
        """수집부터 화면 자료까지 한 번에. 공개 기록은 덮어쓰지 않는다."""
        raw = frozen(); t, rep = run(Web(frozen(), '2027-01-05'), raw, '2027-01-05T22:17:00')
        with tempfile.TemporaryDirectory() as tmp:
            led = [r for r in store.rows('ledger') if r['signal'] <= '2026-12-31']; z = [r for r in store.rows('z7') if r['month'] <= '2026-12']
            with mock.patch.object(store, 'ROOT', Path(tmp)):
                store.save('ledger', list(led[0]), [list(r.values()) for r in led]); store.save('z7', list(z[0]), [list(r.values()) for r in z])
                d, fresh = build.build(raw, t, rep, U('2027-01-05T22:17:00'), Path(tmp)/'d.json'); self.assertEqual([r['signal'] for r in fresh], ['2027-01-04', '2027-01-05']); self.assertTrue(d['ok'])
                d, fresh = build.build(raw, t, rep, U('2027-01-05T23:17:00'), Path(tmp)/'d.json'); self.assertEqual(fresh, []); self.assertEqual(d['ledger']['n'], 16)
if __name__ == '__main__': unittest.main()
