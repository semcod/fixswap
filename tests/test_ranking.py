import tempfile, unittest
from pathlib import Path
from fixswap.ranking import rank_processes
class RankingTests(unittest.TestCase):
    def test_rank(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for pid,swap in [(2,20000),(3,40000),(4,1)]:
                p=root/str(pid); p.mkdir(); (p/'status').write_text(f'Name: test\nVmSwap: {swap} kB\nVmRSS: 100 kB\n')
            rows=rank_processes(root=root,identify=lambda p:{'pid':p})
            self.assertEqual([r['pid'] for r in rows],[3,2]); self.assertFalse(rows[0]['authorized'])
    def test_invalid(self):
        with self.assertRaises(ValueError): rank_processes(limit=0)
    def test_identity_change(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); p=root/'2'; p.mkdir(); (p/'status').write_text('Name: test\nVmSwap: 40000 kB\n')
            seq=iter([1,2]); self.assertEqual(rank_processes(root=root,identify=lambda p:next(seq)),[])

    def test_activity_ranking(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for pid,swap,state,ticks in [(2,40000,'R',150),(3,30000,'S',5)]:
                p=root/str(pid); p.mkdir()
                (p/'status').write_text(f'Name: test{pid}\nVmSwap: {swap} kB\nVmRSS: 100 kB\n')
                (p/'stat').write_text(f'{pid} (test) {state} ' + ' '.join(['0']*10) + f' {ticks} 0\n')
            rows=rank_processes(root=root,identify=lambda p:{'pid':p})
            self.assertEqual([r['pid'] for r in rows],[3,2])
            self.assertEqual(rows[0]['state'],'S'); self.assertEqual(rows[0]['cpu_ticks'],5)
            self.assertTrue(rows[1]['busy']); self.assertFalse(rows[1]['authorized'])
