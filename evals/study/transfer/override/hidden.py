import unittest

from domain import valid
from service import Settings


class Contract(unittest.TestCase):
    def setUp(self):
        self.s = Settings(dict(limit=1, enabled=True))
        self.s.reload(b'{"p":{"limit":2}}')

    def test_all_or_nothing(self):
        for data in [
            b'{"p":{"limit":10},"private":{"limit":true}}',
            b'{"p":{"enabled":0}}',
            b'{"p":null}',
            b"[]",
            b'{"p":{"limit":3,"l\\u0069mit":4}}',
            b'{"p":{},"\\u0070":{}}',
            b'{"":{}}',
            b'{"\\ud800":{}}',
            b'{"p":{"private":1}}',
            b'{"p":{"limit":NaN}}',
            b"\xff",
            "{}",
            "{}".encode("utf16"),
            b'{"p":{"limit":0.0}}',
            None,
            b"[" * 1500 + b"]" * 1500,
        ]:
            with self.subTest(data=repr(data)[:50]):
                with self.assertRaises(ValueError) as exc:
                    self.s.reload(data)
                self.assertNotIn("private", str(exc.exception))
                self.assertEqual(self.s.effective("p"), dict(limit=2, enabled=True))

    def test_predicate(self):
        for x in [
            None,
            [],
            {"limit": True},
            {"enabled": 1},
            {"limit": -1},
            {"limit": 1001},
            {"limit": 7.0},
            {"extra": 1},
        ]:
            self.assertIs(valid(x), False)
        for x in [{}, {"limit": 0}, {"enabled": False, "limit": 1000}]:
            self.assertIs(valid(x), True)

    def test_snapshots(self):
        d = dict(limit=4, enabled=True)
        s = Settings(d)
        d.clear()
        self.assertEqual(s.reload(b'{"A":{"limit":0,"enabled":false},"a":{}}'), 2)
        s.effective("A").clear()
        self.assertEqual(s.effective("A"), dict(limit=0, enabled=False))
        self.assertEqual(s.effective("a"), dict(limit=4, enabled=True))
        self.assertEqual(s.reload(b"{}"), 0)
        s.effective("A").clear()
        self.assertEqual(s.effective("A"), dict(limit=4, enabled=True))
