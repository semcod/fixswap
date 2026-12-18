import tempfile
import unittest
from pathlib import Path
from fixswap.ranking import rank_processes
from fixswap.multi_recovery import multi

class TargetedRankingTests(unittest.TestCase):
    def test_only_requested_pids_read(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); seen=[]
            for pid in range(2,202):
                p=root/str(pid); p.mkdir(); (p/'status').write_text('Name: test\nVmSwap: 8192 kB\nVmRSS: 1024 kB\n')
            def identify(pid):
                seen.append(pid); return dict(pid=pid,start_ticks=1,boot_id='b')
            rows=rank_processes(100,1,root,identify,pids=[5,3,5])
            self.assertEqual([r['pid'] for r in rows],[3,5]); self.assertEqual(seen,[3,3,5,5])
            self.assertTrue(all(not r['authorized'] for r in rows))
    def test_invalid_and_empty(self):
        for pids in ([True],[1],['2'],list(range(2,103))):
            with self.assertRaises(ValueError): rank_processes(pids=pids)
        self.assertEqual(rank_processes(pids=[]),[])
    def test_dynamic_passes_only_authorized(self):
        ident=dict(pid=3,start_ticks=1,boot_id='b'); calls=[]
        def call(route,args):
            calls.append(args); return [dict(pid=3,identity=ident,swap_kib=8192)]
        r=multi(call,[ident],until_reserve=True,apply=True,identify=lambda *a:None,run=lambda *a,**k:dict(attempted_mib=0,observed_bytes=0,stop='no confirmed progress'),observe=lambda:dict(total_kib=102400,available_kib=51200))
        self.assertEqual([a['pids'] for a in calls],[[3],[]]); self.assertEqual(r['stop'],'candidates exhausted')
