import unittest

from service import build


class Public(unittest.TestCase):
    def test_single(self):
        row = ("w", "c", "x", 1, "ready")
        self.assertEqual(build([row], {("w", "c")}), [row])
        self.assertEqual(build([row], set()), [])
