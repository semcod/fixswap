import unittest
from unittest.mock import patch
from fixswap.page_recovery import batches, read_remote_batch, read_remote

class BatchTests(unittest.TestCase):
    def test_limit(self):
        self.assertEqual(list(batches(range(100),32,35)), [list(range(32)),[32,33,34]])
    def test_empty(self):
        self.assertEqual(list(batches([],32,100)),[])
    def test_invalid_batch(self):
        for pages in ([],list(range(129))):
            with self.assertRaises(ValueError): read_remote_batch(123,pages)
    def test_partial_single(self):
        with patch('fixswap.page_recovery.read_remote_batch',return_value=0):
            with self.assertRaises(OSError): read_remote(123,4096)
