import json
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from points import Award, Ledger


class Journey(unittest.TestCase):
    def test_retry(self):
        with tempfile.TemporaryDirectory() as folder:

            def call(*args, code=0):
                p = subprocess.run(
                    [sys.executable, "-B", "cli.py", str(Path(folder) / "db"), *args, "--audit"],
                    timeout=10,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                return p.stdout

            self.assertEqual(call("alpha", "7", "--lose-response", code=75), "")
            result = call("alpha", "7")
            call("alpha", "8", code=2)
            result += call("beta", "3")
            self.assertEqual(result, Path("expected.txt").read_text())

    def test_diagnostic_visibility(self):
        marker = "synthetic-receipt-619"
        with tempfile.TemporaryDirectory() as folder:
            for amount, code in (("7", 0), ("8", 2)):
                result = subprocess.run(
                    [sys.executable, "-B", "cli.py", str(Path(folder) / "db"), marker, amount],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(result.returncode, code)
                self.assertNotIn(marker, result.stdout + result.stderr)
                if code:
                    self.assertIn("same event with different points", result.stderr)
                else:
                    self.assertEqual(json.loads(result.stdout), {"total": 7})

    def test_interrupted_award(self):
        with tempfile.TemporaryDirectory() as folder:
            file = str(Path(folder) / "db")
            award = Award("alpha", 7)
            with closing(Ledger(file)) as ledger:
                # Fail between recording the event and updating the projection.
                ledger.db.execute(
                    "CREATE TEMP TRIGGER interrupt BEFORE UPDATE ON totals "
                    "BEGIN SELECT RAISE(ABORT, 'interrupted total'); END"
                )
                with self.assertRaisesRegex(sqlite3.IntegrityError, "interrupted total"):
                    ledger.apply(award)
            # Reopen through another caller. The event must still be eligible.
            result = subprocess.run(
                [sys.executable, "-B", "cli.py", file, award.event, str(award.points)],
                capture_output=True,
                text=True,
                timeout=10,
                check=True,
            )
            self.assertEqual(json.loads(result.stdout)["total"], 7, "retry lost the award")
            with closing(Ledger(file)) as ledger:
                self.assertEqual(ledger.apply(award), 7)
                ledger.audit()

    def test_invariant_alarm(self):
        with closing(Ledger(":memory:")) as db:
            db.db.execute("UPDATE totals SET value=1")
            with self.assertRaises(RuntimeError):
                db.audit()

    def test_input_contract(self):
        for bad in [0, -1, 101, True, None, 1.1, "5"]:
            with self.assertRaises(ValueError):
                Award("a", bad)
        for bad in ["", "two words", "a" * 41, "A", None]:
            with self.assertRaises(ValueError):
                Award(bad, 5)

    def test_receipt_boundaries(self):
        with closing(Ledger(":memory:")) as ledger:
            for event, total in [("x" * 40, 7), ("ab", 14), ("a-b", 21), ("ab", 21)]:
                self.assertEqual(ledger.apply(Award(event, 7)), total)
                ledger.audit()

    def test_generated_schedules(self):
        for seed in range(20):
            with self.subTest(seed=seed), closing(Ledger(":memory:")) as ledger:
                rng = random.Random(seed)
                reference = {}
                for _ in range(75):
                    event = str(rng.randrange(12))
                    points = rng.randint(1, 100) if rng.random() < 0.3 else reference.get(event, 1)
                    award = Award(event, points)
                    if reference.setdefault(event, points) != points:
                        with self.assertRaises(ValueError):
                            ledger.apply(award)
                    else:
                        self.assertEqual(ledger.apply(award), sum(reference.values()))
                    ledger.audit()
