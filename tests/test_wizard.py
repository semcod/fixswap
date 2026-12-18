import unittest
from fixswap.wizard import select

class WizardTests(unittest.TestCase):
    def test_selection(self):
        rows=[{'identity':{'pid':2}},{'identity':{'pid':3}}]
        self.assertEqual(select(rows,'2 1'),[{'pid':3},{'pid':2}])
        self.assertEqual(select(rows,''),[])
        for value in ('0','3','1 1','abc'):
            with self.assertRaises(ValueError): select(rows,value)
