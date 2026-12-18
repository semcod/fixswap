import unittest
from fixswap.tui import spark,pct,unwrap
class TuiTests(unittest.TestCase):
    def test_spark(self): self.assertEqual(spark([-1,0,50,100,200]),'▁▁▅██')
    def test_pct(self): self.assertEqual(pct(0,0),0)
    def test_unwrap(self): self.assertEqual(unwrap({'result':[1]}),[1])
