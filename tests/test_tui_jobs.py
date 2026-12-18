import unittest
from threading import Event
from fixswap.tui import Jobs

class JobsTests(unittest.TestCase):
    def test_single_job(self):
        j=Jobs(); gate=Event()
        try:
            self.assertTrue(j.submit('plan',gate.wait))
            self.assertIsNone(j.poll())
            self.assertFalse(j.submit('other',lambda:None))
            gate.set(); j.future.result(timeout=2)
            self.assertEqual(j.poll(),('plan',True,None))
        finally:
            gate.set(); j.close()
    def test_error(self):
        j=Jobs()
        try:
            j.submit('plan',lambda:1/0)
            with self.assertRaises(ZeroDivisionError): j.future.result(timeout=2)
            self.assertEqual(j.poll(),('plan',None,'ZeroDivisionError'))
        finally: j.close()
