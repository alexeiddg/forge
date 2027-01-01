import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from service import move, setup


class Test(unittest.TestCase):
    def test_one(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "test.db"
            setup(p)
            with closing(sqlite3.connect(p)) as db, db:
                db.execute("INSERT INTO depots VALUES('a',8),('b',0)")
            for _ in range(2):
                self.assertTrue(move(p, "k", "a", "b", 8))
