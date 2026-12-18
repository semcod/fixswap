import unittest,sys
sys.path.insert(0,'lab')
from kernel_matrix import delta,validate
class KernelMatrix(unittest.TestCase):
    def test_delta(self): self.assertEqual(delta({'in':1},{'in':3}),{'in':2})
    def test_reset(self):
        with self.assertRaises(ValueError): delta({'in':3},{'in':1})
    def test_disk(self): validate('disk',{'swaps':'header\n/dev/sda partition 1 0 -2','zswap':'N','zram':[]})
    def test_wrong_mode(self):
        with self.assertRaises(ValueError): validate('zswap',{'swaps':'header\n/dev/sda partition 1 0 -2','zswap':'N','zram':[]})
