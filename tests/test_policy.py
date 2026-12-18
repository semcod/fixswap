import unittest
from fixswap import policy
class PolicyTest(unittest.TestCase):
    def test_thresholds(self):
        for available,current,expected in [(19,1,60),(20,1,1),(24,60,60),(25,60,1),(80,60,1)]:
            self.assertEqual(policy({'total_kib':100,'available_kib':available},20,current),expected)
