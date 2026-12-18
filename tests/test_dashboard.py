import unittest
from fixswap.dashboard import read

class DashboardTest(unittest.TestCase):
    def test_routes(self):
        def call(name,args): return {'result':(name,args)}
        self.assertEqual(read(call,'kernel'),('kernel/assess',{'seconds':1}))
        self.assertEqual(read(call,'cgroup',42),('cgroup/assess',{'required_bytes':0,'pid':42}))
    def test_reject(self):
        for view,pid in [('pages/recover',1),('cgroup',None),('cgroup',True),('slab',1)]:
            with self.assertRaises(ValueError): read(lambda *a: self.fail('unexpected call'),view,pid)
