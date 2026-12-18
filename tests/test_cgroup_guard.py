import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fixswap.cgroup_guard import assess
from fixswap.bus import handlers

class CgroupGuard(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'cg'; self.root.mkdir(); (self.root/'cgroup.controllers').touch()
        self.proc=Path(self.tmp.name)/'proc'; (self.proc/'42').mkdir(parents=True)
        (self.proc/'42'/'cgroup').write_text('0::/parent/child\n')
        for path in ('parent','parent/child'):
            g=self.root/path; g.mkdir(); (g/'memory.current').write_text('100'); (g/'memory.high').write_text('max'); (g/'memory.max').write_text('max')
    def check(self): return assess(42,100,proc=self.proc,root=self.root,margin_bytes=10)
    def test_unlimited(self): self.assertTrue(self.check()['allowed'])
    def test_ancestor(self):
        (self.root/'parent'/'memory.max').write_text('200'); self.assertFalse(self.check()['allowed']); self.assertEqual(self.check()['headroom_bytes'],100)
    def test_high(self):
        (self.root/'parent/child'/'memory.high').write_text('210'); self.assertTrue(self.check()['allowed'])
    def test_missing(self):
        (self.root/'parent'/'memory.current').unlink(); self.assertFalse(self.check()['allowed'])
    def test_traversal(self):
        (self.proc/'42'/'cgroup').write_text('0::/../x\n'); self.assertFalse(self.check()['allowed'])
    def test_reader(self): self.assertEqual(handlers()['cgroup/assess'][1],'reader')
