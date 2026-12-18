import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fixswap.sensitive_guard import assess
from fixswap.page_recovery import recover
from fixswap.reclaim import run

class SensitiveGuard(unittest.TestCase):
    def sample(self,comm,exe,group='0::/user.slice/test.scope',fail=False):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); p=root/'123'; p.mkdir()
            (p/'comm').write_text(comm); (p/'exe').symlink_to('/usr/bin/'+exe); (p/'cgroup').write_text(group)
            def check(*args):
                if fail: raise ValueError('changed')
            return assess(123,{},root,check)
    def test_truncated_comm(self): self.assertFalse(self.sample('gnome-keyring-d','gnome-keyring-daemon')['allowed'])
    def test_exe(self): self.assertFalse(self.sample('python','ssh-agent')['allowed'])
    def test_group(self): self.assertFalse(self.sample('python','python','0::/user.slice/gnome-keyring-daemon.service')['allowed'])
    def test_normal(self): self.assertTrue(self.sample('cline','cline')['allowed'])
    def test_identity(self): self.assertFalse(self.sample('cline','cline',fail=True)['allowed'])
    def test_missing(self): self.assertFalse(assess(123,{},Path('/nonexistent'),lambda *a:None)['allowed'])
    def test_recover_blocks_before_open(self):
        with patch('fixswap.page_recovery.verify'), patch('fixswap.page_recovery.require_safe',side_effect=PermissionError), patch('builtins.open') as op:
            with self.assertRaises(PermissionError): recover(123,apply=True,expected_identity={'pid':123})
            op.assert_not_called()
    def test_legacy_blocks_before_pidfd(self):
        with patch('fixswap.reclaim.memory',return_value={'available_kib':900,'total_kib':1000}), patch('fixswap.reclaim.verify'), patch('fixswap.reclaim.require_safe',side_effect=PermissionError), patch('fixswap.reclaim.pidfd_open') as op:
            with self.assertRaises(PermissionError): run(123,apply=True,expected_identity={'pid':123})
            op.assert_not_called()
