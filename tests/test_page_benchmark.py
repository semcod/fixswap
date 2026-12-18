import importlib.util
import unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location('page_benchmark', Path(__file__).resolve().parents[1]/'lab/page_benchmark.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class BenchmarkTest(unittest.TestCase):
    def test_verdict(self):
        self.assertEqual(mod.verdict(4096, 2048, {'present_after': 512}), 'observed-recovery')
        self.assertEqual(mod.verdict(4096, 4096, {'present_after': 512}), 'no-confirmed-recovery')
        self.assertEqual(mod.verdict(0, 0, {}), 'inconclusive')
    def test_target_bound(self):
        with self.assertRaises(ValueError):
            mod.target(1)
