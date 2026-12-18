import unittest
from fixswap.autonomous import control

class AutonomousTests(unittest.TestCase):
    def execute(self,modes,apply=True,total=8):
        plans=iter(modes); calls=[]; events=[]
        def call(uri,args): return dict(mode=next(plans),rate_mib=1,batch_mib=4)
        def run(call,ids,**kw):
            calls.append(kw); return dict(attempted_mib=kw['total_mib'],observed_bytes=1024,stop='budget reached')
        result=control(call,[dict(pid=42,start_ticks=1,boot_id='x')],cycles=len(modes),total_mib=total,apply=apply,run=run,identify=lambda *a:None,sleep=lambda _:None,emit=events.append,events=lambda: {s:{'oom':0,'oom_kill':0} for s in ('user.slice','system.slice')})
        return result,calls,events
    def test_budget(self):
        r,c,e=self.execute(['recover']*4,total=5)
        self.assertEqual([x['total_mib'] for x in c],[4,1]); self.assertEqual(r['stop'],'budget reached')
    def test_dry(self):
        r,c,e=self.execute(['recover']*3,False); self.assertFalse(c)
    def test_protect(self):
        r,c,e=self.execute(['recover','protect','recover']); self.assertFalse(c); self.assertEqual(r['stop'],'protect')
    def test_hysteresis(self):
        r,c,e=self.execute(['recover','defer','recover','recover']); self.assertEqual(len(c),1)
