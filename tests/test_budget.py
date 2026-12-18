import unittest
from fixswap.budget import Budget
class BudgetTests(unittest.TestCase):
    def test_cpu(self):
        t=[0]; c=[0]; b=Budget(clock=lambda:t[0],cpu_clock=lambda:c[0],rss=lambda:20)
        t[0]=10;c[0]=1
        self.assertTrue(b.sample()['blocked'])
        t[0]=20;c[0]=1.1
        self.assertFalse(b.sample()['blocked'])
    def test_rss(self):
        self.assertTrue(Budget(rss=lambda:100).sample()['blocked'])
    def test_missing(self):
        def missing(): raise OSError()
        self.assertTrue(Budget(rss=missing).sample()['blocked'])
    def test_invalid(self):
        with self.assertRaises(ValueError): Budget(cpu=0)
