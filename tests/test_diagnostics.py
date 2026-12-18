import unittest, threading, urllib.request, json
from fixswap.diagnostics import summarize, explain
from fixswap.serve import create_server
class DiagnosticsTest(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(summarize([])['latest'])
    def test_counts(self):
        d={'anomalies':['MEM-001','MEM-001','NEW'],'mode':'NORMAL'}
        r=summarize([{'type':'auto.decision','data':d}]*2)
        self.assertEqual(r['counts'],{'MEM-001':2,'NEW':2})
        self.assertEqual(len(r['active']),2)
        self.assertFalse(r['apply'])
    def test_http(self):
        s,u=create_server(); t=threading.Thread(target=s.serve_forever);t.start()
        try:
            self.assertEqual(json.load(urllib.request.urlopen(u+'api/diagnostics'))['samples'],0)
            self.assertIn(b'Anomalie i diagnostyka',urllib.request.urlopen(u).read())
        finally:s.shutdown();t.join();s.server_close()
