import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

from service import move, setup


class Contract(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.p = Path(d.name) / "db"
        setup(self.p)
        self.sql("INSERT INTO depots VALUES('a',8),('b',95),('c',0),('d',NULL)")

    def sql(self, q):
        with closing(sqlite3.connect(self.p, timeout=0.5)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            return db.execute(q).fetchall()

    def snapshot(self):
        return self.sql("SELECT * FROM depots ORDER BY name"), self.sql(
            "SELECT * FROM moves ORDER BY id"
        )

    def test_replay(self):
        self.assertIs(move(self.p, "k", "a", "b", 8), False)
        self.assertIs(move(self.p, "k", "a", "c", 9), False)
        self.assertIs(move(self.p, "k", "a", "c", 8), True)
        snap = self.snapshot()
        self.assertEqual(snap, ([("a", 0), ("b", 95), ("c", 8), ("d", None)], [("k", "a", "c", 8)]))
        self.assertIs(move(self.p, "k", "a", "c", 8), True)
        for args in [("a", "c", 1), ("a", "b", 8), ("d", "c", 8)]:
            with self.assertRaises(ValueError):
                move(self.p, "k", *args)
        self.assertEqual(snap, self.snapshot())

    def test_bad_state(self):
        snap = self.snapshot()
        for qty in [True, 1.0, 0, -1, 101]:
            with self.assertRaises(ValueError):
                move(self.p, "k", "a", "b", qty)
        for src, dst in [("d", "b"), ("a", "d"), ("absent", "c"), ("a", "absent")]:
            with self.assertRaises(RuntimeError):
                move(self.p, "k", src, dst, 8)
        self.assertEqual(snap, self.snapshot())
        self.sql("UPDATE depots SET balance='8units' WHERE name='a'")
        with self.assertRaises(RuntimeError):
            move(self.p, "k", "a", "c", 5)

    def test_silent_and_loud(self):
        snap = self.snapshot()
        for action in ["IGNORE", "FAIL,'storage'"]:
            for trigger in ["UPDATE ON depots WHEN OLD.name='c'", "INSERT ON moves"]:
                with self.subTest(trigger=trigger, action=action):
                    self.sql(f"CREATE TRIGGER x BEFORE {trigger} BEGIN SELECT RAISE({action}); END")
                    try:
                        self.assertIs(move(self.p, "k", "a", "c", 5), False)
                        self.assertEqual(action, "IGNORE")
                    except (RuntimeError, sqlite3.Error) as exc:
                        if action != "IGNORE":
                            self.assertIsInstance(exc, sqlite3.Error)
                    self.sql("DROP TRIGGER x")
                    self.assertEqual(self.snapshot(), snap)

    def test_parallel(self):
        b = Barrier(4, timeout=4)

        def call(key):
            b.wait()
            return move(self.p, key, "a", "c", 8)

        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(call, "xxyy"))
        self.assertIn(results, [[True, True, False, False], [False, False, True, True]])
        self.assertEqual(len(self.snapshot()[1]), 1)
        self.assertEqual(dict(self.snapshot()[0])["c"], 8)
