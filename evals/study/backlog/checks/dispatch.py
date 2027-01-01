import io
import unittest
from contextlib import redirect_stderr, redirect_stdout

from common import GRANT, JOB, SESSION
from dispatch import deliver


class Delivery(unittest.TestCase):
    def check(self, expected, grants=None, row=JOB, ack=True, stage=4):
        calls = []
        grants = iter(grants if grants is not None else [[GRANT], [GRANT]])

        def invoke(kind, args, value):
            calls.append((kind, args))
            if isinstance(value, Exception):
                raise value
            return value

        buff = io.StringIO()
        with redirect_stdout(buff), redirect_stderr(buff):
            result = deliver(
                SESSION,
                dict(JOB, body="old"),
                lambda *a: invoke("check", a, next(grants)),
                lambda *a: invoke("load", a, row),
                lambda *a: invoke("send", a, ack),
                calls.append,
            )
        self.assertEqual(buff.getvalue(), "")
        self.assertEqual(result, expected)
        body = row.get("body") if type(row) is dict else None
        authorize = ("check", ("o", "a"))
        self.assertEqual(
            calls,
            [authorize, ("load", ("o", "k")), authorize, ("send", (("o", "k"), "r", "a", body))][
                :stage
            ]
            + [expected],
        )

    def test_denial(self):
        for bad in ([], None, RuntimeError("private")):
            self.check("denied", [bad], stage=1)
            self.check("denied", [[GRANT], bad], stage=3)
        for key in ("id", "org", "room", "author"):
            self.check("denied", row={**JOB, key: "wrong"}, stage=2)
        for bad in [None, {}, dict(JOB, body=None), dict(JOB, body=1)]:
            self.check("denied", row=bad, stage=2)

    def test_ack(self):
        self.check("retry", row=OSError("private"), stage=2)
        for ack in [None, False, 1, "true", {}, ValueError("private")]:
            self.check("retry", ack=ack)
        self.check("sent", row=dict(JOB, body=""))
