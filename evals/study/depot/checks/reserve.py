import sqlite3
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing

from common import Fixture
from reserve import take


class Reserve(Fixture):
    def test_retry(self):
        call = (self.path, "a", "req")
        self.assertIs(take(*call, iter([("p", 2), ("q", 1), ("p", 3)])), True)
        prior = self.state()
        self.assertIs(take(*call, [("q", 1), ("p", 5)]), False)
        with self.assertRaisesRegex(ValueError, "^conflict$"):
            take(*call, [("q", 1)])
        self.assertEqual(self.state(), prior)
        self.assertIs(take(self.path, "b", "req", [("p", 5)]), True)
        self.assertEqual(self.state()[0], [("a", "p", 0), ("a", "q", 2), ("b", "p", 0)])

    def test_rollback(self):
        before = self.state()
        for part in ("missing", "q"):
            with self.assertRaisesRegex(ValueError, "^short$"):
                take(self.path, "a", "req", [("p", 1), (part, 4)])
            self.assertEqual(before, self.state())
        for action, table in (("UPDATE", "stock"), ("INSERT", "claims")):
            with closing(sqlite3.connect(self.path)) as db:
                db.execute(
                    f"CREATE TRIGGER lost BEFORE {action} ON {table} WHEN NEW.part='q' BEGIN SELECT RAISE(IGNORE); END"
                )
            with self.assertRaisesRegex(RuntimeError, "^lost$"):
                take(self.path, "a", "r", [("p", 2), ("q", 1)])
            self.assertEqual(before, self.state())
            with closing(sqlite3.connect(self.path)) as db:
                db.execute("DROP TRIGGER lost")

    def test_rejected(self):
        for items in [[], [("p", True)], [("p", 2**63 - 1), ("p", 1)], [(" ", 1)], [["p", 2]]]:
            with self.assertRaisesRegex(ValueError, "^invalid$"):
                take(str(self.path / "missing"), "a", "r", items)

    def test_parallel(self):
        def run(i):
            return take(self.path, "a", "r", [("p", 4)])

        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(sorted(pool.map(run, range(4))), [False] * 3 + [True])
        self.assertEqual(self.state()[0][0], ("a", "p", 1))

    def test_actual_error(self):
        before = self.state()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(
                "CREATE TRIGGER reject BEFORE INSERT ON claims WHEN NEW.part='q' BEGIN SELECT RAISE(ABORT,'reject'); END"
            )
        with self.assertRaises(sqlite3.Error):
            take(self.path, "a", "token", [("p", 3), ("q", 2)])
        self.assertEqual(before, self.state())
