import ctypes, os, unittest
from fixswap.page_recovery import read_remote, recover

class RemoteRead(unittest.TestCase):
    def test_self_read(self):
        buf=ctypes.c_ubyte(42)
        try:
            self.assertTrue(read_remote(os.getpid(), ctypes.addressof(buf)))
        except OSError as e:
            if e.errno in (1,38): self.skipTest(str(e))
            raise
        self.assertEqual(buf.value,42)
    def test_invalid_address(self):
        with self.assertRaises(OSError): read_remote(os.getpid(),0)
    def test_invalid_backend(self):
        with self.assertRaises(ValueError): recover(1234,backend='unknown')
