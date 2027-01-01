import unittest

from labels import read


class Labels(unittest.TestCase):
    def test_splits(self):
        data = "|é\\|🐙||\\\\|".encode()
        for i in range(len(data) + 1):
            self.assertEqual(read(iter([data[:i], b"", data[i:]])), ["", "é|🐙", "", "\\"])
        self.assertEqual(read([]), [])
        self.assertEqual(read([b"x|"]), ["x"])
        self.assertEqual(read([b" a\n"]), [" a\n"])

    def test_errors(self):
        for seq in ([b"\\?"], [b"\\"], [b"\0"], [b"\xf0\x9f"], [b"\xff"], [bytearray()]):
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                read(seq)

        def invalid():
            yield b"\\w"
            raise RuntimeError

        with self.assertRaisesRegex(ValueError, "^invalid$"):
            read(invalid())
        with self.assertRaises(ZeroDivisionError):
            read(1 // i for i in [0])


class Prefix(unittest.TestCase):
    def test_no_extra_request(self):
        def blocks(data):
            yield data
            raise AssertionError("requested data after irreversible failure")

        for data in [b"\\\xc2", b"ok\\\xe2\x82", b"\xed\xa0", b"\xed\xbf"]:
            with self.subTest(data=data), self.assertRaisesRegex(ValueError, r"^invalid\Z"):
                read(blocks(data))

    def test_valid_neighbors(self):
        self.assertEqual(read([b"\\", b"\\\xc2", b"\xa0|"]), ["\\\xa0"])
        self.assertEqual(read([b"\xed\x9f", b"\xbf"]), ["\ud7ff"])
