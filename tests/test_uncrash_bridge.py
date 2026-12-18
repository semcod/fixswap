import unittest
from unittest.mock import patch
from fixswap.uncrash_bridge import status, advice

class BridgeTests(unittest.TestCase):
    def test_root_does_not_query_user_bus(self):
        with patch('fixswap.uncrash_bridge.os.geteuid', return_value=0), patch('fixswap.uncrash_bridge.subprocess.run') as run:
            self.assertFalse(status()['protection_verified'])
            run.assert_not_called()
    def test_warning(self):
        self.assertEqual(advice(dict(ram=15,mempsi=0,iopsi=0,cpupsi=0))['action'],'request-lightweight-snapshot')
    def test_pressure(self):
        self.assertEqual(advice(dict(ram=15,mempsi=0,iopsi=5,cpupsi=0))['action'],'defer')
    def test_missing(self):
        self.assertEqual(advice({})['risk'],'unknown')
