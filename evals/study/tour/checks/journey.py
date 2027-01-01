import unittest

import tour


class Journey(unittest.TestCase):
    def test_preview(self):
        edges = [("a", "b", 1, False), ("a", "z", 2, True), ("z", "b", 1, True)]
        rows = [("X", "g", 2, 2), ("Y", "g", 3, 5), ("Z", "f", 2, 2)]
        self.assertIsNone(tour.preview(edges, "b", "a", False, [], [], 8))
        self.assertEqual(
            tour.preview(edges, "a", "b", True, [b"\\", b"|a||"], rows, 8),
            ((3, ("a", "z", "b")), ["|a", ""], (7, 5, ("Y", "Z"))),
        )
