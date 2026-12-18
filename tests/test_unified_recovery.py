import unittest
from unittest.mock import patch
from fixswap import auto,tui
class UnifiedTests(unittest.TestCase):
    def test_auto_routes_explicit_mode(self):
        with patch('fixswap.multi_recovery.main') as run:
            auto.main(['--recover-swap','--identities','[]'])
            run.assert_called_once_with(['--identities','[]','--until-reserve'])
    def test_campaign_scope(self):
        plan=dict(expected_identity={'pid':123},reserve=20,rate_mib=4,backend='pread')
        with patch('fixswap.tui.Session') as session, patch('fixswap.multi_recovery.multi') as multi:
            tui.execute_campaign('state',plan,16)
            session.assert_called_once_with('state',apply=True)
            args,kw=multi.call_args
            self.assertEqual(args[1],[{'pid':123}])
            self.assertEqual(kw['total_mib'],16)
            self.assertTrue(kw['until_reserve'])
            self.assertEqual(kw['max_rate_mib'],4)
