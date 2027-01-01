import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import store

JOB = dict(org="o", author="a", room="r", id="k", cost=3, body="v")
SESSION = dict(org="o", actor="a")
GRANT = dict(org="o", actor="a", room="r", publish=True)


def race(fn, values):
    start = Barrier(len(values), timeout=4)

    def call(x):
        start.wait()
        return fn(x)

    with ThreadPoolExecutor(len(values)) as pool:
        return list(pool.map(call, values))


class FileCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "db"
        store.init(self.path)
        self.sql("INSERT INTO slots VALUES ('o','r',4),('x','r',7),('o','s',10)")

    def sql(self, command, args=()):
        with closing(sqlite3.connect(self.path, timeout=0.5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return db.execute(command, args).fetchall()

    def state(self):
        return [
            self.sql(f"SELECT * FROM {t} ORDER BY 1,2")
            for t in ("slots", "jobs", "pending", "events")
        ]

    def ignore(self, op, run):
        old = self.state()
        self.sql(f"CREATE TRIGGER stopped BEFORE {op} BEGIN SELECT RAISE(IGNORE); END")
        try:
            with self.assertRaises(RuntimeError):
                run()
        finally:
            self.sql("DROP TRIGGER stopped")
        self.assertEqual(old, self.state())
