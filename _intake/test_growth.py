import unittest,datetime as dt
from growth import graph,trend,build
class Growth(unittest.TestCase):
    def test_dates(self):
        end=dt.date(2026,12,29)
        s={'2026-12-29':150,'2026-12-22':100,'2026-11-29':0}
        self.assertEqual(trend(s,end,7)['pct'],50)
        self.assertIsNone(trend(s,end,30))
        self.assertIsNone(trend(s,end,1))
        self.assertEqual(graph(s)[-1]['x'],488)
    def test_counts(self):
        rows=[dict(id='sample',cat='groups',group=True,num=100,label='그룹방',observed='2026-12-28'),dict(suspended=True)]
        d=build(rows,{},dt.date(2026,12,29),{'sample':120})
        self.assertEqual(d['total'],1)
        self.assertEqual(d['periods'][1]['leaders'],['sample'])
        self.assertEqual(d['periods'][0]['eligible'],0)
