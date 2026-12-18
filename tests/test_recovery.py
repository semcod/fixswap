import tempfile, unittest
from pathlib import Path
from fixswap.recovery import Recovery
class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        p=Path(self.tmp.name); self.sys=p/'sys'; self.sys.write_text('1'); self.r=Recovery(p/'journal',self.sys,'boot')
    def restore(self,t,e):
        self.assertEqual(int(self.sys.read_text()),e); self.sys.write_text(str(t))
    def test_after_write(self):
        self.r.prepare(60,60,1); self.assertEqual(self.r.recover(self.restore),'restored'); self.assertEqual(self.sys.read_text(),'60'); self.assertFalse(self.r.path.exists())
    def test_before_write(self):
        self.sys.write_text('60'); self.r.prepare(60,60,1); self.assertEqual(self.r.recover(self.restore),'restored')
    def test_conflict(self):
        self.r.prepare(60,60,1); self.sys.write_text('20'); self.assertEqual(self.r.recover(self.restore),'conflict'); self.assertTrue(self.r.path.exists())
    def test_reboot(self):
        self.r.prepare(60,60,1); self.r.boot='new'; self.assertEqual(self.r.recover(self.restore),'old_boot'); self.assertEqual(self.sys.read_text(),'1')
