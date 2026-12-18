import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'lab'))
from compare_pages import assess,summarize

class Comparison(unittest.TestCase):
    def test_success(self):
        r={'verdict':'observed-recovery','integrity':True,'result':{'vm_swap_before_kib':4096,'vm_swap_after_kib':2048,'observed_present_bytes':2097152,'errors':0,'stop':'scan complete'}}
        row=assess('pread',r,0,2)
        self.assertTrue(row['confirmed']); self.assertEqual(row['net_mib_s'],1)
        self.assertEqual(summarize([row]*3)['recommendation'],'pread')
    def test_no_success(self):
        row=assess('pread',{},2,1)
        self.assertFalse(row['confirmed']); self.assertIsNone(summarize([row]*3)['recommendation'])
    def test_partial(self):
        rows=[dict(backend='pread',confirmed=True,net_mib_s=2)]*2+[dict(backend='pread',confirmed=False)]
        self.assertIsNone(summarize(rows)['recommendation'])
