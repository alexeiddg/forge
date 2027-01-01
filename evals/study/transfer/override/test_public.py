import unittest

from service import Settings


class Test(unittest.TestCase):
    def test_defaults(self):
        s = Settings({"limit": 4, "enabled": True})
        self.assertEqual(s.reload(b'{"p":{"limit":7}}'), 1)
        self.assertEqual(s.effective("p"), {"limit": 7, "enabled": True})
