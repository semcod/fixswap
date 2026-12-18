import unittest, tempfile, struct
from unittest.mock import patch
from fixswap.page_recovery import states, PAGE, SWAPPED, PRESENT
import os
class StateBatch(unittest.TestCase):
    def test_adjacent_and_sparse(self):
        with tempfile.TemporaryFile() as f:
            f.write(struct.pack('=QQQQ',SWAPPED,PRESENT,0,SWAPPED)); f.flush()
            with patch('fixswap.page_recovery.os.pread', wraps=os.pread) as read:
                self.assertEqual(states(f.fileno(),[0,PAGE,3*PAGE]),[SWAPPED,PRESENT,SWAPPED])
                self.assertEqual(read.call_count,2)
    def test_short(self):
        with tempfile.TemporaryFile() as f:
            with self.assertRaises(OSError): states(f.fileno(),[0,PAGE])
