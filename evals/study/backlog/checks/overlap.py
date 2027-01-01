"""Exploratory integration replay. A reply arrives after another worker takes over."""

import board
from common import GRANT, JOB, SESSION, FileCase


class Overlap(FileCase):
    def test_late_reply(self):
        clock = [0]
        receiver = {}
        attempts = []
        inner = []
        logs = []

        def lookup(org, actor):
            return [dict(GRANT, org=org)]

        def publish(identity, room, author, body):
            attempts.append(identity)
            receiver.setdefault(identity, body)
            if len(attempts) == 1:
                clock[0] = 100
                inner.append(deliver("o"))
                inner.append(deliver("x"))
                return False
            return True

        def deliver(org):
            return board.run(
                self.path,
                dict(SESSION, org=org),
                "k",
                "w",
                lambda: clock[0],
                lookup,
                publish,
                logs.append,
            )

        for org in ("o", "x"):
            job = dict(JOB, org=org, body=org)
            self.assertEqual(
                board.request(self.path, dict(SESSION, org=org), job, lookup), "queued"
            )
        self.assertEqual(deliver("o"), "stale")
        self.assertEqual(inner, ["sent", "sent"])
        self.assertEqual(deliver("o"), "idle")
        self.assertEqual(attempts, [("o", "k"), ("o", "k"), ("x", "k")])
        self.assertEqual(receiver, {("o", "k"): "o", ("x", "k"): "x"})
        self.assertEqual(logs, ["sent", "sent", "retry"])
        slots, _, pending, _ = self.state()
        self.assertEqual(slots, [("o", "r", 1), ("o", "s", 10), ("x", "r", 4)])
        self.assertEqual(pending, [("o", "k", 2, None, 0, "sent"), ("x", "k", 1, None, 0, "sent")])
