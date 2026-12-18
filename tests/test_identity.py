import os, unittest
from unittest.mock import patch
from fixswap.identity import identity, verify
from fixswap.bus import handlers
class IdentityTests(unittest.TestCase):
    def test_self(self):
        x=identity(os.getpid()); self.assertEqual(x['pid'],os.getpid()); self.assertGreater(x['start_ticks'],0); verify(os.getpid(),x)
    def test_reuse(self):
        with patch('fixswap.identity.identity',return_value={'pid':123,'start_ticks':2}):
            with self.assertRaises(ValueError): verify(123,{'pid':123,'start_ticks':1})
    def test_invalid(self):
        with self.assertRaises(ValueError): identity(1)
    def test_handler(self):
        fn,role=handlers()['process/identity']; self.assertEqual(role,'reader'); self.assertEqual(fn({'pid':os.getpid()},None),identity(os.getpid()))
