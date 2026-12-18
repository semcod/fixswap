import unittest
from unittest.mock import patch
from fixswap.probe import probe
class ProbeTests(unittest.TestCase):
    def test_bounds(self):
        for kwargs in ({'size_mib':9},{'repeats':0},{'reserve':0}):
            with self.assertRaises(ValueError): probe(**kwargs)
    @patch('fixswap.probe.guard',return_value={})
    def test_roundtrip(self,guard):
        r=probe(1,1); self.assertEqual(len(r['rows']),8-2*len(r['missing_codecs'])); self.assertIsNone(r['policy_recommendation']); self.assertTrue(all(x['encode_mib_s']>0 for x in r['rows']))
    @patch('fixswap.probe.guard',side_effect=ValueError('pressure'))
    def test_pressure(self,guard):
        with self.assertRaises(ValueError): probe()
