import unittest
from fixswap.page_recovery import pacing_delay

class PacingTests(unittest.TestCase):
    def test_fast_batch(self):
        self.assertAlmostEqual(pacing_delay(1048576, 4, .1), .15)
    def test_slow_batch(self):
        self.assertEqual(pacing_delay(1048576, 4, .3), 0)
    def test_exact(self):
        self.assertEqual(pacing_delay(1048576, 4, .25), 0)
