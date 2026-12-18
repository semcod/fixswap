import unittest
from fixswap.calibration import recommend
from fixswap.bus import handlers

class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.s=dict(ram=55,mempsi=0,iopsi=0,cpupsi=10,swap=80,oom=0)
        self.k=dict(mode='recover',swap_out_mib_s=0)
    def check(self, **kw):
        return recommend([self.s,dict(self.s,**kw)],self.k)
    def test_low(self): self.assertEqual(self.check()['rate_mib'],4)
    def test_cpu(self): self.assertEqual(self.check(cpupsi=65)['rate_mib'],1)
    def test_oom(self): self.assertEqual(self.check(oom=1)['mode'],'protect')
    def test_reserve(self): self.assertEqual(self.check(ram=27)['mode'],'protect')
    def test_pressure(self): self.assertEqual(self.check(iopsi=1)['mode'],'defer')
    def test_invalid(self): self.assertEqual(self.check(ram=float('nan'))['mode'],'protect')
    def test_natural(self):
        self.k['mode']='observe'; self.assertEqual(self.check()['mode'],'observe')
    def test_swapout(self):
        self.k.update(mode='observe',swap_out_mib_s=4); self.assertEqual(self.check()['mode'],'defer')
    def test_reader(self): self.assertEqual(handlers()['policy/calibrate'][1],'reader')
