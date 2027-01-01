import unittest

from paths import best


class Paths(unittest.TestCase):
    def test_rules(self):
        edges = [
            ("s", "q", 2, True),
            ("s", "q", 20, True),
            ("q", "x", 0, True),
            ("x", "q", 0, True),
            ("q", "t", 2, True),
            ("s", "t", 1, False),
        ]
        self.assertEqual(best(iter(edges), "s", "t", True), (4, ("s", "q", "t")))
        self.assertEqual(best(edges, "s", "t", False), (1, ("s", "t")))
        self.assertIsNone(best(edges, "t", "s", False))
        self.assertEqual(best([], "a", "a", False), (0, ("a",)))
        self.assertEqual(best(edges + [("s", "t", 4, True)], "s", "t", True), (4, ("s", "t")))
        routes = [
            ("s", "b", 0, True),
            ("s", "a", 3, True),
            ("b", "z", 4, True),
            ("a", "z", 1, True),
        ]
        self.assertEqual(best(reversed(routes), "s", "z", True), (4, ("s", "a", "z")))

    def test_validation(self):
        for row in (
            None,
            ("a", "b", True, True),
            ("a", "b", -1, False),
            ("a", "b", 1, 0),
            (" ", "b", 1, False),
        ):
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                best([row], "a", "a", True)

    def test_length(self):
        route = best(((str(i), str(i + 1), 10**20, True) for i in range(1200)), "0", "1200", True)
        self.assertEqual(route[0], 1200 * 10**20)
