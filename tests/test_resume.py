import unittest
from unittest.mock import patch
from fixswap.continuous import campaign

class ResumeTest(unittest.TestCase):
    @patch('fixswap.continuous.verify')
    @patch('fixswap.continuous.time.sleep')
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    @patch('fixswap.continuous.pressures',side_effect=[(0,5,0),(0,0,0),(0,0,0),(0,0,0),(0,0,0)])
    def test_resume(self,p,m,s,v):
        r=campaign(lambda *a:dict(vm_swap_before_kib=4096,vm_swap_after_kib=2048,observed_present_bytes=2097152,stop='scan complete'),pid=123,expected_identity={'pid':123},apply=True,total_mib=2,adaptive_rate=True,auto_resume=True)
        self.assertEqual(r['rounds'],1); self.assertEqual(r['pauses'],1); self.assertEqual(r['waited_seconds'],4)
    @patch('fixswap.continuous.verify')
    @patch('fixswap.continuous.time.sleep')
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    @patch('fixswap.continuous.pressures',return_value=(0,5,0))
    def test_timeout(self,p,m,s,v):
        r=campaign(lambda *a:self.fail('unexpected call'),pid=123,expected_identity={'pid':123},apply=True,adaptive_rate=True,auto_resume=True,max_wait_seconds=3)
        self.assertEqual(r['rounds'],0); self.assertEqual(r['waited_seconds'],3)
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    @patch('fixswap.continuous.pressures',return_value=(float('nan'),0,0))
    def test_invalid(self,p,m):
        r=campaign(lambda *a:self.fail('unexpected call'),pid=123,expected_identity={'pid':123},apply=True,adaptive_rate=True,auto_resume=True)
        self.assertEqual(r['pauses'],0)
