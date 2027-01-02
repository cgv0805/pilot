"""월말 기록. 기준값은 공동연구에서 두 사람이 따로 계산해 맞춘 연습장 표(pilot-lab #29)."""
import unittest
from pilot import store, watch

class Watch(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.raw = store.load(); cls.z = [r for r in store.rows('z7')]
    def test_known_months(self):
        for m, want in REF.items():
            s = watch.state(m, self.z, self.raw); self.assertEqual((s['low'], s['late'], s['ma200'], s['credit']), want, m)
    def test_once(self):
        rows = [dict(month=watch.START, low=9)]; n = [r for r in self.z if r['month'] <= watch.START]
        watch.update(rows, n, self.raw, 'x'); self.assertEqual(rows, [dict(month=watch.START, low=9)])
    def test_future_blind(self):
        cut = '2022-02-01'; raw = dict(self.raw, QQQ={d: x for d, x in self.raw['QQQ'].items() if d < cut}, ndx={d: x for d, x in self.raw['ndx'].items() if d < cut}, rates={d: x for d, x in self.raw['rates'].items() if d < cut})
        self.assertEqual(watch.state('2022-01', self.z, raw), watch.state('2022-01', self.z, self.raw))

REF = {'2008-06': (1, 1, 1, 0), '2012-05': (0, 0, 0, 0), '2018-06': (1, 0, 0, 1), '2018-10': (1, 1, 1, 0), '2020-09': (1, 1, 0, 0), '2021-09': (1, 1, 0, 0), '2022-01': (1, 1, 1, 0), '2022-06': (1, 1, 1, 1), '2025-12': (1, 0, 0, 1), '2026-05': (1, 1, 0, 1)}
if __name__ == '__main__': unittest.main()
