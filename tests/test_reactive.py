import unittest
from fixswap.reactive import plan
class ReactiveTests(unittest.TestCase):
    def test_allowed(self):
        self.assertEqual(plan({'ram':40},{'mode':'NORMAL','anomalies':['MEM-001']},[123])['args']['limit'],4)
    def test_protect(self):
        self.assertIsNone(plan({'ram':40},{'mode':'PROTECT','anomalies':['MEM-001']},[123])['action'])
    def test_no_allowlist(self):
        self.assertIsNone(plan({'ram':40},{'mode':'NORMAL','anomalies':['MEM-001']},[])['action'])
    def test_reserve(self):
        self.assertIsNone(plan({'ram':24},{'mode':'NORMAL','anomalies':['MEM-001']},[123])['action'])
    def test_adaptive(self):
        s=dict(ram=70,mempsi=0,iopsi=0,cpupsi=0)
        d=dict(mode='NORMAL',anomalies=['MEM-001'])
        self.assertEqual(plan(s,d,[123])['args']['batch'],64)
        self.assertEqual(plan(s,d,[123],batch_max_mib=12)['args']['batch'],12)
        self.assertEqual(plan(dict(s,ram=35),d,[123])['args']['batch'],16)
        self.assertIsNone(plan(dict(s,mempsi=5),d,[123])['action'])
    def test_custom_psi(self):
        self.assertIsNone(plan(dict(ram=70,mempsi=2,iopsi=0,cpupsi=0),dict(mode='NORMAL',anomalies=['MEM-001']),[123],psi_max=1)['action'])
