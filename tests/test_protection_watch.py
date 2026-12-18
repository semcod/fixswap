import unittest
from fixswap.protection_watch import ProtectionWatch
from fixswap.uncrash_bridge import advice

class WatchTests(unittest.TestCase):
    def step(self,w,ram,t,io=0):
        s=dict(ram=ram,mempsi=0,iopsi=io,cpupsi=0)
        return w.update(s,advice(s),t)
    def test_cooldown(self):
        w=ProtectionWatch()
        self.assertTrue(self.step(w,15,0)['recommendation'])
        self.assertIsNone(self.step(w,15,10))
        self.assertTrue(self.step(w,15,120)['recommendation'])
    def test_hysteresis(self):
        w=ProtectionWatch()
        self.step(w,15,0)
        self.assertIsNone(self.step(w,22,10))
        self.assertEqual(self.step(w,25,20)['state'],'normal')
    def test_pressure(self):
        w=ProtectionWatch()
        self.assertIsNone(self.step(w,15,0,6)['recommendation'])
        self.assertTrue(self.step(w,15,10)['recommendation'])
