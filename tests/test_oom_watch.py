import unittest
from fixswap.oom_watch import OOMWatch
from fixswap.autonomous import control

def counts(n):
    return {s:dict(oom=n,oom_kill=0) for s in ('user.slice','system.slice')}

class OOMTests(unittest.TestCase):
    def test_history(self):
        w=OOMWatch()
        self.assertEqual(w.update(counts(21))['state'],'baseline')
        self.assertEqual(w.update(counts(21))['state'],'stable')
        self.assertEqual(w.update(counts(22))['state'],'increased')
        self.assertEqual(w.update(counts(0))['state'],'reset')
    def test_missing(self):
        w=OOMWatch(); w.update(counts(0))
        self.assertEqual(w.update({})['state'],'unknown')
        self.assertEqual(w.update(counts(1))['state'],'baseline')
    def test_controller_stops(self):
        samples=iter([counts(0),counts(0),counts(1)])
        r=control(lambda *a:dict(mode='recover'),[dict(pid=42,start_ticks=1,boot_id='x')],apply=True,identify=lambda *a:None,sleep=lambda _:None,events=lambda:next(samples),run=lambda *a,**k:self.fail('unexpected recovery'))
        self.assertEqual(r['stop'],'protect')
    def test_unknown_stops(self):
        r=control(lambda *a:dict(mode='recover'),[dict(pid=42,start_ticks=1,boot_id='x')],apply=True,identify=lambda *a:None,events=lambda:{},run=lambda *a,**k:self.fail('unexpected recovery'))
        self.assertEqual(r['stop'],'protect')
