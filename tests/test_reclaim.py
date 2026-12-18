import unittest
from fixswap.reclaim import budget
from fixswap.interface import parse_dsl,translate
class ReclaimTests(unittest.TestCase):
    def test_budget(self):
        m=dict(total_kib=1000000,available_kib=210000,swap_used_kib=500000)
        self.assertEqual(budget(m,20,16,0),10000*1024)
        self.assertEqual(budget(m,20,16,5),0)
        m['available_kib']=190000
        self.assertEqual(budget(m,20,16,0),0)
    def test_pid_required(self):
        with self.assertRaises(ValueError): parse_dsl('swap.reclaim')
    def test_nl(self):
        self.assertEqual(parse_dsl(translate('Odzyskaj RAM procesu 123'))[1]['pid'],123)
    def test_limit(self):
        with self.assertRaises(ValueError): parse_dsl('swap.reclaim pid=123 batch=65')
