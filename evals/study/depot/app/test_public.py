import unittest

import depot


class Smoke(unittest.TestCase):
    def test_one(self):
        self.assertEqual(
            depot.preview(
                "t",
                0,
                [("t", 1, "p", 4)],
                [("x", 1)],
                {"x": (1, {"p": 2})},
                [("s", 0, 2, 2)],
                {"s": 1},
            ),
            ((1, {"p": 4}), {"p": 2}, [("s", 0, 2, 1, 2)]),
        )
