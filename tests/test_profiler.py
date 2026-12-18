import unittest
from fixswap.profiler import Profile, detail

class TestProfile(unittest.TestCase):
    def test_aggregate(self):
        p=Profile(); r=dict(timing_seconds=dict(safety=1,recheck=1,read=4,verify=1,throttle=2),elapsed_seconds=10)
        p.add(r); p.add(r)
        self.assertEqual(p.report()['seconds']['other'],2)
        self.assertEqual(p.report()['samples'],2)
        self.assertEqual(detail(p.report()),'Profile: read 40%')
    def test_invalid(self):
        p=Profile()
        for v in [float('nan'),-1,True,100]:
            p.add(dict(timing_seconds=dict(safety=v,recheck=0,read=0,verify=0,throttle=0),elapsed_seconds=1))
        self.assertEqual(p.report()['samples'],0)
    def test_missing(self):
        p=Profile(); p.add({}); self.assertEqual(detail(p.report()),'Profile unavailable')
