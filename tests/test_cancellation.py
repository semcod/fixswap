import unittest
from unittest.mock import patch
from threading import Event
from fixswap.continuous import campaign
from fixswap.multi_recovery import multi

MEM={'available_kib':90000,'total_kib':100000}
IDENT={'pid':42,'start_ticks':1,'boot_id':'test'}
class CancellationTests(unittest.TestCase):
    @patch('fixswap.continuous.memory',return_value=MEM)
    def test_before_read(self, mem):
        def call(*args): self.fail('unexpected read')
        r=campaign(call,pid=42,expected_identity=IDENT,apply=True,cancelled=lambda:True)
        self.assertEqual((r['stop'],r['rounds']),('cancelled',0))
    @patch('fixswap.continuous.memory',return_value=MEM)
    def test_after_read(self, mem):
        event=Event()
        def call(*args):
            event.set()
            return dict(vm_swap_before_kib=4096,vm_swap_after_kib=3072,observed_present_bytes=1048576,stop='scan complete')
        r=campaign(call,pid=42,expected_identity=IDENT,apply=True,cancelled=event.is_set)
        self.assertEqual((r['stop'],r['rounds'],r['observed_bytes']),('cancelled',1,1048576))
    def test_dynamic_before_rank(self):
        def call(*args): self.fail('unexpected ranking')
        r=multi(call,[IDENT],apply=True,until_reserve=True,identify=lambda *a:None,cancelled=lambda:True)
        self.assertEqual((r['stop'],r['attempted_mib']),('cancelled',0))
