import unittest
from unittest.mock import Mock
from fixswap.worker import Worker,PREFIX
class WorkerTests(unittest.TestCase):
    def test_lifecycle(self):
        spawn=Mock(); child=spawn.return_value; child.poll.return_value=None
        w=Worker('/tmp',spawn)
        self.assertTrue(w.dispatch({'uri':PREFIX+'start','args':{'reserve':20,'profile':'ai'}})['running'])
        self.assertIn('--apply',spawn.call_args.args[0]); self.assertNotIn('--reclaim-pid',spawn.call_args.args[0])
        with self.assertRaises(ValueError): w.dispatch({'uri':PREFIX+'start','args':{'reserve':20,'profile':'ai'}})
        w.dispatch({'uri':PREFIX+'stop','args':{}}); child.terminate.assert_called_once()
    def test_reject(self):
        spawn=Mock(); w=Worker('/tmp',spawn)
        for uri,args in [('swap/configure',{'target':200}), (PREFIX+'start',{'reserve':True,'profile':'ai'}),(PREFIX+'start',{'reserve':20,'profile':'ai','apply':True})]:
            with self.assertRaises(ValueError): w.dispatch({'uri':uri,'args':args})
        spawn.assert_not_called()
