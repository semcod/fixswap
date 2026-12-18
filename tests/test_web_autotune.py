import unittest, threading, urllib.request, urllib.error, json
from fixswap.serve import create_server
from fixswap.bus import handlers
from unittest.mock import patch
class WebAutotune(unittest.TestCase):
 def test_route(self):
  calls=[]
  class Fake:
   def __init__(self,state): pass
   def __enter__(self): return self
   def __exit__(self,*args): pass
   def call(self,name,args):
    calls.append(name)
    results={'benchmark/rank':{'ranking':[]},'policy/autotune':{'policy':dict(low=1,high=60,hysteresis=5,psi_full_max=5,batch_max_mib=64)},'memory/observe':{'ram':70},'policy/decide':{'mode':'NORMAL'},'policy/react':{'action':None}}
    return {'result':results[name]}
  server,url=create_server(session_factory=Fake); t=threading.Thread(target=server.serve_forever);t.start()
  try:
   result=json.load(urllib.request.urlopen(url+'api/autotune?profile=ai&reserve=20&pid=123'))
   self.assertFalse(result['apply']);self.assertEqual(calls,['benchmark/rank','policy/autotune','memory/observe','policy/decide','policy/react'])
   for q in ['profile=ai&reserve=99','profile=ai&reserve=20&pid=1','profile=ai&reserve=20&apply=true']:
    with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(url+'api/autotune?'+q)
    self.assertEqual(e.exception.code,400)
  finally: server.shutdown();t.join();server.server_close()
