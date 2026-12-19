import unittest
from fixswap.recovery_window import assess
class WindowTests(unittest.TestCase):
    def probe(self, rate):
        t=[0.0]
        return assess(2,read=lambda:int(t[0]*rate),clock=lambda:t[0],sleep=lambda x:t.__setitem__(0,t[0]+x))
    def test_quiet(self):
        r=self.probe(1000); self.assertTrue(r['ready']); self.assertFalse(r['authorized']); self.assertEqual(r['samples'],4)
    def test_busy(self):
        self.assertFalse(self.probe(50000)['ready'])
    def test_reset(self):
        t=[0.0]; self.assertRaises(ValueError,assess,2,read=lambda:100-int(t[0]*100),clock=lambda:t[0],sleep=lambda x:t.__setitem__(0,t[0]+x))
