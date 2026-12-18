import unittest
from unittest.mock import patch
from fixswap.recovery_rate import next_rate
from fixswap.continuous import campaign

class RateTest(unittest.TestCase):
    def test_increase_and_cap(self):
        self.assertEqual(next_rate(4,8,60,20,(0,0,0)),5)
        self.assertEqual(next_rate(8,8,60,20,(0,0,0)),8)
    def test_reduce(self):
        self.assertEqual(next_rate(8,16,60,20,(0,2,0)),4)
        self.assertEqual(next_rate(8,16,29,20,(0,0,0)),4)
    def test_stop(self):
        for p in [(float('nan'),0,0),(0,5,0),(0,0,50)]:
            self.assertEqual(next_rate(4,16,60,20,p),0)
        self.assertEqual(next_rate(4,16,25,20,(0,0,0)),0)
    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    @patch('fixswap.continuous.pressures',side_effect=[(0,0,0),(0,0,0),(0,2,0),(0,5,0)])
    def test_campaign(self,p,m):
        rates=[]
        def call(n,a):
            rates.append(a['rate_mib']); return dict(vm_swap_before_kib=4096,vm_swap_after_kib=2048,observed_present_bytes=2097152,stop='scan complete')
        r=campaign(call,pid=123,expected_identity={'pid':123},apply=True,total_mib=8,batch_mib=2,adaptive_rate=True)
        self.assertEqual(rates,[4,5,2]); self.assertEqual(r['rounds'],3)

    @patch('fixswap.continuous.memory',return_value=dict(total_kib=1000000,available_kib=800000))
    @patch('fixswap.continuous.pressures',return_value=(0,0,0))
    def test_carried_rate_can_increase(self,p,m):
        rates=[]
        def call(n,a):
            rates.append(a['rate_mib']); return dict(vm_swap_before_kib=4096,vm_swap_after_kib=2048,observed_present_bytes=2097152,stop='scan complete')
        for carry in (False,True):
            campaign(call,pid=123,expected_identity={'pid':123},apply=True,total_mib=2,batch_mib=2,adaptive_rate=True,carry_rate=carry)
        self.assertEqual(rates,[4,5])
