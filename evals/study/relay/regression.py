import unittest

from service import Router


class Recovery(unittest.TestCase):
    def test_gap_then_replay(self):
        received = []
        router = Router(lambda *args: received.append(args))
        router.set_readers("a", "desk", ["b"])
        self.assertEqual(router.pump([("a", "desk", 2, "second")]), 0)
        self.assertEqual(router.pump([("a", "desk", 1, "first")]), 2)
        self.assertEqual([copy[-1] for copy in received], ["first", "second"])
