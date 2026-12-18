import unittest
import importlib.util
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('monitor_benchmark',Path(__file__).resolve().parents[1]/'lab/monitor_benchmark.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class MonitorBenchmarkTest(unittest.TestCase):
    def test_summary(self):
        self.assertEqual(m.summarize([dict(mode='monitor',cpu_one_core_pct=x) for x in (1,3,2)])['monitor']['median_cpu_one_core_pct'],2)
    def test_baseline_never_calibrates(self):
        with patch.object(m,'assess') as assess, patch.object(m.time,'sleep'):
            result=m.trial('baseline',2)
        assess.assert_not_called(); self.assertEqual(result['decisions'],[])
