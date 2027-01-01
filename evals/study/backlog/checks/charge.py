import unittest
from itertools import permutations

from charge import quote

R = {("o", "r"): 3, ("o", "s"): 4, ("o", "r2"): 9, ("O", "s"): 7}


def row(a, b, k="k", v=1, room="r", org="o"):
    return (org, room, k, v, a, b)


class Charges(unittest.TestCase):
    def test_groups(self):
        rows = [
            row(0, 100),
            row(0, 100, room="s"),
            row(0, 1, room="s", org="O"),
            row(200, 300, "other"),
        ]
        self.assertEqual(quote(rows[:2], R), [("o", 7)])
        self.assertEqual(quote(reversed(rows), R), [("O", 7), ("o", 7)])
        self.assertEqual(quote([row(0, 120000), row(1, 2, "b"), row(3, 90000, "c")], R), [("o", 6)])
        self.assertEqual(quote([row(0, 60000 * 10**20 + 1)], R), [("o", 3 * (10**20 + 1))])

    def test_revisions(self):
        for rows in permutations(
            [row(0, 1), row(0, 2), row(None, None, v=2), row(None, None, v=2)]
        ):
            self.assertEqual(quote(iter(rows), {}), [])
        with self.assertRaisesRegex(ValueError, "^conflict$"):
            quote([row(0, 1), row(None, None)], {})
        for bad in [False, 1.0, -1, None]:
            with self.assertRaisesRegex(ValueError, "^rate$"):
                quote([row(0, 1)], {("o", "r"): bad})
        for bad in [row(1, 1), row(0, None), row(0, True), row(0, 1, v=True), [], row(0, 5, k="")]:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                quote([row(0, 1), row(1, 2), bad], {})
