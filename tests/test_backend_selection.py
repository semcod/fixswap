import unittest
from fixswap.backend_selection import choose, resolve


def trial(backend, elapsed):
    return dict(backend=backend, confirmed=True, exit_code=0, elapsed_seconds=elapsed,
                report=dict(integrity=True, verdict='observed-recovery', result=dict(
                    vm_swap_before_kib=16384, vm_swap_after_kib=12288,
                    observed_present_bytes=4194304, stop='scan complete', errors=0)))


class BackendSelectionTests(unittest.TestCase):
    def test_fastest(self):
        self.assertEqual(choose({'runs':[trial('pread',2)]*3+[trial('process-vm-readv',1)]*3}), 'process-vm-readv')
    def test_reject_failed(self):
        rows=[trial('pread',1) for _ in range(3)]
        rows[0]['report']['integrity']=False
        with self.assertRaises(ValueError): choose({'runs':rows})
    def test_missing_report(self):
        with self.assertRaises(ValueError): resolve('auto')
    def test_reject_no_progress(self):
        rows=[trial('pread',1) for _ in range(3)]
        rows[0]['report']['result']['vm_swap_after_kib']=16384
        with self.assertRaises(ValueError): choose({'runs':rows})
