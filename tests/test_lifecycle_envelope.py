import unittest
from fixswap.autonomous import control
from fixswap.bus_result import unwrap

class LifecycleTests(unittest.TestCase):
    def test_envelope_and_missing(self):
        rows=[]
        def identify(pid,item):
            if pid==42: raise FileNotFoundError()
        ids=[dict(pid=p,start_ticks=1,boot_id='x') for p in (42,43)]
        def call(*args): return dict(schema='uritime.uribus/v1',ok=True,status='succeeded',result=dict(mode='recover',rate_mib=1,batch_mib=4))
        control(call,ids,cycles=2,identify=identify,sleep=lambda _:None,emit=rows.append,events=lambda:{s:{'oom':0,'oom_kill':0} for s in ('user.slice','system.slice')})
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['active_identities'],1)
        self.assertEqual(rows[0]['skipped_identities'][0]['pid'],42)
    def test_all_missing(self):
        rows=[]
        def identify(*args): raise FileNotFoundError()
        control(lambda *a:dict(mode='recover'),[dict(pid=42,start_ticks=1,boot_id='x')],cycles=2,identify=identify,sleep=lambda _:None,emit=rows.append,events=lambda:{s:{'oom':0,'oom_kill':0} for s in ('user.slice','system.slice')})
        self.assertEqual([r['mode'] for r in rows],['observe','observe'])
    def test_failed_envelope(self):
        with self.assertRaises(RuntimeError): unwrap(dict(ok=False,status='failed',result={'mode':'recover'}))
