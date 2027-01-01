import csv
import unittest

import replication
from backlog import lab


class Replication(unittest.TestCase):
    def test_unknown_tasks_discriminate(self):
        fixed = lab.control("paths")
        self.assertEqual(lab.public(fixed), "pass")
        self.assertEqual(lab.hidden("journey", fixed), "pass")
        oracle = (lab.suite_root(fixed) / "oracle.py").read_bytes()
        self.assertEqual(lab.run_suite(fixed, "test_oracle.py", oracle), "pass")
        for case in lab.TOUR:
            with self.subTest(case=case):
                self.assertEqual(lab.hidden(case, fixed), "pass")
                for label, files in [("starter", lab.starter(case)), *lab.variants(case)]:
                    with self.subTest(fault=label):
                        self.assertEqual(lab.public(files), "pass")
                        self.assertEqual(lab.hidden(case, files), "fail")

    def test_previous_reference_fails_the_new_prefix_check(self):
        control = lab.control("labels")
        source = control["labels.py"]
        start = source.index(b"        pending = decoder.getstate()")
        stop = source.index(b'    decode(b"", True)', start)
        old = control | {"labels.py": source[:start] + source[stop:]}
        self.assertEqual(lab.public(old), "pass")
        self.assertEqual(lab.hidden("labels", old), "fail")

    def test_paired_roles_and_groups(self):
        report = replication.report()
        for role, count in (("writer", 36), ("setup", 12)):
            self.assertEqual(report[role + "_all"]["accepted"]["trials"], count)
            self.assertEqual(report[role + "_tour"]["accepted"]["trials"], count // 4)
            self.assertEqual(report[role + "_backlog"]["accepted"]["trials"], count // 2)

    def test_control_replay_and_exclusion(self):
        original = replication.report()
        corrected = replication.report("corrected")
        excluded = replication.report("exclude")
        for side in ("before", "after"):
            for role in ("writer", "setup"):
                key = role + "_all"
                self.assertEqual(corrected[key][side]["units"], original[key][side]["units"])
                self.assertEqual(corrected[key][side]["unscored"], 0)
                self.assertEqual(excluded[key][side]["n"], 33 if role == "writer" else 11)
        matrix = corrected["diagnostics"]["gate_replay"]
        self.assertEqual(len(matrix), 4)
        for cell in matrix.values():
            self.assertEqual(cell["pairs"], 36)
            self.assertEqual(
                cell["pairs"],
                sum(value for k, value in cell.items() if k not in ("pairs", "caught_all")),
            )

    def test_independent_probes_are_complete(self):
        def rows(name):
            with (replication.ROOT / name).open(newline="") as stream:
                return list(csv.DictReader(stream))

        writers = [r for r in replication.read_trials() if r["role"] == "writer"]
        gates = [r for r in replication.read_trials() if r["role"] == "setup"]
        pairs = rows("cross.csv")
        self.assertEqual(len(pairs), 144)
        self.assertEqual(
            {(p["writer"], p["gate"]) for p in pairs},
            {(w["id"], g["id"]) for w in writers for g in gates if w["case"] == g["case"]},
        )
        probes = rows("probes.csv")
        self.assertEqual(len(probes), 24)
        self.assertEqual({p["id"] for p in probes}, {g["id"] for g in gates})
        timings = rows("timing.csv")
        self.assertEqual(len(timings), 192)
        self.assertEqual(
            {(p["gate"], p["repeat"], p["broken"], p["startup"]) for p in timings},
            {
                (g["id"], rep, b, s)
                for g in gates
                if g["arm"] == "after"
                for rep in "1234"
                for b in "01"
                for s in "01"
            },
        )
        builds = rows("builds.csv")
        self.assertEqual(len(builds), 12)
        self.assertEqual(
            {(b["group"], b["arm"], b["repeat"]) for b in builds},
            {(w["group"], w["arm"], w["repeat"]) for w in writers if w["group"] != "anchor"},
        )
        replays = rows("assembly_replay.csv")
        self.assertEqual(len(replays), 6)
        self.assertEqual(
            {(r["arm"], r["repeat"], r["parser"]) for r in replays},
            {(r["arm"], r["repeat"], r["id"]) for r in writers if r["case"] == "labels"},
        )
        for name, case in [("oracle.csv", "tour"), ("prefix.csv", "labels")]:
            self.assertEqual(
                {p["id"] for p in rows(name)},
                {w["id"] for w in writers if case in (w["group"], w["case"])},
            )
