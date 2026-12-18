import unittest
from fixswap.snapshot_request import request
from fixswap.bus import handlers

class SnapshotRequestTests(unittest.TestCase):
    def test_warning(self):
        sample=dict(ram=15,mempsi=0,iopsi=0,cpupsi=0)
        a,b=request(sample),request(sample)
        self.assertEqual(a['state'],'requested')
        self.assertNotEqual(a['request_id'],b['request_id'])
        self.assertFalse(a['snapshot_verified'])
        self.assertFalse(a['apply'])
    def test_defer(self):
        for sample in ({},dict(ram=5,mempsi=0,iopsi=0,cpupsi=0),dict(ram=15,mempsi=0,iopsi=6,cpupsi=0)):
            self.assertEqual(request(sample)['state'],'deferred')
    def test_bus_handler(self):
        self.assertIn('protection/request', handlers())
