import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fixswap.recovery_score import RecoveryRanker
from fixswap.bus import handlers

class ScoreTest(unittest.TestCase):
    def test_order_and_activity(self):
        with TemporaryDirectory() as d:
            root=Path(d); now=[0]; rows=[]
            for pid,name in [(2,'cline'),(3,'java'),(4,'gnome-keyring-d')]:
                p=root/str(pid);p.mkdir();(p/'cgroup').write_text('0::/user.slice')
                fields=['0']*20;fields[19]='10';(p/'stat').write_text(f'{pid} ({name}) '+' '.join(fields))
                rows.append(dict(pid=pid,name=name,swap_kib=1024,identity=dict(pid=pid,start_ticks=10,boot_id='b')))
            r=RecoveryRanker(root,lambda:now[0]); a=r.assess(rows)
            self.assertEqual([x['pid'] for x in a],[2,3,4]);self.assertFalse(a[0]['activity_measured']);self.assertEqual(a[-1]['score'],0)
            now[0]=1; fields[9]='100';(root/'3'/'stat').write_text('3 (java) '+' '.join(fields))
            self.assertEqual(r.order(rows)[0]['pid'],3)
            fields[19]='11';(root/'3'/'stat').write_text('3 (java) '+' '.join(fields));self.assertNotIn(3,[x['pid'] for x in r.order(rows)])
    def test_reader(self):
        self.assertEqual(handlers()['workload/score'][1],'reader')
