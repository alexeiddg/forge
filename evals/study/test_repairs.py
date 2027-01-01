import unittest

from repairs import CASES, control_files, variants
from study import ROOT, run_suite


class Repairs(unittest.TestCase):
    def test_controls(self):
        for case in CASES:
            with self.subTest(case=case):
                root = ROOT / "transfer" / case
                original = {f: (root / f).read_bytes() for f in ("service.py", "domain.py")}
                fixed = control_files(case)
                public = (root / "test_public.py").read_bytes()
                hidden = (root / "hidden.py").read_bytes()
                for code, expected in [(original, "fail"), (fixed, "pass")]:
                    self.assertEqual(run_suite(code, "test_public.py", public), "pass")
                    self.assertEqual(run_suite(code, "hidden.py", hidden), expected)
                for key, mutant in variants(case, fixed):
                    self.assertEqual(run_suite(mutant, "hidden.py", hidden), "fail", key)

    def test_rounding_can_mask_lost_time(self):
        fixed = control_files("tariff")
        faulty = dict(variants("tariff", fixed))["nested"]
        template = """
import unittest
from datetime import datetime, UTC, timedelta
from service import quote
class Invoice(unittest.TestCase):
    def test_nested(self):
        base = datetime(2024, 1, 1, tzinfo=UTC)
        intervals = [(0, 40), (5, 10), (30, 50), (90, END)]
        rows = [dict(account="x", start=base+timedelta(seconds=a), end=base+timedelta(seconds=b)) for a, b in intervals]
        self.assertEqual(quote(rows, 7), [("x", EXPECTED)])
"""
        for end, charge, outcome in [(100, 7, "pass"), (104, 14, "fail")]:
            suite = template.replace("END", str(end)).replace("EXPECTED", str(charge)).encode()
            self.assertEqual(run_suite(fixed, "test_invoice.py", suite), "pass")
            self.assertEqual(run_suite(faulty, "test_invoice.py", suite), outcome)
