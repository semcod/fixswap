import unittest, threading, urllib.request, urllib.error, json
from fixswap.serve import create_server
class Fake:
    def __init__(self,state): pass
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def call(self,name,args): return {'result':args}
class ServeTest(unittest.TestCase):
    def test_http(self):
        server,url=create_server(session_factory=Fake)
        t=threading.Thread(target=server.serve_forever); t.start()
        try:
            self.assertIn(b'Fixswap',urllib.request.urlopen(url).read())
            self.assertEqual(json.load(urllib.request.urlopen(url+'api/recommend?profile=ai&reserve=20')),{'profile':'ai','reserve':20})
            for path,code in [('api/recommend?profile=ai&reserve=99',400),('../bad',404)]:
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(url+path)
                self.assertEqual(e.exception.code,code)
            other,_=create_server(session_factory=Fake)
            with other: self.assertNotEqual(server.server_port,other.server_port)
        finally: server.shutdown();t.join();server.server_close()
    def test_monitoring_routes(self):
        calls=[]
        class Recording(Fake):
            def call(self,name,args):
                calls.append(name); return {'result':[] if name=='swap/top' else {'ram':42}}
        server,url=create_server(session_factory=Recording)
        t=threading.Thread(target=server.serve_forever);t.start()
        try:
            self.assertEqual(json.load(urllib.request.urlopen(url+'api/observe')),{'ram':42})
            self.assertEqual(json.load(urllib.request.urlopen(url+'api/top')),[])
            self.assertEqual(calls,['memory/observe','swap/top'])
            for path in ['api/recommend?profile=ai','api/top?x=1']:
                with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(url+path)
                self.assertEqual(e.exception.code,400)
        finally: server.shutdown();t.join();server.server_close()
