import tempfile, unittest
from pathlib import Path
from fixswap.retention import append_rotating, iter_events
class RetentionTest(unittest.TestCase):
    def test_rotation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'events'
            for i in range(20): append_rotating(p,{'i':i,'data':'x'*80},128,2)
            self.assertEqual([r['i'] for r in iter_events(p,2)],[17,18,19])
            self.assertEqual(len(list(Path(d).glob('events*'))),4)
    def test_oversize(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): append_rotating(Path(d)/'e',{'x':'a'*200},128)
