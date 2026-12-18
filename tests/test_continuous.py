import unittest
from unittest.mock import patch
from fixswap.continuous import campaign

class CampaignTest(unittest.TestCase):
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    def test_batches(self,m):
        calls=[]
        def call(n,a):
            calls.append(a['limit_mib']); return {'result':dict(vm_swap_before_kib=4096,vm_swap_after_kib=2048,observed_present_bytes=2097152,stop='scan complete')}
        r=campaign(call,pid=123,expected_identity={'pid':123},apply=True,total_mib=5,batch_mib=2)
        self.assertEqual(calls,[2,2,1]); self.assertEqual(r['rounds'],3)
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    def test_no_progress(self,m):
        r=campaign(lambda *a:dict(vm_swap_before_kib=1,vm_swap_after_kib=1,observed_present_bytes=0,stop='scan complete'),pid=123,expected_identity={'pid':123},apply=True)
        self.assertEqual(r['rounds'],1); self.assertEqual(r['stop'],'no confirmed progress')
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=200000))
    def test_reserve(self,m):
        r=campaign(lambda *a:self.fail('unexpected call'),pid=123,expected_identity=None)
        self.assertEqual(r['rounds'],0)
