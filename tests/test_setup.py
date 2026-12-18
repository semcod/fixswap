import unittest
from fixswap.setup import recommend,GIB,inventory
from fixswap.bus import handlers
class SetupTests(unittest.TestCase):
    def hw(self,medium='nvme',ram=64,cpu=16,**kw):
        return dict(ram_bytes=ram*GIB,effective_bytes=ram*GIB,cpu=cpu,container=False,cgroup_limited=False,psi=True,swaps=[{'medium':medium}],**kw)
    def test_workstation(self):
        r=recommend(self.hw(),20,'ai'); self.assertEqual(r['reserve_gib'],12.8); self.assertEqual(r['zram_candidate_gib'],16)
    def test_hdd(self): self.assertEqual(recommend(self.hw('hdd'))['policy']['high'],20)
    def test_zram(self): self.assertEqual(recommend(self.hw('zram'))['policy']['high'],100)
    def test_container(self):
        h=self.hw(); h['container']=True; self.assertFalse(recommend(h)['host_auto_eligible'])
    def test_small(self): self.assertEqual(recommend(self.hw(ram=1,cpu=1))['zram_candidate_gib'],0)
    def test_no_psi(self):
        h=self.hw(); h['psi']=False; self.assertFalse(recommend(h)['host_auto_eligible'])
    def test_invalid(self):
        with self.assertRaises(ValueError): recommend(self.hw(),0)
    def test_handlers(self): self.assertIn('setup/recommend',handlers())
    def test_live_read(self): self.assertGreater(inventory()['effective_bytes'],0)
