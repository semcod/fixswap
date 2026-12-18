import unittest
from unittest.mock import patch
from fixswap.bus import handlers,Session
class BusTests(unittest.TestCase):
    def test_status(self):
        with patch('fixswap.bus.memory',return_value={'available_kib':42}):
            self.assertEqual(handlers()['memory/status'][0]({},None),{'available_kib':42})
    def test_reject_target(self):
        with self.assertRaises(ValueError): handlers()['swap/configure'][0]({'target':201,'expected':60},None)
    def test_dry_run(self):
        with patch('fixswap.bus.SWAPPINESS') as p:
            p.read_text.return_value='60'
            handlers()['swap/configure'][0]({'target':1,'expected':60},None)
            p.write_text.assert_not_called()
    def test_conflict(self):
        with patch('fixswap.bus.SWAPPINESS') as p:
            p.read_text.return_value='10'
            with self.assertRaises(ValueError): handlers()['swap/configure'][0]({'target':1,'expected':60},None)
