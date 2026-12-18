import unittest
from fixswap.adaptive_recovery import Feedback
class FeedbackTests(unittest.TestCase):
    def test_increase_bounded(self):
        f=Feedback()
        for _ in range(2): f.update(4,4*1048576,4,{'net_decrease_mib_s':0},{'mode':'recover','net_decrease_mib_s':1},1)
        self.assertEqual(f.select(4),2)
        self.assertEqual(f.select(1),1)
    def test_backoff(self):
        f=Feedback(); f.cap=4
        r=f.update(4,4*1048576,1,{'net_decrease_mib_s':2},{'mode':'defer','net_decrease_mib_s':3},4)
        self.assertEqual(f.cap,2); self.assertFalse(r['causal_attribution'])
    def test_missing(self):
        f=Feedback(); self.assertEqual(f.update(0,0,1,{}, {},1)['reason'],'backoff')
