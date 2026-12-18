import unittest
from fixswap.telemetry import TelemetryCache
from fixswap.dashboard import read
from fixswap.workload_classifier import classify

class TelemetryTest(unittest.TestCase):
    def test_expiry_and_copy(self):
        now=[0]; c=TelemetryCache(clock=lambda:now[0]); calls=[]
        def load(): calls.append(1); return {'x':[]}
        c.read('a',2,load)['x'].append(1)
        self.assertEqual(c.read('a',2,load),{'x':[]})
        now[0]=2; c.read('a',2,load)
        self.assertEqual(len(calls),2)
    def test_bound_and_failure(self):
        c=TelemetryCache(capacity=1)
        c.read('a',10,lambda:1); c.read('b',10,lambda:2)
        self.assertEqual(c.stats()['entries'],1)
        with self.assertRaises(ValueError): c.read('a',10,lambda: int('bad'))
        self.assertEqual(c.read('a',10,lambda:3),3)
    def test_dashboard_safety_uncached(self):
        c=TelemetryCache(); calls=[]
        def call(n,a): calls.append(n); return {'result':len(calls)}
        self.assertEqual(read(call,'slab',cache=c),read(call,'slab',cache=c))
        self.assertNotEqual(read(call,'cgroup',1,c),read(call,'cgroup',1,c))
        self.assertNotEqual(read(call,'sessions',cache=c),read(call,'sessions',cache=c))
    def test_classifier(self):
        self.assertEqual(classify('koru')['suggested_priority'],'high')
        self.assertEqual(classify('xdg-desktop-por')['suggested_priority'],'exclude')
        self.assertEqual(classify('ibus-portal')['suggested_priority'],'exclude')
