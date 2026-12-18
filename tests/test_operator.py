import unittest,time
from fixswap.operator import Operator
class Fake:
    def __init__(self,state): pass
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def call(self,name,args):
        return {'result':{'policy':dict(low=1,high=60,hysteresis=5,psi_full_max=5)} if name=='setup/recommend' else {'ram':40} if name=='memory/observe' else {'target':1,'anomalies':[]}}
class TestOperator(unittest.TestCase):
    def test_cycle(self):
        o=Operator(Fake,'unused'); o.start(20,'ai')
        try:
            for _ in range(100):
                if o.status()['events']: break
                time.sleep(.01)
            self.assertEqual(o.status()['events'][0]['data']['apply'],False)
            with self.assertRaises(ValueError): o.start(20,'ai')
        finally: o.stop(); o.thread.join(2)
        self.assertFalse(o.status()['running'])
    def test_validation(self):
        with self.assertRaises(ValueError): Operator(Fake,'unused').start(99,'ai')
