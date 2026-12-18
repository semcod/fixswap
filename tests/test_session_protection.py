import tempfile
import unittest
from pathlib import Path
from fixswap.session_protection import report, oom_events
from fixswap.bus import handlers
from unittest.mock import patch

class SessionProtectionTests(unittest.TestCase):
    def test_unverified(self):
        row=dict(pid=42,identity={'pid':42},category='coding-agent',swap_kib=100)
        r=report(discover=lambda **kw:{'rows':[row]},guard=lambda *a:{'allowed':True},events=lambda:{})
        self.assertEqual(r['rows'][0]['state'],'unverified')
        self.assertFalse(r['rows'][0]['snapshot_verified'])
        self.assertFalse(r['rows'][0]['authorized'])
    def test_excluded(self):
        row=dict(pid=42,identity={'pid':42},category='runtime',swap_kib=100)
        r=report(discover=lambda **kw:{'rows':[row]},guard=lambda *a:{'allowed':False},events=lambda:{})
        self.assertEqual(r['rows'][0]['state'],'excluded')
    def test_counters(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'system.slice'; p.mkdir(); (p/'memory.events').write_text('oom 21\noom_kill 5\n')
            self.assertEqual(oom_events(Path(d)),{'user.slice':None,'system.slice':{'oom':21,'oom_kill':5}})
    def test_bus(self):
        with patch('fixswap.bus.session_protection',return_value={'apply':False}) as p:
            fn,role=handlers(True)['protection/sessions']; self.assertEqual(role,'reader'); self.assertFalse(fn({'limit':10},None)['apply']); p.assert_called_once_with(limit=10)
