import unittest
from itertools import permutations

from visits import choose


class Visits(unittest.TestCase):
    def test_choice(self):
        options = [("a", "x", 1, 3), ("b", "x", 1, 4), ("c", "y", 1, 2)]
        for items in permutations(options):
            self.assertEqual(choose(iter(items), 2), (6, 2, ("b", "c")))
        self.assertEqual(choose([("z", "f", 1, 4), ("a", "g", 2, 4)], 2), (4, 1, ("z",)))
        self.assertEqual(
            choose([("z", "f", 1, 3), ("b", "g", 1, 3), ("a", "x", 2, 6)], 2), (6, 2, ("a",))
        )
        self.assertEqual(
            choose([(str(i), str(i), 1, i) for i in range(240)], 3), (714, 3, ("237", "238", "239"))
        )

    def test_invalid(self):
        for item in (
            ("x", "other", 9, 1),
            (" ", "g", 1, 0),
            ("b", "g", True, 2),
            ("b", "g", 1, False),
            None,
        ):
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                choose([("x", "g", 2, 3), item], 0)
        with self.assertRaisesRegex(ValueError, "^invalid$"):
            choose([], True)
