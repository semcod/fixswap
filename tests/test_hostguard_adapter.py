import json
import tempfile
import time
import unittest
from pathlib import Path
from fixswap.hostguard_adapter import read_snapshot, storage_report

class HostguardAdapterTest(unittest.TestCase):
    def test_snapshot_and_stale(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'snapshot.json'
            data=dict(schema='fixswap.hostguard.snapshot/v1',boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),monotonic_s=time.monotonic(),storage=dict(schema='fixswap.storage.assess/v1',devices={},warnings=[]))
            p.write_text(json.dumps(data))
            self.assertFalse(read_snapshot(p)['trusted_for_execution'])
            data['monotonic_s']-=60; p.write_text(json.dumps(data))
            with self.assertRaises(ValueError): read_snapshot(p)
    def test_fallback(self):
        r=storage_report(lambda uri,args: {'devices':{}},'/nonexistent/snapshot')
        self.assertEqual(r['source'],'local-proc')
        self.assertTrue(r['advisory_only'])
