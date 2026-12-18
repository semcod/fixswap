import unittest
from fixswap.page_recovery import next_batch_size

class AdaptiveBatchTests(unittest.TestCase):
    def test_growth(self):
        self.assertEqual(next_batch_size(32,.005,(0,0,0)),64)
        self.assertEqual(next_batch_size(128,.005,(0,0,0)),128)
    def test_pressure(self):
        self.assertEqual(next_batch_size(64,.005,(0,2,0)),32)
        self.assertEqual(next_batch_size(8,.1,(0,0,0)),8)
    def test_latency(self):
        self.assertEqual(next_batch_size(64,.06,(0,0,0)),32)
        self.assertEqual(next_batch_size(64,.02,(0,0,0)),64)
    def test_invalid(self):
        self.assertEqual(next_batch_size(64,.005,(float('nan'),0,0)),8)
