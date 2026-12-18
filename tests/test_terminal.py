import io, unittest
from fixswap.terminal import Dashboard, bar
class TTY(io.StringIO):
    def isatty(self): return True
class Terminal(unittest.TestCase):
    def test_bar(self): self.assertEqual(bar(50,4),'##--')
    def test_non_tty(self):
        s=io.StringIO(); Dashboard(stream=s).draw({},'test'); self.assertEqual(s.getvalue(),'')
    def test_measured_delta(self):
        s=TTY(); d=Dashboard(stream=s); m=dict(total_kib=10000,available_kib=5000,swap_used_kib=4096,swap_total_kib=8192)
        d.draw(m,'DRY RUN'); d.draw(dict(m,swap_used_kib=3072),'APPLY')
        self.assertIn('+1.0 MiB',s.getvalue()); self.assertIn('\x1b[5A',s.getvalue())
