import tempfile
import threading
import unittest
from pathlib import Path
from fixswap.telemetry_service import Server, query

class ServiceTests(unittest.TestCase):
    def test_shared_cache_and_cleanup(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'sock'; calls=[]
            def call(name,args):
                calls.append(name); return {'ok':True,'result':{'value':1}}
            with Server(path,call) as server:
                t=threading.Thread(target=server.serve_forever); t.start()
                try:
                    self.assertEqual(query('slab',path),{'value':1})
                    self.assertEqual(query('slab',path),{'value':1})
                    self.assertEqual(len(calls),1)
                    self.assertEqual(query('stats',path)['cache']['hits'],1)
                    with self.assertRaises(RuntimeError): query('cgroup',path)
                finally: server.shutdown(); t.join()
            self.assertFalse(path.exists())
    def test_public_directory_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'public'; p.mkdir(mode=0o755)
            with self.assertRaises(PermissionError): Server(p/'sock',None)
