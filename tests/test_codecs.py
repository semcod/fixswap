import unittest
from fixswap.codecs import native_codecs
class CodecTests(unittest.TestCase):
    def test_roundtrip(self):
        codecs,missing=native_codecs()
        self.assertEqual(len(codecs)+len(missing),2)
        for name,enc,dec in codecs:
            with self.subTest(codec=name):
                data=b'abc'*4096
                self.assertEqual(dec(enc(data),len(data)),data)
                with self.assertRaises(ValueError): dec(enc(data),1)
