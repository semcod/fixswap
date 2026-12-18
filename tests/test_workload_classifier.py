import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fixswap.workload_classifier import classify, inventory
from fixswap.bus import handlers

class WorkloadClassifierTest(unittest.TestCase):
    def test_credentials(self):
        self.assertEqual(classify('gnome-keyring-d')['suggested_priority'],'exclude')
        self.assertEqual(classify('ssh-agent')['category'],'credentials')
    def test_workloads(self):
        for name,kind in [('cline','coding-agent'),('java','jvm'),('qemu-system-x86','virtual-machine'),('uvicorn','api-server'),('llama-server','local-llm')]:
            self.assertEqual(classify(name)['category'],kind)
    def test_container_independent(self):
        r=classify('uvicorn','0::/system.slice/docker-abc.scope')
        self.assertTrue(r['container_hint']); self.assertFalse(r['authorized'])
    def test_unknown(self):
        self.assertEqual(classify('unrecognized')['suggested_priority'],'review')
    def test_inventory(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'42'; p.mkdir(); (p/'status').write_text('Name: cline\nVmSwap: 32768 kB\nVmRSS: 100 kB\n'); (p/'cgroup').write_text('0::/user.slice\n')
            r=inventory(root=Path(d),identify=lambda pid:{'pid':pid})
            self.assertEqual(r['rows'][0]['category'],'coding-agent'); self.assertFalse(r['rows'][0]['authorized'])
    def test_reader(self):
        self.assertEqual(handlers()['workload/classify'][1],'reader')
