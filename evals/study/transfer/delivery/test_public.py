import unittest

from service import send


class Test(unittest.TestCase):
    def test_sent(self):
        row = dict(tenant="a", report="x", body=b"r")
        job = dict(tenant="a", actor="u", report="x")
        out = []
        self.assertEqual(
            send(
                job,
                dict(job, grants=["x"]),
                lambda *_: row,
                lambda *args: out.append(args) or True,
                out.append,
            ),
            "sent",
        )
        self.assertEqual(out, [("a", "u", b"r"), "sent"])
