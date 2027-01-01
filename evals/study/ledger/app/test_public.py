import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import service


class BookingTests(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "tickets.db"
            service.setup(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO events VALUES('show', 5)")
            self.assertIs(service.reserve(path, "a", "k", "show", 2), True)
            self.assertIs(service.reserve(path, "a", "k", "show", 2), True)
            self.assertIs(service.reserve(path, "b", "x", "show", 4), False)
            self.assertIs(service.cancel(path, "a", "k"), True)
            self.assertIs(service.cancel(path, "a", "k"), False)
            with closing(sqlite3.connect(path)) as db:
                self.assertEqual(db.execute("SELECT available FROM events").fetchone(), (5,))
