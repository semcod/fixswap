import unittest
from fixswap.recovery_rate import next_rate
class Differential(unittest.TestCase):
    def test_stable(self):
        self.assertEqual(next_rate(2,16,48,20,(.02,.01,67),'differential',66),3)
        self.assertEqual(next_rate(4,16,48,20,(.02,.01,67),'differential',66),4)
    def test_rise(self):
        self.assertEqual(next_rate(4,16,48,20,(0,0,73),'differential',66),2)
    def test_stop(self):
        for p in [(5,0,67),(0,5,67),(0,0,80)]:
            self.assertEqual(next_rate(4,16,48,20,p,'differential',66),0)
        self.assertEqual(next_rate(4,16,48,20,(0,0,67),'differential'),0)
