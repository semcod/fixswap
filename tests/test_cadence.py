import unittest
from fixswap.cadence import Cadence

class TestCadence(unittest.TestCase):
    def setUp(self):
        self.s=dict(ram=70,mempsi=0,iopsi=0,cpupsi=0,current=1)
        self.d=dict(mode='NORMAL',target=1)
    def test_stable(self):
        c=Cadence(); self.assertEqual([c.next(self.s,self.d,20) for _ in range(5)],[5,10,20,20,20])
    def test_pressure_resets(self):
        c=Cadence(); c.next(self.s,self.d,20); c.next(self.s,self.d,20)
        self.assertEqual(c.next(dict(self.s,ram=19),self.d,20),2)
        self.assertEqual(c.next(self.s,self.d,20),5)
    def test_pending(self):
        self.assertEqual(Cadence().next(self.s,self.d,20,True),2)
    def test_cap(self):
        self.assertEqual(Cadence(3600).next(self.s,self.d,20),30)
