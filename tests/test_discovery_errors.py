import unittest
from fixswap.continuous import campaign
from fixswap.multi_recovery import multi

IDENT = {'pid': 42, 'start_ticks': 1, 'boot_id': 'test'}

class DiscoveryErrorTests(unittest.TestCase):
    def test_campaign_rejects_error_response(self):
        def call(*args):
            return {'ok': False, 'error': {'code': 'EXECUTION_ERROR'}}
        with self.assertRaises(RuntimeError):
            campaign(call, pid=42, expected_identity=IDENT, apply=True)

    def test_dynamic_skips_inaccessible_candidate(self):
        ids = [dict(pid=i, start_ticks=1, boot_id='b') for i in (2, 3)]
        rows = [dict(pid=i['pid'], identity=i, swap_kib=8192) for i in ids]
        def run(call, **kw):
            if kw['pid'] == 2:
                raise RuntimeError('page recovery unavailable: EXECUTION_ERROR')
            return dict(attempted_mib=kw['total_mib'], observed_bytes=0, stop='budget reached')
        result = multi(lambda *a: rows, ids, total_mib=4, until_reserve=True, apply=True,
                       identify=lambda *a: None, run=run,
                       observe=lambda: dict(total_kib=102400, available_kib=51200))
        self.assertEqual([r['pid'] for r in result['results']], [2, 3])
        self.assertEqual(result['results'][0]['stop'], 'candidate error')
        self.assertEqual(result['attempted_mib'], 4)
