import importlib.util
import tempfile
import unittest
from fixswap.bus import Session

@unittest.skipUnless(importlib.util.find_spec('uribus'), 'real uribus not installed')
class RuntimeTests(unittest.TestCase):
    def test_status_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            with Session(d) as session:
                result=session.call('memory/status',{})
                self.assertGreater(result['result']['total_kib'],0)
