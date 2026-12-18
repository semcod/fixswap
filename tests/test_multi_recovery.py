import unittest
from fixswap.multi_recovery import multi

class MultiTests(unittest.TestCase):
    def test_budget_and_authorization(self):
        ids=[dict(pid=i,start_ticks=1,boot_id='b') for i in (2,3,4)]
        rows=[dict(pid=i['pid'],identity=i,swap_kib=s) for i,s in zip(ids,[4096,8192,99999])]
        seen=[]
        def run(call,**a):
            seen.append((a['pid'],a['total_mib']))
            return dict(attempted_mib=a['total_mib'],observed_bytes=0,stop='budget reached')
        r=multi(lambda *a:rows,ids[:2],total_mib=10,identify=lambda *a:None,run=run)
        self.assertEqual(seen,[(3,8),(2,2)])
        self.assertEqual(r['attempted_mib'],10)
    def test_stale_identity(self):
        i=dict(pid=2,start_ticks=1,boot_id='b')
        r=multi(lambda *a:[dict(pid=2,identity=dict(i,start_ticks=2),swap_kib=8192)],[i],identify=lambda *a:None)
        self.assertEqual(r['eligible'],0)
    def test_stop_on_pressure(self):
        ids=[dict(pid=i,start_ticks=1,boot_id='b') for i in (2,3)]
        r=multi(lambda *a:[dict(pid=i['pid'],identity=i,swap_kib=8192) for i in ids],ids,identify=lambda *a:None,run=lambda *a,**k:dict(attempted_mib=1,observed_bytes=0,stop='pressure or reserve'))
        self.assertEqual(len(r['results']),1)

class DynamicTests(unittest.TestCase):
    def test_refresh_and_reserve(self):
        ids=[dict(pid=i,start_ticks=1,boot_id='b') for i in (2,3)]
        seen=[]
        def rank(*a):
            return [dict(pid=i['pid'],identity=i,swap_kib=8192 if i['pid']==2+len(seen) else 4096) for i in ids]
        def run(call,**a):
            seen.append(a['pid']); return dict(attempted_mib=a['total_mib'],observed_bytes=a['total_mib']*1048576,stop='budget reached')
        r=multi(rank,ids,total_mib=20,batch_mib=4,until_reserve=True,apply=True,identify=lambda *a:None,run=run,observe=lambda:dict(total_kib=102400,available_kib=25600 if len(seen)==2 else 51200))
        self.assertEqual(seen,[2,3]); self.assertEqual(r['stop'],'reserve')
    def test_no_progress_excluded(self):
        i=dict(pid=2,start_ticks=1,boot_id='b')
        r=multi(lambda *a:[dict(pid=2,identity=i,swap_kib=8192)],[i],until_reserve=True,apply=True,identify=lambda *a:None,run=lambda *a,**k:dict(attempted_mib=0,observed_bytes=0,stop='no confirmed progress'),observe=lambda:dict(total_kib=102400,available_kib=51200))
        self.assertEqual(len(r['results']),1); self.assertEqual(r['stop'],'candidates exhausted')

    def test_candidate_error_skipped(self):
        ids=[dict(pid=i,start_ticks=1,boot_id='b') for i in (2,3)]
        rows=[dict(pid=i['pid'],identity=i,swap_kib=8192) for i in ids]
        def run(call,**a):
            if a['pid']==2: raise RuntimeError('page recovery unavailable: EXECUTION_ERROR')
            return dict(attempted_mib=a['total_mib'],observed_bytes=0,stop='budget reached')
        r=multi(lambda *a:rows,ids,total_mib=4,until_reserve=True,apply=True,identify=lambda *a:None,run=run,observe=lambda:dict(total_kib=102400,available_kib=51200))
        self.assertEqual([x['pid'] for x in r['results']],[2,3])
        self.assertEqual(r['results'][0]['stop'],'candidate error')
        self.assertEqual(r['attempted_mib'],4)
