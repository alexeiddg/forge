import unittest

import tour


class Smoke(unittest.TestCase):
    def test_preview(self):
        self.assertEqual(
            tour.preview(
                [("A", "B", 2, True)], "A", "B", True, [b"hello"], [("1", "art", 1, 2)], 3
            ),
            ((2, ("A", "B")), ["hello"], (2, 1, ("1",))),
        )
