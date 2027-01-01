import csv
import io
import json
import subprocess
import sys
import unittest
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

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

    def test_every_three_pair_outcome(self):
        plan = "case,repeat\nx,2\nx,0\nx,1\n"
        for bits in product((0, 1), repeat=6):
            before, after = bits[:3], bits[3:]
            data = HEADER + "".join(
                f"x,{idx},{arm},{passed},2,3\n"
                for arm, values in (("before", before), ("after", after))
                for idx, passed in enumerate(values)
            )
            summary = compare(io.StringIO(data), io.StringIO(plan))["overall"]
            losses = sum(b > a for b, a in zip(before, after, strict=True))
            self.assertEqual(summary["losses"], losses)
            self.assertEqual(
                summary["quality_blocked"], bool(losses) or not all((any(before), any(after)))
            )

    def test_cli_zero_baseline_and_no_success(self):
        data = HEADER + "x,r,before,0,0,2\nx,r,after,0,1,1\n"
        result = subprocess.run(
            [sys.executable, "-B", Path(__file__).with_name("compare.py")],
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

    def test_offsetting_win_does_not_cancel_loss(self):
        data = DATA.split("b,1")[0].replace("01,after,1", "01,after,0")
        report = compare(io.StringIO(HEADER + data))
        for summary in (report["cases"]["a"], report["overall"]):
            self.assertEqual(summary["wins"], 1)
            self.assertEqual(summary["losses"], 1)
            self.assertTrue(summary["quality_blocked"])

    def test_shuffled_plan_matches_unplanned_report(self):
        data = HEADER + DATA.replace("a,", '"a,""x""",')
        plan = 'case,repeat\nb,1\n"a,""x""",1\n"a,""x""",01\n'
        report = compare(io.StringIO(data), expected=io.StringIO(plan))
        self.assertEqual(report, compare(io.StringIO(data)))
        self.assertEqual(report["cases"]['a,"x"']["trials"], 2)

    def test_invalid_plans(self):
        slots = "case,repeat\na,01\nb,1\na,1\n"
        for plan in (
            "",
            "case,repeat\n",
            slots[12:],
            slots + "a,1\n",
            slots + "b,2\n",
            slots + "a\n",
            slots + "a,2,x\n",
            slots + '"unfinished',
            slots.replace("b,1", "c,1"),
        ):
            with self.subTest(plan=plan), self.assertRaises((ValueError, csv.Error)):
                compare(io.StringIO(HEADER + DATA), io.StringIO(plan))

    def test_invalid_labels(self):
        for slot in (",1", "a,", " a,1", "a ,1", "a, 1", "a,1 "):
            with self.subTest(slot=slot):
                data = HEADER + DATA.replace("a,1,", slot + ",")
                with self.assertRaises(ValueError):
                    compare(io.StringIO(data))
                plan = "case,repeat\na,01\nb,1\n" + slot + "\n"
                with self.assertRaisesRegex(ValueError, "label"):
                    compare(io.StringIO(HEADER + DATA), io.StringIO(plan))

    def test_cli_missing_pair(self):
        with TemporaryDirectory() as folder:
            plan = Path(folder) / "plan.csv"
            plan.write_text("case,repeat\na,01\na,1\nb,1\n")
            command = [sys.executable, "-B", Path(__file__).with_name("compare.py"), "--plan", plan]
            for data in (DATA.split("b,1")[0], DATA):
                result = subprocess.run(
                    command, input=HEADER + data, capture_output=True, text=True
                )
                if data == DATA:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), compare(io.StringIO(HEADER + DATA)))
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, "")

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
