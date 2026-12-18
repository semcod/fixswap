import unittest
from fixswap.storage import capacity, delta
from fixswap.bus import handlers

class StorageTest(unittest.TestCase):
    def test_capacity(self):
        self.assertGreater(capacity()['total_bytes'],0)
    def test_delta(self):
        a=(1,{'nvme0n1':(0,0,0,0,0,0,0,0,5,0,0)})
        b=(3,{'nvme0n1':(4,0,4096,8,2,0,2048,100,0,1000,4000)})
        r=delta(a,b,['nvme0n1','nvme0n1'])['nvme0n1']
        self.assertEqual(r['write_await_ms'],50)
        self.assertEqual(r['read_mib_s'],1)
        self.assertEqual(r['queue'],2)
        with self.assertRaises(ValueError): delta(b,(4,a[1]),['nvme0n1'])
    def test_uri(self):
        self.assertEqual(handlers()['storage/assess'][1],'reader')
