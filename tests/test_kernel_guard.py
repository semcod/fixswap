import unittest
from fixswap.kernel_guard import decision

class KernelGuardTests(unittest.TestCase):
    def sample(self,t,used,ins=0,outs=0):
        return dict(timestamp=t,page_size=4096,pswpin=ins,pswpout=outs,swap_used_kib=used,slab_kib=100,reclaimable_kib=50)
    def test_native(self):
        self.assertEqual(decision(self.sample(1,100000),self.sample(3,80000,5000))['mode'],'observe')
    def test_growth(self):
        self.assertEqual(decision(self.sample(1,100000),self.sample(3,110000,0,5000))['mode'],'defer')
    def test_idle(self):
        self.assertEqual(decision(self.sample(1,100000),self.sample(3,100000))['mode'],'recover')
    def test_reset(self):
        with self.assertRaises(ValueError): decision(self.sample(1,100000,10),self.sample(3,100000))
