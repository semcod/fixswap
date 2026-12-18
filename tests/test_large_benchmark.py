import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'lab'))
from large_benchmark import run_batches, sufficient

class LargeBenchmarkTest(unittest.TestCase):
    def test_bounds(self):
        calls=[]
        def read(pid, **kw):
            calls.append(kw['limit_mib'])
            return dict(observed_present_bytes=kw['limit_mib']*1024**2, read_calls=1, stop='scan complete', errors=0)
        values=iter([256*1024,0])
        r=run_batches(123, {}, 256, 'pread', 4, read, lambda _:next(values))
        self.assertEqual(calls,[64]*4)
        self.assertEqual(r['net_mib'],256)
    def test_stop(self):
        r=run_batches(123, {}, 256, 'pread', 4, lambda *a,**k:dict(observed_present_bytes=0,read_calls=0,stop='pressure or reserve',errors=0),lambda _:1024)
        self.assertEqual(r['attempted_mib'],64)
        self.assertEqual(r['stop'],'pressure or reserve')
    def test_preflight(self):
        self.assertFalse(sufficient(dict(swap_total_kib=0,swap_used_kib=0,available_kib=999999,total_kib=1000000),64))
