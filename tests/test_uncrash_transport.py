import os, socket, struct, time, unittest, uuid
from fixswap.uncrash_transport import ReplayGuard, peer, send, receive, receive_advisory

class TransportTests(unittest.TestCase):
    def request(self):
        return dict(schema='fixswap.uncrash.snapshot-request.v1', request_id=str(uuid.uuid4()), created_at=time.time(), expires_in_seconds=30, state='requested', mode='lightweight', reason='memory-pressure', apply=False, snapshot_verified=False)
    def test_roundtrip(self):
        a,b=socket.socketpair()
        with a,b:
            r=self.request(); send(a,r)
            self.assertEqual(receive_advisory(b,os.getuid(),ReplayGuard()),r)
    def test_wrong_uid(self):
        a,b=socket.socketpair()
        with a,b,self.assertRaises(PermissionError): peer(a,os.getuid()+1)
    def test_replay(self):
        g=ReplayGuard(); r=self.request(); g.accept(r)
        with self.assertRaises(ValueError): g.accept(r)
    def test_oversize(self):
        a,b=socket.socketpair()
        with a,b:
            a.sendall(struct.pack('!I',8193))
            with self.assertRaises(ValueError): receive(b,time.monotonic()+1)
    def test_expired(self):
        r=self.request(); r['created_at']-=31
        with self.assertRaises(ValueError): ReplayGuard().accept(r)
