import unittest, threading, urllib.request, urllib.error, json
from fixswap.console import execute
from fixswap.serve import create_server
class Fake:
    def __init__(self,*a): pass
    def __enter__(self): return self
    def __exit__(self,*a): pass
    def call(self,name,args): return {'result':{'name':name,'args':args}}
class ConsoleTest(unittest.TestCase):
    def test_query(self):
        self.assertEqual(execute({'mode':'nl','text':'Pokaż stan pamięci'},Fake())['result']['name'],'memory/status')
    def test_plan(self):
        self.assertFalse(execute({'mode':'dsl','text':'swap.optimize reserve=20'},None)['apply'])
    def test_reject(self):
        with self.assertRaises(ValueError): execute({'mode':'uri','text':'proc://fixswap/swap/configure'},None)
    def test_http(self):
        server,url=create_server(session_factory=Fake); t=threading.Thread(target=server.serve_forever);t.start()
        try:
            def post(origin):
                return urllib.request.urlopen(urllib.request.Request(url+'api/console',data=json.dumps({'mode':'dsl','text':'swap.top'}).encode(),headers={'Origin':origin,'Content-Type':'application/json'}))
            with post(f'http://127.0.0.1:{server.server_port}') as r: self.assertEqual(json.load(r)['mode'],'query')
            with self.assertRaises(urllib.error.HTTPError) as e: post('http://evil.example')
            self.assertEqual(e.exception.code,403)
        finally: server.shutdown();t.join();server.server_close()
