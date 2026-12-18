import unittest
from fixswap.managed_service import render, quote, UNITS

class ManagedServiceTests(unittest.TestCase):
    def test_diagnostic_only(self):
        units=render('/home/tom/.venv/bin/fixswap','/home/tom/identities.json')
        self.assertEqual(set(units),set(UNITS))
        for body in units.values():
            self.assertNotIn('--apply',body)
            self.assertIn('Restart=no',body)
            self.assertIn('MemoryMax=256M',body)
    def test_quote(self):
        self.assertEqual(quote('/a b/%x/$x'),'"/a b/%%x/$$x"')
        with self.assertRaises(ValueError): quote('a\nb')
