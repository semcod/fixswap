import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from fixswap.slab_analyzer import parse_slab, analyze
from fixswap.bus import handlers

S='slabinfo - version: 2.1\n# header\ndentry 10 20 192 20 1 : tunables 0 0 0 : slabdata 1 2 0\next4_inode_cache 3 4 1024 4 2 : tunables 0 0 0 : slabdata 1 3 0\n'
class SlabTest(unittest.TestCase):
    def test_allocated(self):
        rows=parse_slab(S,4096)
        self.assertEqual(rows[0]['allocated_bytes'],24576)
        self.assertEqual(rows[1]['allocated_bytes'],8192)
    def test_invalid(self):
        with self.assertRaises(ValueError): parse_slab('bad',4096)
        with self.assertRaises(ValueError): parse_slab(S.replace('10 20','30 20'),4096)
    def test_partial_and_complete(self):
        with TemporaryDirectory() as d:
            p=Path(d); (p/'meminfo').write_text('MemTotal: 100 kB\nSlab: 20 kB\n')
            self.assertEqual(analyze(proc=p)['status'],'partial')
            (p/'slabinfo').write_text(S)
            r=analyze(limit=1,proc=p)
            self.assertEqual(r['status'],'ok'); self.assertEqual(len(r['top']),1)
            self.assertEqual(r['vfs_bytes'],r['allocated_bytes'])
    def test_reader(self):
        self.assertEqual(handlers()['slab/analyze'][1],'reader')
