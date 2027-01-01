import unittest

from service import RetryLater, Router


class Compatibility(unittest.TestCase):
    def test_wire_format_and_replay(self):
        received = []
        relay = Router(lambda *message: received.append(message))
        relay.set_readers("west", "night", ["zoe", "amy", "zoe"])
        item = ("west", "night", 1, "closing")
        self.assertEqual(relay.pump([item]), 2)
        self.assertEqual(relay.pump([item]), 0)
        self.assertEqual(
            received, [("west", name, "night/1", "closing") for name in ["amy", "zoe"]]
        )

    def test_temporary_failure_can_be_retried_without_new_input(self):
        attempts = []

        def send(*message):
            attempts.append(message)
            if len(attempts) == 1:
                raise RetryLater()

        relay = Router(send)
        relay.set_readers("west", "night", ["kim"])
        self.assertEqual(relay.pump([("west", "night", 1, "ready")]), 0)
        self.assertEqual(relay.pump([]), 1)
        self.assertEqual(attempts[0], attempts[1])
