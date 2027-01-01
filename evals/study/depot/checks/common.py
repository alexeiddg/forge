import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class Fixture(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "data"
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript("""
CREATE TABLE stock(t TEXT, part TEXT, qty INTEGER NOT NULL, PRIMARY KEY(t,part));
CREATE TABLE claims(t TEXT, req TEXT, part TEXT, qty INTEGER NOT NULL, PRIMARY KEY(t,req,part));
INSERT INTO stock VALUES('a','p',5), ('b','p',5), ('a','q',3);
""")

    def state(self):
        with closing(sqlite3.connect(self.path)) as db:
            return tuple(
                list(db.execute(f"SELECT * FROM {t} ORDER BY 1,2,3")) for t in ("stock", "claims")
            )
