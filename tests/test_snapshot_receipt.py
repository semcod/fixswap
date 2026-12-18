import unittest
from fixswap.snapshot_request import request
from fixswap.snapshot_receipt import validate

class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.req = request(dict(ram=15,mempsi=0,iopsi=0,cpupsi=0))
        self.now = self.req['created_at'] + 2
        self.rec = dict(schema='fixswap.uncrash.snapshot-receipt.v1', request_id=self.req['request_id'], completed_at=self.now, state='completed', manifest_sha256='a'*64)
    def test_valid_is_not_verified(self):
        result = validate(self.req,self.rec,now=self.now)
        self.assertEqual(result['state'],'receipt-valid')
        self.assertFalse(result['snapshot_verified'])
    def test_expired(self):
        self.assertEqual(validate(self.req,self.rec,now=self.now+30)['state'],'rejected')
    def test_invalid_fields(self):
        for k,v in [('request_id','wrong'),('completed_at',float('nan')),('manifest_sha256','bad'),('state','failed'),('schema','wrong')]:
            with self.subTest(k=k):
                self.assertEqual(validate(self.req,dict(self.rec,**{k:v}),now=self.now)['state'],'rejected')
    def test_future(self):
        self.assertEqual(validate(self.req,self.rec,now=self.now-1)['state'],'rejected')
