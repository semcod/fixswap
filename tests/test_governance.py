import unittest,tempfile,json
from pathlib import Path
from fixswap.governance import load_policy,event,append,report
class Governance(unittest.TestCase):
 def test_policy(self):
  self.assertEqual(load_policy('policies/memory.json')['reserve'],20)
 def test_unsafe(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'p'; v=load_policy('policies/memory.json');v['allow_kill']=True;p.write_text(json.dumps(v))
   with self.assertRaises(ValueError):load_policy(p)
 def test_replay(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'events';append(p,event('policy.decision',{},'x'));self.assertEqual(report(p)['counts'],{'policy.decision':1})
