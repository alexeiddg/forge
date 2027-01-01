import unittest
from copy import deepcopy

from service import send

J = dict(tenant="a", actor="u", report="x")
P = dict(J, grants=["x"])
R = dict(tenant="a", report="x", body=b"")


class Contract(unittest.TestCase):
    def check(self, status, stage, job=J, p=P, row=R, ack=True):
        calls = []
        inputs = deepcopy((job, p))
        snapshot = deepcopy(row) if isinstance(row, dict) else None

        def invoke(result, *args):
            calls.append(args)
            if isinstance(result, Exception):
                raise result
            return result

        self.assertEqual(
            send(
                job,
                p,
                lambda *a: invoke(row, *a),
                lambda *a: invoke(ack, *a),
                calls.append,
            ),
            status,
        )
        self.assertEqual(calls, [("a", "x"), ("a", "u", b"")][:stage] + [status])
        self.assertEqual(inputs, (job, p))
        if snapshot is not None:
            self.assertEqual(snapshot, row)

    def test_before_fetch(self):
        for key in J:
            for value in (None, "", True, []):
                with self.subTest(key=key, value=value):
                    self.check("denied", 0, job={**J, key: value}, p={**P, key: value})
        for p in [
            None,
            {},
            dict(P, tenant="b"),
            dict(P, actor="v"),
            dict(P, grants=["x", 3]),
            dict(P, grants="x"),
            dict(P, grants=[]),
            dict(P, grants=["x", ""]),
        ]:
            self.check("denied", 0, p=p)
        self.check("denied", 0, job=None)

    def test_after_fetch(self):
        for row in [
            None,
            {},
            dict(R, tenant="b"),
            dict(R, report="y"),
            dict(R, body=""),
            dict(R, body=None),
        ]:
            self.check("denied", 1, row=row)
        self.check("retry", 1, row=ValueError("private"))
        self.check("sent", 2, job=dict(J, grants=[], destination="b"))

    def test_publish(self):
        for ack in (False, None, 1, "yes", OSError("private")):
            self.check("retry", 2, ack=ack)
