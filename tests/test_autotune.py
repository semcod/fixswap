import unittest
from fixswap.autotune import tune
class TestTune(unittest.TestCase):
    def setUp(self):
        self.hw=dict(effective_bytes=64*1024**3,cpu=16,swaps=[dict(medium='nvme')],container=False,cgroup_limited=False,psi=True)
    def test_baseline(self):
        r=tune(self.hw); self.assertEqual(r['policy']['reserve'],20); self.assertIsNone(r['trial_candidate']); self.assertFalse(r['apply'])
    def test_evidence(self):
        rows=[dict(swappiness=10,windows=20,median_cost=3,oom=0),dict(swappiness=20,windows=20,median_cost=1,oom=1),dict(swappiness=100,windows=20,median_cost=0,oom=0)]
        r=tune(self.hw,rows); self.assertEqual(r['trial_candidate'],10); self.assertEqual(r['policy']['high'],60)
    def test_small_sample(self):
        self.assertIsNone(tune(self.hw,[dict(swappiness=10,windows=2,median_cost=1,oom=0)])['trial_candidate'])
