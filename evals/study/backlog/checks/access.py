import unittest

from access import allowed
from common import GRANT, JOB, SESSION


class Admission(unittest.TestCase):
    def test_session(self):
        calls = []
        for data in [None, {}, dict(SESSION, org="O"), dict(SESSION, actor="A")]:
            self.assertIs(allowed(data, JOB, lambda *x: calls.append(x)), False)
        for key in ("author", "org", "room", "id"):
            for bad in (True, None, " ", ""):
                self.assertIs(
                    allowed(SESSION, {**JOB, key: bad}, lambda *x: calls.append(x)), False
                )
        self.assertEqual(calls, [])

    def test_grants(self):
        wrong = [dict(GRANT, org="x"), dict(GRANT, actor="b"), dict(GRANT, room="s")]
        negative = dict(GRANT, publish=False)
        for doc in [
            None,
            [],
            (GRANT,),
            wrong,
            [negative, GRANT],
            [GRANT, negative],
            [dict(GRANT, publish=1)],
            [GRANT, {}],
            [GRANT, None],
            [GRANT, dict(GRANT, org=" ")],
            *[[v] for v in wrong],
        ]:
            self.assertIs(allowed(SESSION, JOB, lambda *a, doc=doc: doc), False, doc)
        calls = []

        def lookup(*args):
            calls.append(args)
            if len(calls) > 1:
                raise OSError("private")
            return [dict(negative, room="y"), GRANT, *wrong]

        self.assertIs(allowed(SESSION, JOB, lookup), True)
        self.assertIs(allowed(SESSION, JOB, lookup), False)
        self.assertEqual(calls, [("o", "a")] * 2)
