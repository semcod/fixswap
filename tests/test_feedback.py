import unittest
from fixswap.feedback import metrics, evaluate, replay
class FeedbackTests(unittest.TestCase):
    def s(self,t,**kw): return dict(dict(t=t,ram=40,mempsi=0,iopsi=0,pin=0,pout=0,oom=0,current=60),**kw)
    def test_worse(self): self.assertEqual(evaluate(self.s(1),self.s(2),self.s(3,mempsi=10))['outcome'],'worse')
    def test_better(self): self.assertEqual(evaluate(self.s(1),self.s(2,mempsi=10),self.s(3))['outcome'],'better')
    def test_reset(self):
        with self.assertRaises(ValueError): metrics(self.s(1,pin=10),self.s(2))
    def test_empty(self): self.assertEqual(replay([])['ranking'],[])
    def test_sessions(self):
        rows=[dict(type='auto.decision',correlation_id='a',data={'sample':self.s(t)}) for t in (1,2,3)]
        self.assertEqual(replay(rows)['ranking'][0]['windows'],1)
