import unittest
from fixswap import policy
class LabTest(unittest.TestCase):
    def test_reserves(self):
        for r in (10,20,30):
            for current in (1,60):
                self.assertEqual(policy(dict(total_kib=100,available_kib=r-1),r,current),60)
                self.assertEqual(policy(dict(total_kib=100,available_kib=r+5),r,current),1)
                self.assertEqual(policy(dict(total_kib=100,available_kib=r+2),r,current),current)
