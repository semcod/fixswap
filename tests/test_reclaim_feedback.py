import unittest
from fixswap.reclaim_feedback import evaluate
class Feedback(unittest.TestCase):
    def test_outcomes(self):
        a=dict(identity={'pid':2},swap_kib=10000,rss_kib=1000)
        s=dict(ram=60,mempsi=0,iopsi=0,cpupsi=0,oom=0)
        for delta,expected in [(1000,'effective'),(0,'ineffective')]:
            self.assertEqual(evaluate(a,dict(a,swap_kib=10000-delta),s,s,4194304)['outcome'],expected)
        self.assertEqual(evaluate(a,a,s,dict(s,ram=19),4194304)['outcome'],'pressure')
        self.assertEqual(evaluate(a,a,s,s,0)['outcome'],'invalid')
    def test_identity(self):
        a=dict(identity=1,swap_kib=100,rss_kib=10)
        self.assertEqual(evaluate(a,dict(a,identity=2),{}, {},100)['outcome'],'invalid')
