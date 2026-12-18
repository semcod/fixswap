import unittest
from unittest.mock import patch
from fixswap.multi_recovery import multi

class ResumeTests(unittest.TestCase):
    def exercise(self, values, resume=True):
        identity=dict(pid=2,start_ticks=1,boot_id='b'); calls=[]
        def run(call, **kw):
            calls.append(kw['rate_mib'])
            return dict(attempted_mib=1,observed_bytes=1048576,stop='pressure or reserve' if len(calls)==1 else 'budget reached')
        with patch('fixswap.multi_recovery.pressures',return_value=values), patch('fixswap.multi_recovery.time.sleep'):
            r=multi(lambda *a:[dict(pid=2,identity=identity,swap_kib=8192)],[identity],total_mib=2,batch_mib=1,apply=True,until_reserve=True,auto_resume=resume,max_wait_seconds=6,identify=lambda *a:None,run=run,observe=lambda:dict(total_kib=102400,available_kib=51200))
        return r,calls
    def test_resume(self):
        r,calls=self.exercise((0,0,35)); self.assertEqual(calls,[4,1]); self.assertEqual(r['pauses'],1)
    def test_timeout(self):
        r,calls=self.exercise((0,0,51)); self.assertEqual(calls,[4]); self.assertGreaterEqual(r['waited_seconds'],6)
    def test_default(self):
        r,calls=self.exercise((0,0,35),False); self.assertEqual(calls,[4]); self.assertEqual(r['stop'],'pressure or reserve')
