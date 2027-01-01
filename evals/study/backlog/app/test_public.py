import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import board
import store


class Smoke(unittest.TestCase):
    def test_client(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "local.db"
            store.init(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO slots VALUES('one','front',10)")
            session = dict(org="one", actor="writer")
            job = dict(org="one", room="front", id="p", author="writer", cost=1, body="hello")

            def lookup(org, actor):
                return [dict(org=org, actor=actor, room="front", publish=True)]

            self.assertEqual(board.request(path, session, job, lookup), "queued")
            seen = []

            def emit(*args):
                seen.append(args)
                return True

            self.assertEqual(
                board.run(path, session, "p", "w", lambda: 1, lookup, emit, seen.append), "sent"
            )
            self.assertEqual(seen, [(("one", "p"), "front", "writer", "hello"), "sent"])
            self.assertEqual(board.import_changes(path, "one", [dict(job, version=1)]), 1)
            self.assertEqual(
                board.invoice([("one", "front", "p", 1, 0, 60000)], {("one", "front"): 3}),
                [("one", 3)],
            )
