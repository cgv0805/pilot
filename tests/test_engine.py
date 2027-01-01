"""기존 정답 4,224행(reference.csv)과 경계 조건을 확인한다. python3 -m unittest"""
import csv, unittest
from pathlib import Path
from pilot import cal, engine, store
REF = {r['execution']: r for r in csv.DictReader((Path(__file__).parent/'reference.csv').open())}
RAW = store.load()
def bar(**k):
    return dict(dict(ndx=100, ma200=100, ma250=100, ma1000=80, high252=100, low61=80, vix=20, vix10=20, vix20=22, curve=1, rise=0, baa=2, gap=None, month=None), **k)
class T(unittest.TestCase):
    def test_reference(self):
        for guard in (False, True):
            out, why, _ = engine.replay(RAW, guard)
            got = {o['bar']['next']: o for o in out}
            bad = [e for e, r in REF.items() if (got[e]['direct'], got[e]['isa']) != (float(r['direct']), float(r['isa']))]
            self.assertEqual((len(REF), bad), (4224, []))
    def test_future_blind(self):
        """뒤의 자료를 지워도 앞의 판정은 같다."""
        cut = dict(RAW); cut['ndx'] = {d: x for d, x in RAW['ndx'].items() if d <= '2020-03-20'}
        a = {o['bar']['date']: o['direct'] for o in engine.replay(RAW)[0]}
        for o in engine.replay(cut)[0]: self.assertEqual(o['direct'], a[o['bar']['date']])
    def test_guard(self):
        s = engine.initial(); s['base'] = 2.25
        b = bar(ndx=84, vix10=17)
        self.assertEqual(engine.decide(s, b)[2], 2.25)
        self.assertEqual(engine.decide(s, b, False)[2], 3)
        s['base'] = 3.0; self.assertEqual(engine.decide(s, b)[2], 3)
    def test_edges(self):
        s = engine.initial()
        self.assertFalse(engine.decide(s, bar(ndx=101))[0]['up200'])
        self.assertTrue(engine.decide(s, bar(ndx=101.01))[0]['up200'])
        self.assertTrue(engine.decide(s, bar(ndx=85))[0]['brake'])
        self.assertEqual(engine.decide(s, bar(month=1))[2], 1)
    def test_missing(self):
        """VIX가 하루 비면 0으로 채우지 않고 그 전날에서 멈춘다."""
        cut = dict(RAW); cut['vix'] = dict(RAW['vix']); day = sorted(RAW['ndx'])[-1]; del cut['vix'][day]
        out, why, _ = engine.replay(cut); self.assertIn('VIX', why); self.assertLess(out[-1]['bar']['date'], day)
    def test_calendar(self):
        d = [x for x in RAW['ndx'] if '2007-06-01' <= x]
        x = min(d)
        while x < max(d): self.assertIn(x, RAW['ndx']); x = cal.step(x)
        self.assertTrue(all(cal.is_session(x) for x in d))
        self.assertEqual(cal.step('2026-12-31'), '2027-01-04')
if __name__ == '__main__': unittest.main()
