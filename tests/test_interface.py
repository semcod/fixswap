import unittest
from fixswap.interface import parse_dsl, translate, schema
class InterfaceTest(unittest.TestCase):
    def test_nl(self):
        self.assertEqual(parse_dsl(translate('Zostaw 30% wolnego RAM')),('swap.optimize',{'reserve':30}))
        self.assertEqual(translate('Co zajmuje swap?'),'swap.top')
    def test_invalid(self):
        for s in ['swap.optimize reserve=99','swap.optimize reserve=20;','swap.top apply=true','swap.optimize reserve=20 reserve=30']:
            with self.assertRaises(ValueError): parse_dsl(s)
    def test_schema(self):
        self.assertEqual(len(schema()['paths']),8)
