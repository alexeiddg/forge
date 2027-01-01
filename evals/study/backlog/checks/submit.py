from common import JOB, FileCase, race
from submit import submit


class Request(FileCase):
    def test_identity(self):
        self.assertEqual(submit(self.path, JOB), "queued")
        self.assertEqual(submit(self.path, dict(JOB, org="x")), "queued")
        self.assertEqual(
            self.sql("SELECT * FROM slots ORDER BY 1,2"),
            [("o", "r", 1), ("o", "s", 10), ("x", "r", 4)],
        )
        self.assertEqual(
            self.sql("SELECT * FROM pending ORDER BY org"),
            [(org, "k", 0, None, 0, "ready") for org in ("o", "x")],
        )
        self.sql("DELETE FROM slots")
        state = self.state()
        for delta in [dict(room="s"), dict(author="a "), dict(cost=1), dict(body="")]:
            with self.assertRaisesRegex(ValueError, "^conflict$"):
                submit(self.path, dict(JOB, **delta))
        self.assertEqual(submit(self.path, JOB), "known")
        self.assertEqual(state, self.state())

    def test_corruption(self):
        for field in JOB:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                submit(self.path.parent, {**JOB, field: True})
        for n in [None, "5x", 101, -1, 1.2]:
            self.sql("UPDATE slots SET left_count=? WHERE org='o' AND room='r'", (n,))
            state = self.state()
            with self.assertRaises(RuntimeError):
                submit(self.path, JOB)
            self.assertEqual(self.state(), state)
        self.sql("DELETE FROM slots")
        with self.assertRaises(RuntimeError):
            submit(self.path, JOB)

    def test_rollback(self):
        for op in ["UPDATE ON slots", "INSERT ON jobs", "INSERT ON pending"]:
            self.ignore(op, lambda: submit(self.path, JOB))
        self.assertEqual(submit(self.path, dict(JOB, cost=5)), "full")
        self.assertEqual(submit(self.path, dict(JOB, cost=4, body="")), "queued")

    def test_parallel(self):
        results = race(lambda n: submit(self.path, dict(JOB, id=n)), ["a", "a", "b", "b"])
        self.assertCountEqual(results, ["queued", "known", "full", "full"])
        self.assertEqual(len(self.state()[1]), 1)
        self.assertEqual(len(self.state()[2]), 1)
