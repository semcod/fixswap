import unittest
from fixswap.benchmark import rank
class BenchmarkTest(unittest.TestCase):
    def test_empty(self): self.assertEqual(rank([])['ranking'],[])
    def test_windows(self):
        a=dict(t=1,current=1,ram=30,mempsi=0,iopsi=0,pin=0,pout=0,oom=0)
        b=dict(a,t=6); c=dict(b,t=11,current=60); d=dict(c,t=16,oom=1)
        r=rank([a,b,c,d]); self.assertEqual(r['rejected'],1); self.assertEqual(r['ranking'][0]['swappiness'],1); self.assertIsNone(r['recommendation'])
    def test_reserve(self):
        with self.assertRaises(ValueError): rank([],0)
