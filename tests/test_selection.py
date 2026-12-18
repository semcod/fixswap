import unittest
from fixswap.multi_recovery import select_identities, main

class SelectionTests(unittest.TestCase):
    def test_explicit(self):
        self.assertEqual(select_identities(lambda n,a: a,[123,456]),[{'pid':123},{'pid':456}])
    def test_duplicate(self):
        with self.assertRaises(ValueError): select_identities(None,[123,123])
    def test_discover(self):
        self.assertEqual(select_identities(lambda n,a:[{'identity':{'pid':123}}],discover=True),[{'pid':123}])
    def test_discover_apply_rejected(self):
        with self.assertRaises(SystemExit) as e: main(['--discover','--apply'])
        self.assertEqual(e.exception.code,2)
