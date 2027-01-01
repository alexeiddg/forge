import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import service


class Retry(unittest.TestCase):
    def test_retry_after_sellout(self):
        with tempfile.TemporaryDirectory() as folder:
            db = Path(folder) / "data.db"
            service.setup(db)
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute("INSERT INTO events VALUES('show', 1)")
            for _ in range(2):
                self.assertTrue(service.reserve(db, "a", "k", "show", 1))
