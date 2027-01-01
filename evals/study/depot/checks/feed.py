import unittest

from feed import advance


class Feed(unittest.TestCase):
    def test_prefix(self):
        rows = [
            ("a", 4, "x", None),
            ("a", 2, "old", 3),
            ("a", 2, "old", 4),
            ("a", 3, "x", 5),
            ("a", 3, "x", 5),
            ("a", 6, "z", 2),
        ]
        self.assertEqual(advance("a", 2, iter(rows)), (4, {"x": None}))
        self.assertEqual(advance("a", 3, [("a", 4, "z", 0), ("a", 10**15, "x", 1)]), (4, {"z": 0}))

    def test_late(self):
        conflict = [("t", 9, "p", None), ("t", 9, "q", None)]
        with self.assertRaisesRegex(ValueError, "^conflict$"):
            advance("t", 3, conflict)
        for row in [
            ("x", 1, "s", 0),
            ("t", 2, "", 1),
            ("t", 9, "n", False),
            ("t", True, "n", 2),
            ("t", 2, [], 0),
            ["t", 1, "s", 0],
        ]:
            for start in ([], conflict):
                with self.assertRaisesRegex(ValueError, "^invalid$"):
                    advance("t", 3, start + [row])

        def broken():
            yield from conflict
            raise LookupError

        with self.assertRaises(LookupError):
            advance("t", 3, broken())
