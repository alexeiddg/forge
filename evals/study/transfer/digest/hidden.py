import unittest
from itertools import permutations

from domain import permitted
from service import build


class Contract(unittest.TestCase):
    def test_grants(self):
        grants = {("a", "b"), ("b", "a")}
        denied = ("a", "a", "i", 1, "private")
        self.assertIs(permitted(denied, grants), False)
        self.assertEqual(build([denied, (*denied[:4], None)], grants), [])

    def test_identity(self):
        rows = [("a", "b", "i", 1, ""), ("a", "c", "i", 1, "two"), ("b", "b", "i", 2, "three")]
        grants = {r[:2] for r in rows}
        for order in permutations(rows):
            self.assertEqual(build(iter(order), grants.copy()), rows)

    def test_winner(self):
        first = ("a", "b", "i", 1, "private")
        grants = {first[:2]}
        tied = (*first[:4], None)
        newer = (*first[:3], 2, "")
        for order in permutations([first, tied, newer, newer]):
            self.assertEqual(build(iter(order), grants), [newer])
        for value in [None, "different"]:
            for order in permutations([first, (*first[:4], value)]):
                with self.assertRaises(ValueError) as exc:
                    build(order, grants)
                self.assertEqual(exc.exception.args, ("conflict",))
        self.assertEqual(build([(*first[:3], 2, None), first], grants), [])
