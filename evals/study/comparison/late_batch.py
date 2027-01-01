"""Diagnostic regression for the shared miss. Never give this file to study agents."""

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import mirror
import store


class Replication(unittest.TestCase):
    def test_superseded(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "data"
            store.init(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO events VALUES ('a','k',7,NULL)")
            batch = [dict(org="a", id="k", version=5, body=v) for v in ("old", "other")]
            self.assertEqual(mirror.apply(path, "a", batch), 0)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(list(db.execute("SELECT * FROM events")), [("a", "k", 7, None)])
