import os, struct, tempfile, unittest
from fixswap.page_recovery import addresses, state, PAGE, SWAPPED, PRESENT, recover

class Pages(unittest.TestCase):
    def test_scan(self):
        with tempfile.TemporaryFile() as f:
            f.write(struct.pack('=QQQQ',0,SWAPPED,PRESENT,SWAPPED)); f.flush()
            self.assertEqual(list(addresses(f.fileno(),[(0,4*PAGE)],3)),[PAGE])
            self.assertEqual(state(f.fileno(),3*PAGE),SWAPPED)
    def test_short(self):
        with tempfile.TemporaryFile() as f:
            with self.assertRaises(OSError): state(f.fileno(),0)
    def test_requires_identity(self):
        with self.assertRaises(ValueError): recover(12345,apply=True)
    def test_reserve(self):
        with self.assertRaises(ValueError): recover(12345,reserve=10)
