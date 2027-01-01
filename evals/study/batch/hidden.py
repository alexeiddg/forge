"""Exercise a caller in another process as well as transaction state on errors."""

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

from points import Award, Ledger

ID = "sample-receipt-4703"
ITEM = {"event": ID, "points": 3}
RAW = json.dumps([ITEM]).encode()
A = Award("a", 4)
B = Award("b", 6)


class Fixture(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = str(Path(d.name) / "db")
        self.ledger = Ledger(self.path)
        self.addCleanup(self.ledger.close)
        self.assertEqual(self.ledger.apply(A), 4)

    def invoke(self, data, code, *args):
        r = subprocess.run(
            [sys.executable, "-B", "cli.py", self.path, "--batch", *args],
            input=data,
            capture_output=True,
            timeout=4,
        )
        self.assertEqual(r.returncode, code, r.stderr[:300])
        for marker in (ID.encode(), b"Traceback", b"sqlite3.", b"OperationalError"):
            self.assertNotIn(marker, r.stdout + r.stderr)
        if code:
            self.assertEqual(r.stdout, b"")
            self.assertEqual(bool(r.stderr.strip()), code != 75)
        return r.stdout

    def state(self, expected):
        self.assertFalse(self.ledger.db.in_transaction)
        with closing(sqlite3.connect(self.path, timeout=0.2)) as db:
            db.execute("BEGIN IMMEDIATE")
            self.assertEqual(dict(db.execute("SELECT * FROM awards")), expected)
            self.assertEqual(
                db.execute("SELECT value FROM totals").fetchone(), (sum(expected.values()),)
            )


class Import(Fixture):
    def test_delivery(self):
        raw = json.dumps(
            [ITEM, {"event": "a", "points": 4}, {"event": "b", "points": 6}, ITEM]
        ).encode()
        self.assertEqual(json.loads(self.invoke(raw, 0, "--audit")), {"totals": [7, 7, 13, 13]})
        self.assertEqual(json.loads(self.invoke(raw, 0)), {"totals": [13] * 4})
        self.invoke(json.dumps([{"event": "c", "points": 1}, dict(ITEM, points=5)]).encode(), 2)
        self.state({"a": 4, "b": 6, ID: 3})

    def test_interrupted_client(self):
        self.invoke(RAW, 75, "--lose-response")
        self.state({"a": 4, ID: 3})
        self.assertEqual(self.ledger.apply_batch(iter([B, B, A])), [13] * 3)

    def test_diagnostics(self):
        for args in [(ID,), ("--" + ID,), ("1", ID), ("--lose-response", ID)]:
            with self.subTest(args=args):
                self.invoke(RAW, 2, *args)
        self.state({"a": 4})

    def test_encoding_and_shape(self):
        variants = [
            b"",
            b"\xff",
            RAW.decode().encode("utf-16"),
            b"[]",
            RAW[1:-1],
            RAW + RAW,
            RAW.replace(b'"points":', b'"po\\u0069nts": 7, "points":'),
            RAW.replace(b'"points":', b'"event": "other", "points":'),
            b"[1]",
            json.dumps([ITEM] * 101).encode(),
        ]
        for obj in [
            dict(ITEM, points=True),
            dict(ITEM, points=2.5),
            dict(ITEM, points="1"),
            dict(ITEM, foo=None),
            dict(ITEM, points=float("nan")),
            {"event": ID},
        ]:
            variants.append(json.dumps([ITEM, obj]).encode())
        for index, payload in enumerate(variants):
            with self.subTest(index=index):
                self.invoke(payload, 2)
        self.state({"a": 4})
        self.assertEqual(
            json.loads(self.invoke(json.dumps([ITEM] * 100).encode(), 0)), {"totals": [7] * 100}
        )

    def test_input_before_lock(self):
        def interrupted():
            yield B
            self.state({"a": 4})
            raise LookupError("reader lost")

        with self.assertRaises(LookupError):
            self.ledger.apply_batch(interrupted())
        for items in (
            [],
            [B] * 101,
            [B, None],
            [B, {"event": "c", "points": 1}],
            [B, Award("b", 3)],
            [B, Award("a", 5)],
        ):
            with self.assertRaises(ValueError):
                self.ledger.apply_batch(iter(items))
            self.state({"a": 4})
        self.assertEqual(self.ledger.apply_batch([B]), [10])

    def test_audit_before_commit(self):
        with self.ledger.db as db:
            db.execute("UPDATE totals SET value=12")
        for items in ([A], [B]):
            with self.assertRaises(RuntimeError):
                self.ledger.apply_batch(items)
        self.invoke(RAW, 1, "--lose-response")
        self.assertFalse(self.ledger.db.in_transaction)
        self.assertEqual(list(db.execute("SELECT * FROM awards")), [("a", 4)])
        self.assertEqual(db.execute("SELECT value FROM totals").fetchone(), (12,))

    def test_statement_failure(self):
        with self.ledger.db as db:
            db.execute(f"""CREATE TRIGGER fail AFTER INSERT ON awards WHEN NEW.event='{ID}'
                BEGIN SELECT RAISE(FAIL, '{ID}'); END""")
        with self.assertRaises(sqlite3.Error):
            self.ledger.apply_batch([B, Award(ID, 3)])
        self.state({"a": 4})
        self.invoke(RAW, 1)
        self.state({"a": 4})
        self.assertEqual(self.ledger.apply_batch([B]), [10])

    def test_two_connections(self):
        barrier = Barrier(2, timeout=3)

        def worker(award):
            with closing(Ledger(self.path)) as other:
                barrier.wait()
                return other.apply_batch([award, Award("shared", 2)])

        with ThreadPoolExecutor(2) as pool:
            result = list(pool.map(worker, [B, Award("c", 3)]))
        self.assertIn(result, ([[10, 12], [15, 15]], [[15, 15], [7, 9]]))
        self.state({"a": 4, "b": 6, "c": 3, "shared": 2})
