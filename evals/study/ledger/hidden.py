import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import service


class Ledger(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "ledger.db"
        service.setup(self.path)
        self.sql("INSERT INTO events VALUES('x',3),('y',7)")

    def sql(self, statement):
        with closing(sqlite3.connect(self.path, timeout=0.5)) as db, db:
            return db.execute(statement).fetchall()

    def check(self, x, *rows, y=7):
        self.assertEqual(self.sql("SELECT * FROM events ORDER BY event"), [("x", x), ("y", y)])
        self.assertEqual(self.sql("SELECT * FROM bookings ORDER BY tenant, token"), list(rows))

    def book(self, tenant="a", token="k", event="x", qty=3):
        return service.reserve(self.path, tenant, token, event, qty)

    def cancel(self, tenant="a"):
        return service.cancel(self.path, tenant, "k")

    def test_lost_response(self):
        self.assertIs(self.book(), True)
        self.assertIs(self.book(), True)
        self.check(0, ("a", "k", "x", 3, 0))

    def test_existing_cancelled(self):
        self.sql("INSERT INTO bookings VALUES('a','k','x',3,1)")
        self.assertIs(self.book(), True)
        self.assertIs(self.cancel(), False)
        self.check(3, ("a", "k", "x", 3, 1))

    def test_conflicts(self):
        self.book()
        for event, qty in [("x", 2), ("y", 3), ("x", 4)]:
            with self.subTest(event=event, qty=qty), self.assertRaises(ValueError):
                self.book(event=event, qty=qty)
        self.check(0, ("a", "k", "x", 3, 0))

    def test_cancelled_conflict(self):
        self.book()
        self.cancel()
        with self.assertRaises(ValueError):
            self.book(event="y")
        self.check(3, ("a", "k", "x", 3, 1))

    def test_denial(self):
        self.book()
        self.assertIs(self.cancel("b"), False)
        self.check(0, ("a", "k", "x", 3, 0))

    def test_collision(self):
        self.book()
        self.assertIs(self.book("b", event="y", qty=2), True)
        self.assertIs(self.cancel("b"), True)
        self.assertIs(self.cancel("b"), False)
        self.check(0, ("a", "k", "x", 3, 0), ("b", "k", "y", 2, 1))

    def test_rejected_key(self):
        self.assertIs(self.book(qty=4), False)
        self.check(3)
        self.assertIs(self.book(qty=1), True)
        self.check(2, ("a", "k", "x", 1, 0))

    def fault(self, operation, call):
        self.sql(f"""CREATE TRIGGER fault AFTER {operation}
                     BEGIN SELECT RAISE(FAIL, 'storage fault'); END""")
        with self.assertRaises(sqlite3.Error):
            call()
        self.sql("DROP TRIGGER fault")

    def test_insert_failure(self):
        self.fault("INSERT ON bookings", self.book)
        self.check(3)
        self.assertIs(self.book(), True)
        self.check(0, ("a", "k", "x", 3, 0))

    def test_credit_failure(self):
        self.book()
        self.fault("UPDATE ON events", self.cancel)
        self.check(0, ("a", "k", "x", 3, 0))
        self.assertIs(self.cancel(), True)
        self.check(3, ("a", "k", "x", 3, 1))

    def pair(self, call):
        start = Barrier(2, timeout=3)

        def run(i):
            start.wait()
            return call(i)

        with ThreadPoolExecutor(2) as pool:
            return list(pool.map(run, (0, 1)))

    def test_last_seats(self):
        results = self.pair(lambda i: self.book(token=str(i), qty=2))
        self.assertCountEqual(results, [True, False])
        self.check(1, ("a", str(results.index(True)), "x", 2, 0))

    def test_duplicate(self):
        self.assertEqual(self.pair(lambda i: self.book()), [True, True])
        self.check(0, ("a", "k", "x", 3, 0))

    def test_double_cancel(self):
        self.book()
        self.assertCountEqual(self.pair(lambda i: self.cancel()), [True, False])
        self.check(3, ("a", "k", "x", 3, 1))
