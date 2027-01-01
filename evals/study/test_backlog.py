import csv
import tempfile
import unittest
from pathlib import Path

from backlog import lab
from ratios import backlog_study


class Backlog(unittest.TestCase):
    def test_discriminates(self):
        fixed = lab.control()
        self.assertEqual(lab.public(fixed), "pass")
        self.assertEqual(lab.hidden("journey", fixed), "pass")
        self.assertEqual(lab.hidden("overlap", fixed), "pass")
        for case in ("submit", "lease"):
            self.assertEqual(lab.hidden("overlap", lab.starter(case)), "fail")
        for case in lab.FAULTS:
            with self.subTest(case=case):
                self.assertEqual(lab.hidden(case, fixed), "pass")
                for label, files in [("starter", lab.starter(case)), *lab.variants(case)]:
                    with self.subTest(fault=label):
                        self.assertEqual(lab.public(files), "pass")
                        self.assertEqual(lab.hidden(case, files), "fail")

    def test_staging_keeps_evidence_out(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for role in ("writer", "setup"):
                d = root / role
                lab.stage(d, "access", role)
                ticket = "TASK.md" if role == "writer" else "CONTRACT.md"
                self.assertEqual(
                    {p.name for p in d.iterdir()},
                    set(lab.control()) | {"PLAN.md", "test_public.py", ticket},
                )
                expected = lab.starter("access") if role == "writer" else lab.control()
                for file, data in expected.items():
                    self.assertEqual((d / file).read_bytes(), data)
                (d / "store.py").write_text("changed")
                with self.assertRaisesRegex(ValueError, "Protected"):
                    lab.grade("access", d)
        with self.assertRaises(ValueError):
            lab.integrated({})

    def test_all_sessions_and_replays_accounted_for(self):
        summary = backlog_study(1)
        self.assertEqual(summary["combined_accepted"]["trials"], 24)
        self.assertEqual(summary["backlog_full"]["trials"], 18)
        self.assertTrue(summary["backlog_accepted"]["quality_blocked"])

        def read(name):
            with (lab.ROOT / name).open(newline="") as f:
                return list(csv.DictReader(f))

        trials = read("trials.csv")
        expected = {
            (w["id"], g["id"])
            for w in trials
            if w["role"] == "writer"
            for g in trials
            if g["role"] == "setup" and g["case"] == w["case"]
        }
        pairs = read("paired_gates.csv")
        self.assertEqual({(p["writer"], p["gate"]) for p in pairs}, expected)
        self.assertEqual(len(pairs), 96)
        self.assertTrue(all(p["control"] == p["restored"] == "passed" for p in pairs))

        builds = read("integrated.csv")
        self.assertEqual(len(builds), 6)
        self.assertEqual(
            {(r["repeat"], r["arm"]) for r in builds},
            {(str(i), arm) for i in range(1, 4) for arm in ("before", "after")},
        )
        self.assertEqual([r["smoke"] for r in builds if r["arm"] == "before"], ["pass"] * 3)
        self.assertEqual(
            [r["smoke"] for r in builds if r["arm"] == "after"], ["pass", "pass", "error"]
        )
        mixes = read("mixes.csv")
        self.assertEqual(len(mixes), 162)
        self.assertEqual(sum(m["overlap"] == "error" for m in mixes), 27)
        self.assertTrue(all((m["overlap"] == "error") == (m["submit"] == "r56") for m in mixes))
        self.assertEqual(sum(int(x["observed"]) for x in read("discovery.csv")), 11)
        gates = read("build_gates.csv")
        self.assertEqual(len(gates), 84)
        self.assertEqual(sum(int(g["import_error"]) for g in gates), 12)

    def test_separate_repairs_can_pass_while_assembly_cannot_load(self):
        fixed = lab.control()
        # One owner renames a private helper while another starts importing it.
        access = fixed["access.py"].replace(b"identifier(", b"_valid(")
        submit = b"from access import identifier\n" + fixed["submit.py"]
        self.assertEqual(lab.public(fixed | {"access.py": access}), "pass")
        self.assertEqual(lab.public(fixed | {"submit.py": submit}), "pass")
        self.assertEqual(lab.public(fixed | {"access.py": access, "submit.py": submit}), "error")
