import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fixswap.recovery_score import RecoveryRanker

class HistoryTest(unittest.TestCase):
    def test_smoothing_and_reset(self):
        with TemporaryDirectory() as d:
            root=Path(d); p=root/'2'; p.mkdir(); (p/'cgroup').write_text('0::/user.slice')
            now=[0]; rank=RecoveryRanker(root,lambda:now[0]); row=dict(pid=2,name='java',swap_kib=1024,identity=dict(pid=2,start_ticks=10,boot_id='b'))
            def sample(t,f):
                now[0]=t; fields=['0']*20; fields[19]='10'; fields[9]=str(f); (p/'stat').write_text('2 (java) '+' '.join(fields)); return rank.assess([row])[0]
            self.assertIsNone(sample(0,0)['major_faults_ema_s'])
            self.assertEqual(sample(1,100)['major_faults_ema_s'],100)
            a=sample(2,100); self.assertEqual(a['major_faults_s'],0); self.assertGreater(a['major_faults_ema_s'],0); self.assertLess(a['major_faults_ema_s'],100)
            self.assertEqual(sample(70,100)['major_faults_ema_s'],0)
            self.assertIsNone(sample(71,0)['major_faults_ema_s'])
            rank.assess([]); self.assertFalse(rank.history)
