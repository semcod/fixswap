import unittest,tempfile
from pathlib import Path
from fixswap.workloads import inventory,classify
class WorkloadsTest(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify('ollama','/docker/a'),'ollama')
        self.assertEqual(classify('python','/docker/a'),'container')
        self.assertEqual(classify('chrome','/user'),'browser')
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); proc=root/'proc'; cg=root/'cg'; (proc/'123').mkdir(parents=True); (proc/'self').mkdir(); cg.mkdir()
            (proc/'123/status').write_text('Name: ollama\nVmRSS: 100 kB\nVmSwap: 50 kB\n'); (proc/'self/cgroup').write_text('0::/\n'); (cg/'memory.current').write_text('95'); (cg/'memory.max').write_text('100')
            result=inventory(proc,cg); self.assertEqual(result['workloads']['ollama']['swap_kib'],50); self.assertTrue(result['cgroups'][0]['near_limit']); self.assertEqual(len(result['notes']),2)
