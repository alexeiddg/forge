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
