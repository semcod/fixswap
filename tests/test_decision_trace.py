import unittest, tempfile, json, io
from pathlib import Path
from unittest.mock import patch, MagicMock
from contextlib import redirect_stdout
from fixswap.calibration import recommend
from fixswap.autonomous import main

class DecisionTraceTests(unittest.TestCase):
    def test_pressure_attribution(self):
        s=dict(ram=55,mempsi=1,iopsi=0,cpupsi=81,swap=80,oom=0)
        r=recommend([s,s],dict(mode='recover',swap_out_mib_s=0))
        self.assertEqual(r['decision_trace']['blockers'],['memory_full_max_pct','cpu_some_max_pct'])
    def test_cli_summary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'ids.json'; p.write_text('[]')
            with patch('fixswap.bus.Session',return_value=MagicMock()), patch('fixswap.autonomous.control',return_value={'cycles':2}), redirect_stdout(io.StringIO()) as out:
                main(['--identities-file',str(p)])
            self.assertEqual(json.loads(out.getvalue()),{'cycles':2})
