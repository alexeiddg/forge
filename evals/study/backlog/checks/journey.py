import board
from common import GRANT, JOB, SESSION, FileCase


class Journey(FileCase):
    def test_retry(self):
        clock = [0]
        attempts = []
        accepted = {}
        log = []

        def grant(*args):
            return [GRANT]

        def publish(identity, room, author, body):
            attempts.append(identity)
            accepted.setdefault(identity, body)
            if len(attempts) == 1:
                raise OSError("response lost")
            return True

        def run():
            return board.run(
                self.path, SESSION, "k", "same", lambda: clock[0], grant, publish, log.append
            )

        self.assertEqual(board.request(self.path, SESSION, JOB, grant), "queued")
        self.assertEqual(run(), "retry")
        clock[0] += 10
        self.assertEqual(board.request(self.path, SESSION, JOB, grant), "known")
        self.assertEqual(run(), "sent")
        self.assertEqual(run(), "idle")
        self.assertEqual(attempts, [("o", "k")] * 2)
        self.assertEqual(accepted, {("o", "k"): "v"})
        self.assertEqual(log, ["retry", "sent"])
        self.assertEqual(self.state()[2], [("o", "k", 2, None, 0, "sent")])
        self.assertEqual(self.state()[0][0], ("o", "r", 1))
        data = [dict(JOB, version=1), dict(JOB, version=2, body=None)]
        self.assertEqual(board.import_changes(self.path, "o", reversed(data)), 1)
        self.assertEqual(board.import_changes(self.path, "o", data[:1]), 0)
        self.assertEqual(self.state()[-1], [("o", "k", 2, None)])
        self.assertEqual(
            board.invoice([("o", "r", "k", 1, 0, 61000), ("o", "r", "k", 2, None, None)], {}), []
        )

    def test_revoked(self):
        answers = iter([[GRANT], [GRANT], [GRANT, dict(GRANT, publish=False)]])

        def grant(*args):
            return next(answers)

        self.assertEqual(board.request(self.path, SESSION, JOB, grant), "queued")
        seen = []
        self.assertEqual(
            board.run(
                self.path,
                SESSION,
                "k",
                "w",
                lambda: 1,
                grant,
                lambda *a: seen.append(a),
                seen.append,
            ),
            "denied",
        )
        self.assertEqual(seen, ["denied"])
        self.assertEqual(self.state()[2], [("o", "k", 1, None, 0, "denied")])
        self.assertEqual(
            board.run(
                self.path,
                SESSION,
                "k",
                "w",
                lambda: 2,
                grant,
                lambda *a: seen.append(a),
                seen.append,
            ),
            "idle",
        )
