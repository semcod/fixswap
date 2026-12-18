import unittest
from fixswap.recovery_rate import next_rate
class WorkstationPolicy(unittest.TestCase):
    def test_cpu_only(self):
        self.assertEqual(next_rate(4,16,51,20,(.02,.01,67.28),'workstation'),1)
        self.assertEqual(next_rate(4,16,51,20,(.02,.01,67.28)),0)
    def test_hard_stops(self):
        for available, values in [(25,(0,0,60)),(51,(5,0,60)),(51,(0,5,60)),(51,(0,0,80))]:
            self.assertEqual(next_rate(4,16,available,20,values,'workstation'),0)
