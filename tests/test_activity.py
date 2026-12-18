import tempfile, unittest
from pathlib import Path
from fixswap.activity import ActivityRanker

class ActivityTests(unittest.TestCase):
    def test_activity_and_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); now=[1]; rank=ActivityRanker(root,lambda:now[0])
            rows=[dict(pid=p,identity=dict(pid=p,start_ticks=7,boot_id='b'),swap_kib=s) for p,s in [(2,8000),(3,4000)]]
            def write(pid,faults,start=7):
                path=root/str(pid); path.mkdir(exist_ok=True); fields=['0']*20; fields[9]=str(faults); fields[19]=str(start); (path/'stat').write_text(f'{pid} (test name) '+' '.join(fields))
            write(2,0); write(3,0)
            self.assertEqual(rank.order(rows)[0]['pid'],2)
            now[0]=2; write(3,20)
            self.assertEqual(rank.order(rows)[0]['pid'],3)
            now[0]=3; write(3,100,8)
            self.assertEqual(rank.order(rows)[0]['pid'],2)
    def test_missing_metrics(self):
        rank=ActivityRanker(Path('/nonexistent'))
        rows=[dict(pid=p,identity=dict(pid=p,start_ticks=7,boot_id='b'),swap_kib=p) for p in (2,3)]
        self.assertEqual(rank.order(rows)[0]['pid'],3)
