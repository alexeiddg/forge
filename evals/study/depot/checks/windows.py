import unittest

from windows import over


class Windows(unittest.TestCase):
    def test_segments(self):
        rows = [
            ("k", -2, 1, 4),
            ("k", 1, 5, 3),
            ("k", -2, 1, 4),
            ("k", 5, 6, 2),
            ("k", 6, 10, 3),
            ("A", 0, 10**20, 7),
        ]
        self.assertEqual(
            over(reversed(rows), {"k": 2, "A": 3}),
            [("A", 0, 10**20, 4, 4 * 10**20), ("k", -2, 5, 6, 22), ("k", 6, 10, 1, 4)],
        )
        self.assertEqual(over([("r", 0, 3, 2), ("r", 1, 2, 2)], {"r": 3}), [("r", 1, 2, 1, 1)])

    def test_invalid(self):
        for row in [
            ("q", 1, 2, 2),
            ("k", 1, 1, 1),
            ("k", True, 3, 1),
            ("k", 1, 2, True),
            ("k", 1, 2, 0),
            ([], 1, 2, 2),
        ]:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                over([row], {"k": 2})
        for caps in [{"k": False}, {"k": -2}, {" ": 2}]:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                over([], caps)
