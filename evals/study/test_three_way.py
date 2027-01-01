import unittest
from itertools import product

import three_way as study
from backlog import lab
from comparison.challenges import challenge
from repairs import ROOT, control_files


class Comparison(unittest.TestCase):
    def test_depot_controls(self):
        fixed = lab.control("feed")
        self.assertEqual(lab.hidden("journey", fixed), "pass")
        model = (lab.suite_root(fixed) / "oracle.py").read_bytes()
        self.assertEqual(lab.run_suite(fixed, "oracle.py", model), "pass")
        for case in lab.DEPOT:
            self.assertEqual(lab.hidden(case, fixed), "pass")
            for label, files in [("starter", lab.starter(case)), *lab.variants(case)]:
                with self.subTest(case=case, fault=label):
                    self.assertEqual(lab.public(files), "pass")
                    self.assertEqual(lab.hidden(case, files), "fail")

    def test_boundary_probes(self):
        for case in study.CASES:
            with self.subTest(case=case):
                if case in lab.TICKETS:
                    fault, files = challenge(case, lab.control(case))
                    self.assertEqual(lab.public(files), "pass", fault)
                    self.assertEqual(lab.hidden(case, files), "fail", fault)
                else:
                    fault, files = challenge(case, control_files(case))
                    for file, expected in [("test_public.py", "pass"), ("hidden.py", "fail")]:
                        tests = (ROOT / "transfer" / case / file).read_bytes()
                        self.assertEqual(lab.run_suite(files, file, tests), expected, fault)

    def test_assignment_and_pairs(self):
        rows = study.read("trials")
        study.validate(rows)
        with self.assertRaises(ValueError):
            study.validate(rows[:-1])
        corrupt = [dict(row) for row in rows]
        corrupt[0]["full"] = str(1 - int(corrupt[0]["full"]))
        with self.assertRaises(ValueError):
            study.validate(corrupt)
        report = study.report()
        for base in study.ARMS[:-1]:
            for role, n in (("writer", 24), ("setup", 8)):
                self.assertEqual(report["vs"][base][role]["full"]["trials"], n)

    def test_cross_checks(self):
        trials = study.read("trials")
        writers = [r for r in trials if r["role"] == "writer"]
        gates = [r for r in trials if r["role"] == "setup"]
        expected = {
            (w["id"], g["id"]) for w, g in product(writers, gates) if w["case"] == g["case"]
        }
        self.assertEqual(len(expected), 216)
        pairs = study.read("cross")
        self.assertEqual(len(pairs), 216)
        self.assertEqual({(row["writer"], row["gate"]) for row in pairs}, expected)
        for source, group in [("extra", trials), ("probes", gates)]:
            data = study.read(source)
            self.assertEqual(len(group), len(data))
            self.assertEqual({r["id"] for r in group}, {r["id"] for r in data})
        builds = study.read("builds")
        self.assertEqual(len(builds), 9)
        self.assertEqual({(r["arm"], r["repeat"]) for r in builds}, set(product(study.ARMS, "123")))

    def test_replay_records(self):
        loops = study.read("loops")
        self.assertEqual(len(loops), 12)
        self.assertEqual(
            {(r["arm"], r["budgeted"], r["passing"]) for r in loops},
            set(product(study.ARMS, "01", "01")),
        )
        for r in loops:
            self.assertEqual(int(r["executions"]) + int(r["paused"]), int(r["requests"]))
            self.assertEqual(
                int(r["executions"]), 1 if r["arm"] == "hybrid" or r["budgeted"] == "1" else 10
            )

    def test_added_regression_discriminates(self):
        regression = (study.ROOT / "late_batch.py").read_bytes()
        control = lab.control("mirror")
        fault = dict(lab.variants("mirror"))["stale_conflict"]
        for source, expected in [(control, "pass"), (fault, "fail")]:
            self.assertEqual(lab.run_suite(source, "test_late_batch.py", regression), expected)
        replay = study.read("diagnostic")
        self.assertEqual({r["arm"] for r in replay}, set(study.ARMS))
        for r in replay:
            self.assertEqual(
                [r[k] for k in ("unpatched", "control", "mutant", "restored")],
                ["passed", "passed", "command-failed", "passed"],
            )

    def test_followup_is_separate(self):
        follow = study.read("followup")
        pairs = {
            (r["writer"], r["gate"])
            for r in study.read("cross")
            if r["arm"] == "hybrid" and r["case"] in ("mirror", "tariff")
        }
        self.assertEqual(len(follow), 18)
        self.assertEqual({(r["writer"], r["gate"]) for r in follow}, pairs)
        for row in follow:
            self.assertEqual((row["clean"], row["submitted"]), ("1", "passed"))
            expected = study.FAULTS if row["case"] == "tariff" else lab.FAULTS
            self.assertEqual(
                set(row["caught"].split()), {item[0] for item in expected[row["case"]]}
            )
