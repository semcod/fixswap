import tempfile
import unittest
from pathlib import Path
from fixswap.budget import Budget

class BudgetTests(unittest.TestCase):
    def test_restart_and_exhaustion(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'budget.db'
            b=Budget(p,8,'a'); self.assertEqual(b.reserve(5),5); b.close()
            b=Budget(p,8,'a'); self.assertEqual(b.reserve(5),3); self.assertEqual(b.reserve(1),0); b.close()
    def test_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'budget.db'; b=Budget(p,8,'a'); b.close()
            with self.assertRaises(ValueError): Budget(p,9,'a')
    def test_two_connections(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'budget.db'; a=Budget(p,8,'a'); b=Budget(p,8,'a')
            self.assertEqual(a.reserve(6),6); self.assertEqual(b.reserve(6),2); a.close(); b.close()
