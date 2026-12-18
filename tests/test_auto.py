import unittest
from fixswap.auto import decide
from fixswap.interface import translate,parse_dsl
class AutoTests(unittest.TestCase):
    def setUp(self): self.s=dict(t=10,ram=40,swap=75,swap_total=100,pin=0,pout=0,oom=0,mempsi=0,iopsi=0,cpupsi=0,current=60)
    def test_ram_first(self): self.assertEqual(decide(self.s)['target'],1)
    def test_pressure(self): self.assertEqual(decide(dict(self.s,ram=15,current=1))['target'],60)
    def test_hysteresis(self): self.assertEqual(decide(dict(self.s,ram=22,current=10))['target'],10)
    def test_psi(self): self.assertEqual(decide(dict(self.s,mempsi=10))['mode'],'PROTECT')
    def test_oom(self): self.assertEqual(decide(dict(self.s,oom=1),self.s)['mode'],'EMERGENCY')
    def test_no_swap(self): self.assertEqual(decide(dict(self.s,swap_total=0))['target'],60)
    def test_io(self): self.assertEqual(decide(dict(self.s,iopsi=9))['target'],60)
    def test_nl(self): self.assertEqual(parse_dsl(translate('Automatycznie optymalizuj pamięć'))[0],'swap.auto')
    def test_no_reclaim(self): self.assertFalse(decide(self.s)['reclaim_allowed'])
    def test_drop(self): self.assertIn('MEM-004',decide(dict(self.s,t=11,ram=30),self.s)['anomalies'])
