import unittest
from fixswap.tui import protection_line

class ProtectionDisplayTests(unittest.TestCase):
    def test_unknown(self):
        self.assertIn('unverified', protection_line(None))
    def test_active_not_verified(self):
        line=protection_line({'cli_on_path':True,'service':'active'})
        self.assertIn('service active',line)
        self.assertIn('snapshot unverified',line)
    def test_untrusted_service(self):
        self.assertIn('service unknown',protection_line({'service':'\x1b[2J'}))
