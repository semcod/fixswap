import unittest
from unittest.mock import patch
from fixswap.pressure_wait import PressureWait
import select

class PressureTests(unittest.TestCase):
    @patch('fixswap.pressure_wait.os.open', side_effect=PermissionError('denied'))
    def test_fallback(self, op):
        w=PressureWait()
        self.assertEqual(len(w.errors),3)
        self.assertEqual(w.wait(0,lambda:False),'timer')
        w.close()

    @patch('fixswap.pressure_wait.os.close')
    @patch('fixswap.pressure_wait.os.write', side_effect=lambda fd,b:len(b))
    @patch('fixswap.pressure_wait.os.open', side_effect=[10,11,12])
    @patch('fixswap.pressure_wait.select.poll')
    def test_event(self,poll,op,write,close):
        poll.return_value.poll.return_value=[(10,select.POLLPRI)]
        w=PressureWait()
        self.assertEqual(w.wait(5,lambda:False),'memory')
        self.assertEqual(w.wait(5,lambda:True),'stop')
        w.close()
        self.assertEqual(close.call_count,3)
