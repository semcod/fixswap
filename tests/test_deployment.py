import unittest,tempfile,json
from pathlib import Path
from fixswap.deployment import registry
class DeploymentTests(unittest.TestCase):
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d:
            p=json.loads(Path('policies/memory.json').read_text()); a=registry(d,'stage',policy=p)['version']; registry(d,'activate',version=a)
            p['reserve']=30; b=registry(d,'stage',policy=p)['version']; registry(d,'activate',version=b,expected=a)
            self.assertEqual(registry(d,'rollback',expected=b)['active'],a)
            with self.assertRaises(ValueError): registry(d,'activate',version=b,expected=b)
    def test_unsafe(self):
        with tempfile.TemporaryDirectory() as d:
            p=json.loads(Path('policies/memory.json').read_text()); p['allow_kill']=True
            with self.assertRaises(ValueError): registry(d,'stage',policy=p)
