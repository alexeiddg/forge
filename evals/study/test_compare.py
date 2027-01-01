import csv
import io
import json
import subprocess
import sys
import unittest

from compare import compare

HEADER = "case,repeat,arm,passed,cost,seconds\n"
DATA = """a,01,before,1,2,4
a,1,after,1,1,2
a,01,after,1,1,2
a,1,before,0,6,4
b,1,before,1,5,2
b,1,after,0,0,0
"""


class Comparison(unittest.TestCase):
    def test_failed_attempts_count_and_regression_survives_pooling(self):
        report = compare(io.StringIO(HEADER + DATA))
        a = report["cases"]["a"]
        self.assertEqual(
            a["change_pct"],
            dict(
                cost_per_attempt=-75,
                seconds_per_attempt=-50,
                cost_per_accepted=-87.5,
                seconds_per_accepted=-75,
            ),
        )
        self.assertFalse(a["quality_blocked"])
        self.assertIsNone(report["cases"]["b"]["change_pct"]["cost_per_accepted"])
        overall = report["overall"]
        self.assertEqual(overall["trials"], 3)
        self.assertEqual(overall["acceptance"], dict(before=2 / 3, after=2 / 3))
        self.assertEqual(overall["all_pass_case_rate"], dict(before=0.5, after=0.5))
        self.assertTrue(overall["quality_blocked"])
        self.assertEqual(
            [overall[k] for k in ("wins", "losses", "both_pass", "both_fail")], [1, 1, 1, 0]
        )

    def test_cli_zero_baseline_and_no_success(self):
        data = HEADER + "x,r,before,0,0,2\nx,r,after,0,1,1\n"
        result = subprocess.run(
            [sys.executable, "-B", __file__.replace("test_compare.py", "compare.py")],
            input=data,
            capture_output=True,
            text=True,
            check=True,
        )
        summary = json.loads(result.stdout)["overall"]
        self.assertTrue(summary["quality_blocked"])
        self.assertEqual(summary["both_fail"], 1)
        self.assertIsNone(summary["change_pct"]["cost_per_attempt"])
        self.assertEqual(summary["change_pct"]["seconds_per_attempt"], -50)

    def test_invalid_records(self):
        row = "a,01,before,1,2,4\n"
        for extra in [row, "\n", '"unfinished', "x,r,after,1,0,0\n", "a,r,after,1,1\n"]:
            with self.assertRaises((ValueError, csv.Error)):
                compare(io.StringIO(HEADER + DATA + extra))
        for bad in ["", HEADER, HEADER + row, DATA]:
            with self.assertRaises(ValueError):
                compare(io.StringIO(bad))
        for index, bad in enumerate([" ", "", "new", "true", "NaN", "-1"]):
            fields = row.strip().split(",")
            fields[index] = bad
            with self.assertRaises(ValueError):
                compare(io.StringIO(HEADER + DATA.replace(row, ",".join(fields) + "\n")))
