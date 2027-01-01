"""Exercise the installed phase workflow in disposable Git worktrees."""

import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent
SPEC = {
    "cap": 3,
    "tasks": {
        "T1": {"write": ["a"]},
        "T2": {"write": ["b"]},
        "T3": {"write": ["docs"], "after": ["T1", "T2"]},
    },
}
DRIVER = """import json,os
from pathlib import Path
values = [int(Path(name).read_text()) for name in ("a","b")]
cases = {} if 9 in values else {"within-limit":"passed" if sum(values)<=5 else "failed"}
if not Path("docs").exists():
    cases["extra"] = "passed"
Path(os.environ["FORGE_REPORT"]).write_text(json.dumps(cases))
"""


class Phase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.call("git", "init", "-q")
        self.call("git", "config", "user.name", "Test")
        self.call("git", "config", "user.email", "test@example.invalid")
        (self.root / "PLAN.md").write_text(
            "# Phase\n## T1 First value\n## T2 Second value\n## T3 Usage\n"
        )
        for name in ("a", "b"):
            (self.root / name).write_text("1")
        (self.root / "check.py").write_text(DRIVER)
        self.call(
            sys.executable,
            "-B",
            str(KIT / "bootstrap.py"),
            "--project",
            ".",
            "--host",
            "both",
            "--apply",
        )
        self.store = self.root / ".forge"
        (self.store / "gate.json").write_text(
            json.dumps(
                dict(
                    check="limit",
                    startup="load",
                    required=["within-limit"],
                    inputs=["a", "b", "check.py"],
                )
            )
        )
        (self.store / "checks.json").write_text(
            json.dumps(
                dict(
                    load=dict(
                        argv=[
                            sys.executable,
                            "-B",
                            "-c",
                            "from pathlib import Path; int(Path('a').read_text()); int(Path('b').read_text())",
                        ],
                        kind="static",
                        timeout=5,
                        cwd=".",
                        expect="Both values load",
                    ),
                    limit=dict(
                        argv=[sys.executable, "-B", "check.py"],
                        kind="behavior",
                        timeout=10,
                        cwd=".",
                        expect="Sum <= 5",
                    ),
                )
            )
        )
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "Base")

    def call(self, *args, data=None, blocked=None, root=None):
        p = subprocess.run(
            args,
            cwd=root or self.root,
            capture_output=True,
            text=True,
            input=json.dumps(data),
            timeout=30,
        )
        if blocked:
            self.assertNotEqual(p.returncode, 0, p.stdout)
            self.assertNotIn("Traceback", p.stderr)
            self.assertIn(blocked, p.stderr)
        else:
            self.assertEqual(p.returncode, 0, p.stderr + p.stdout)
        return p.stdout

    def phase(self, *args, **opts):
        text = self.call(sys.executable, "-B", ".forge/orchestration.py", *args, **opts)
        return json.loads(text) if text else None

    def test_dependency_on_concurrent_owner_requires_new_plan(self):
        state = self.start()
        self.assertEqual(state["packets"]["T1"]["concurrent_writes"], {"T2": ["b"]})
        args = ("collect", state["wave"], "--stopped")
        self.phase(*args, "--depends-on", "T1", "../b", blocked="relative project path")
        self.phase(*args, "--depends-on", "T1", "b", blocked="Replan before collecting")
        self.phase(*args, blocked="Stale wave")
        self.assertEqual(self.phase("status")["stage"], "stale")

    def test_combined_startup_required_before_parallel_dispatch(self):
        policy = self.store / "gate.json"
        data = json.loads(policy.read_text())
        del data["startup"]
        policy.write_text(json.dumps(data))
        self.call("git", "commit", "-qam", "No startup")
        self.assertIn("startup", self.phase("preview", data=SPEC)["blocker"])

    def test_collect_retains_new_regression_and_rejects_missing_case(self):
        state = self.start()
        for packet in state["packets"].values():
            (Path(packet["path"]) / packet["write"][0]).write_text("2")
        result = self.phase(
            "collect",
            state["wave"],
            "--stopped",
            "--depends-on",
            "T2",
            "lib/api",
            "--require-case",
            "T1",
            "new_regression",
        )
        self.phase("verify", result["candidate"], "--execute", blocked="gate failed")
        self.assertIn("new_regression", self.phase("status", "--full")["task_cases"]["T1"])

    def start(self):
        preview = self.phase("preview", data=SPEC)
        return self.phase("start", preview["preview"], data=SPEC)

    def edit(self, state, a, b):
        for task, name, value in [("T1", "a", a), ("T2", "b", b)]:
            (Path(state["packets"][task]["path"]) / name).write_text(str(value))
        return self.phase("collect", state["wave"], "--stopped")["candidate"]

    def response(self, sha, tasks):
        return dict(candidate=sha, tasks=tasks, review_id=self.phase("brief", sha)["review_id"])

    def accept(self, sha, findings, blocked=None):
        tasks = {task: dict(verdict="PASS", evidence=note) for task, note in findings.items()}
        self.phase(
            "review",
            sha,
            "--reviewer",
            "fixture-" + sha,
            data=(
                self.response(sha, tasks)
                if blocked in (None, "per task")
                else dict(candidate=sha, tasks=tasks)
            ),
            blocked=blocked,
        )
        if not blocked:
            return self.phase("accept", sha)

    def verdict(self, sha, reviewer, tasks, expected):
        run = subprocess.run(
            [
                sys.executable,
                "-B",
                ".forge/orchestration.py",
                "review",
                sha,
                "--reviewer",
                reviewer,
            ],
            cwd=self.root,
            input=json.dumps(self.response(sha, tasks)),
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
        return json.loads(run.stdout)

    def test_single_task_repair_needs_regression_and_fresh_review(self):
        example = KIT / "examples/retries"
        for source in example.iterdir():
            if source.is_file():
                shutil.copyfile(source, self.root / source.name)
        for name in ("gate.json", "checks.json", "verify.md"):
            shutil.copyfile(example / name, self.store / name)
        with (self.root / "PLAN.md").open("a") as plan:
            plan.write("\n## T1 Preserve all 40 characters of each distinct receipt ID.\n")
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "Synthetic receipt task")
        case = "test_points.Journey.test_distinct_receipts"
        state = self.launch(dict(cap=2, tasks={"T1": {"write": ["cli.py", "test_points.py"]}}))
        original = (example / "cli.py").read_text()
        faulty = original.replace("Award(args.event,", "Award(args.event[:39],")
        (Path(state["packets"]["T1"]["path"]) / "cli.py").write_text(faulty)
        old = self.phase("collect", state["wave"], "--stopped")["candidate"]
        self.phase("brief", old, blocked="gate first")
        initial = self.phase("verify", old, "--execute")
        self.assertNotIn(case, initial["evidence"]["cases"])
        brief = self.phase("brief", old)
        self.assertEqual(brief["candidate"], old)
        self.assertEqual(brief["base"], state["origin"])
        self.assertTrue(brief["final"])
        self.assertNotIn("quality", brief["tasks"]["T1"]["context"])
        self.assertEqual(
            dict(brief["tasks"]["T1"]["context"], quality=brief["quality"]),
            state["packets"]["T1"]["context"],
        )
        self.assertNotIn("packets", brief)
        self.assertNotIn("evidence", brief)
        self.phase("accept", old, blocked="independent review")
        defect = dict(verdict="REVISE", evidence="Two receipts can collapse into one", cases=[case])
        decision = self.verdict(old, "first", {"T1": defect}, 1)
        self.assertEqual(decision["stage"], "revise")
        self.phase("accept", old, blocked="requires repair")
        self.phase("verify", old, "--execute", blocked="requires repair")
        self.accept(old, {"T1": "overrule"}, "requires repair")
        retry = self.phase("retry", state["wave"], "--stopped")
        packet = retry["packets"]["T1"]
        self.assertEqual(packet["cases"], [case])
        self.assertEqual(packet["repair"]["candidate"], old)
        path = Path(packet["path"])
        (path / "cli.py").write_text(faulty)
        self.phase("collect", retry["wave"], "--stopped", blocked="Unchanged rejected tree")
        regression = """    def test_distinct_receipts(self):
        with tempfile.TemporaryDirectory() as folder:
            def total(suffix):
                receipt = "r" * 39 + suffix
                raw = subprocess.check_output(
                    [sys.executable, "-B", "cli.py", str(Path(folder) / "db"), receipt, "7"],
                    timeout=10,
                )
                return json.loads(raw)["total"]
            self.assertEqual([total("a"), total("a"), total("b")], [7, 7, 14])

"""
        tests = path / "test_points.py"
        tests.write_text(
            tests.read_text().replace("    def test_retry(", regression + "    def test_retry(")
        )
        red = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", case],
            cwd=path,
            timeout=15,
            text=True,
            capture_output=True,
        )
        self.assertEqual(red.returncode, 1, red.stderr)
        self.assertIn("[7, 7, 7] != [7, 7, 14]", red.stderr)
        (path / "cli.py").write_text(original)
        new = self.phase("collect", retry["wave"], "--stopped")["candidate"]
        self.phase("retry", retry["wave"], "--stopped", blocked="Repair limit")
        checked = self.phase("verify", new, "--execute")
        self.assertIn(case, checked["evidence"]["cases"])
        self.assertNotIn("repair", self.phase("brief", new)["tasks"]["T1"])
        self.phase("accept", new, blocked="independent review")
        passed = {"T1": dict(verdict="PASS", evidence="Totals 7, 7, 14 for receipts A, A, B")}
        self.phase(
            "review",
            new,
            "--reviewer",
            "second",
            data=dict(candidate=old, tasks=passed),
            blocked="exact current",
        )
        self.phase(
            "review",
            new,
            "--reviewer",
            "first",
            data=self.response(new, passed),
            blocked="fresh",
        )
        self.assertEqual(
            self.phase("brief", new)["repairs"]["T1"], dict(candidate=old, cases=[case])
        )
        for incomplete in [
            None,
            {},
            {case: dict(before="7", after="14")},
            {case: dict(before=" ", after="14", neighbor="7")},
        ]:
            if incomplete is not None:
                passed["T1"]["regressions"] = incomplete
            self.phase(
                "review",
                new,
                "--reviewer",
                "second",
                data=self.response(new, passed),
                blocked="Blocked:",
            )
        passed["T1"]["regressions"] = {
            case: dict(
                before="B left total at 7",
                after="B raised total to 14",
                neighbor="Retry A still gives 7",
            )
        }
        self.assertEqual(self.verdict(new, "second", passed, 0)["stage"], "approved")
        self.phase("accept", old, blocked="current candidate")
        self.assertEqual(self.phase("accept", new)["stage"], "complete")

    def test_mixed_blocker_cannot_be_overridden_or_retried(self):
        state = self.start()
        sha = self.edit(state, 2, 3)
        self.phase("verify", sha, "--execute")
        ok = dict(verdict="PASS", evidence="Observed")
        for bad in [
            "BLOCKED: do not accept",
            dict(ok, verdict="YES"),
            dict(ok, evidence=" "),
            dict(ok, verdict="REVISE", cases=[]),
            dict(ok, cases=["extra"]),
        ]:
            self.phase(
                "review",
                sha,
                "--reviewer",
                "one",
                data=self.response(sha, {"T1": ok, "T2": bad}),
                blocked="Blocked:",
            )
        self.phase(
            "accept",
            sha,
            "--reviewer",
            "old",
            data={"T1": "yes", "T2": "BLOCKED"},
            blocked="unrecognized",
        )
        tasks = {"T1": ok, "T2": dict(verdict="BLOCKED", evidence="Decision missing")}
        self.assertEqual(self.verdict(sha, "one", tasks, 2)["stage"], "blocked")
        self.phase("accept", sha, blocked="Review blocked")
        self.phase("verify", sha, "--execute", blocked="Review blocked")
        self.phase("retry", state["wave"], "--stopped", blocked="Review blocked")
        self.accept(sha, {"T1": "ok", "T2": "ok"}, "Review blocked")
        self.assertEqual(self.phase("status")["counts"]["accepted"], 0)
        self.phase("abort", state["run"], "--stopped")

    def test_missing_reviewer_case_cannot_disappear_during_retry(self):
        state = self.start()
        sha = self.edit(state, 2, 2)
        self.phase("verify", sha, "--execute")
        tasks = {
            "T1": dict(verdict="PASS", evidence="Observed"),
            "T2": dict(verdict="REVISE", evidence="Check outage", cases=["absent"]),
        }
        self.verdict(sha, "one", tasks, 1)
        retry = self.phase("retry", state["wave"], "--stopped")
        self.assertNotIn("repair", retry["packets"]["T1"])
        updated = self.edit(retry, 2, 3)
        self.phase("verify", updated, "--execute", blocked="gate failed")
        self.phase("accept", updated, blocked="independent review")
        self.assertEqual(self.phase("status")["counts"]["accepted"], 0)

    def test_pilot_records_only_lead_outcomes_and_scopes_each_verdict(self):
        def pilot(*args):
            return json.loads(self.call(sys.executable, "-B", ".forge/forge.py", *args))

        pilot("evaluate", "--enable")
        state = self.start()
        sha = self.edit(state, 2, 2)
        self.phase("verify", sha, "--execute")
        self.verdict(
            sha,
            "private-label",
            {
                "T1": dict(verdict="PASS", evidence="private-notes"),
                "T2": dict(verdict="REVISE", evidence="private-observation", cases=["extra"]),
            },
            1,
        )
        retry = self.phase("retry", state["wave"], "--stopped")
        new = self.edit(retry, 2, 3)
        checked = self.phase("verify", new, "--execute")
        self.assertFalse((Path(checked["review"]) / ".forge/local/evaluation").exists())
        self.verdict(
            new,
            "second",
            {
                "T1": dict(verdict="PASS", evidence="private-notes"),
                "T2": dict(
                    verdict="PASS",
                    evidence="private-observation",
                    regressions={"extra": dict(before="old", after="new", neighbor="valid")},
                ),
            },
            0,
        )
        self.phase("accept", new)
        report = pilot("evaluate", "--task", "T1")
        self.assertEqual(report["accepted_task_instances"], 1)
        self.assertEqual(report["verdicts"], {"PASS": 2})
        groups = pilot("compare", "mode")["groups"]
        self.assertEqual(groups["parallel"]["accepted_task_instances"], 2)
        self.assertEqual(
            groups["parallel"]["events"], dict(assigned=1, retry=1, accepted=1, review=2, gate=2)
        )
        self.assertEqual(groups["parallel"]["verdicts"], {"PASS": 3, "REVISE": 1})
        self.assertEqual(groups["reviewed"]["events"], {"assigned": 1})
        log = (self.store / "local/evaluation/sessions.jsonl").read_text()
        self.assertNotIn("private-", log)
        self.assertNotIn("extra", log)
        self.assertNotIn(sha, log)
        self.assertEqual(self.call("git", "status", "--porcelain"), "")

    def limited(self, **overrides):
        checks = self.store / "checks.json"
        rows = json.loads(checks.read_text())
        rows["focused"] = dict(rows["limit"], argv=[sys.executable, "-B", "fast.py"])
        checks.write_text(json.dumps(rows))
        (self.root / "fast.py").write_text("""import os
from pathlib import Path
Path(os.environ["FORGE_REPORT"]).write_text('{"extra":"passed"}')
""")
        (self.root / "check.py").write_text(
            'from pathlib import Path\nPath(".forge/local/full-ran").touch()\n' + DRIVER
        )
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "Configure focused checks")
        limits = dict(
            finding="total", bar="Sum never exceeds five", minutes=40, agents=4, focus="focused"
        )
        limits.update(overrides)
        return dict(cap=2, budget=limits, tasks=dict(T1=dict(write=["a"], cases=["extra"])))

    def single_edit(self, state, value):
        (Path(state["packets"]["T1"]["path"]) / "a").write_text(str(value))
        return self.phase("collect", state["wave"], "--stopped")["candidate"]

    def test_focused_rejection_skips_full_gate_until_repair(self):
        state = self.launch(self.limited(agents=2))
        sha = self.single_edit(state, 2)
        self.phase("focus", sha, "--execute", blocked="Report host")
        self.phase("meter", state["run"], "--agents", "0")
        self.phase("verify", sha, "--execute", blocked="Run focus")
        path = Path(self.phase("focus", sha, "--execute")["review"])
        brief = self.phase("brief", sha)
        self.assertTrue(brief["full_gate_pending"])
        self.assertIn("PASS and BLOCKED have only", brief["format"])
        self.assertNotIn("regressions", brief["format"])
        self.assertIn(".forge/local/focus.json", brief["instructions"])
        revise = {"T1": dict(verdict="REVISE", evidence="Missing\nexample", cases=["extra"])}
        preview = self.phase(
            "review", sha, "--reviewer", "first", "--check-only", data=self.response(sha, revise)
        )
        self.assertFalse(preview["recorded"])
        self.assertEqual(self.phase("status")["stage"], "screened")
        result = self.verdict(sha, "first", revise, 1)
        self.assertEqual(result["decision"]["tasks"]["T1"]["evidence"], "Missing example")
        self.assertFalse((path / ".forge/local/full-ran").exists())
        self.phase("retry", state["wave"], "--stopped", blocked="Report host")
        self.phase("meter", state["run"], "--agents", "1")
        retry = self.phase("retry", state["wave"], "--stopped")
        self.assertEqual((Path(retry["packets"]["T1"]["path"]) / "a").read_text(), "2")
        new = self.single_edit(retry, 3)
        self.phase("meter", state["run"], "--agents", "1")
        final = self.phase("focus", new, "--execute")
        self.assertIn("regressions", self.phase("brief", new)["format"])
        row = dict(
            verdict="PASS",
            evidence="Observation",
            regressions={"extra": dict(before="old", after="new", neighbor="valid")},
        )
        self.assertEqual(self.verdict(new, "second", {"T1": row}, 0)["stage"], "reviewed")
        self.phase("accept", new, blocked="independent review")
        self.phase("verify", new, "--execute", blocked="Report host")
        self.phase("meter", state["run"], "--agents", "2")
        self.phase(
            "retry",
            retry["wave"],
            "--stopped",
            "--require-case",
            "T1",
            "late",
            blocked="Budget pause",
        )
        full = self.phase("verify", new, "--execute")
        self.assertTrue((Path(final["review"]) / ".forge/local/full-ran").exists())
        self.assertEqual(full["stage"], "approved")
        self.assertEqual(full["evidence"]["cases"], ["extra", "within-limit"])
        self.assertEqual(self.phase("accept", new)["stage"], "complete")

    def test_late_case_retires_provisional_pass_and_still_requires_evidence(self):
        state = self.launch(self.limited())
        old = self.single_edit(state, 2)
        self.phase("meter", state["run"], "--agents", "1")
        self.phase("focus", old, "--execute")
        args = ("retry", state["wave"], "--stopped")
        self.phase(*args, blocked="new case")
        vote = self.response(old, {"T1": dict(verdict="PASS", evidence="Old scope")})
        self.phase("review", old, "--reviewer", "first", data=vote)
        self.phase("meter", state["run"], "--agents", "2")
        self.phase(*args, "--require-case", "T1", "extra", blocked="new case")
        retry = self.phase(*args, "--require-case", "T1", "added")
        self.assertEqual(retry["packets"]["T1"]["restored_from"], old)
        self.assertEqual(retry["packets"]["T1"]["cases"], ["extra", "added"])
        self.phase("accept", old, blocked="current candidate")
        new = self.single_edit(retry, 3)
        self.phase("meter", state["run"], "--agents", "2")
        self.phase("focus", new, "--execute", blocked="gate failed")
        self.phase("retry", retry["wave"], "--stopped", blocked="Repair limit")
        self.assertFalse((self.store / "local/full-ran").exists())

    def test_focused_pass_never_overrides_full_failure_or_scope(self):
        state = self.launch(self.limited())
        sha = self.single_edit(state, 8)
        self.phase("meter", state["run"], "--agents", "1")
        self.phase("focus", sha, "--execute")
        self.verdict(sha, "one", {"T1": dict(verdict="PASS", evidence="Subset passed")}, 0)
        self.phase("meter", state["run"], "--agents", "2")
        self.phase("verify", sha, "--execute", blocked="gate failed")
        self.phase("accept", sha, blocked="independent review")
        self.phase("focus", sha, "--execute", blocked="Repeated execution")
        retry = self.phase("retry", state["wave"], "--stopped")
        (Path(retry["packets"]["T1"]["path"]) / "b").write_text("2")
        self.phase("collect", retry["wave"], "--stopped", blocked="Outside ownership")

    def test_bounded_without_subset_keeps_full_gate_first(self):
        spec = self.limited()
        spec["budget"].pop("focus")
        state = self.launch(spec)
        sha = self.single_edit(state, 2)
        self.phase("meter", state["run"], "--agents", "0")
        self.phase("brief", sha, blocked="Run the gate first")
        full = self.phase("verify", sha, "--execute")
        self.assertEqual(full["stage"], "verified")
        self.phase("verify", sha, "--execute", blocked="Repeated execution")
        self.assertFalse(self.phase("brief", sha)["full_gate_pending"])
        self.verdict(sha, "one", {"T1": dict(verdict="PASS", evidence="Observed")}, 0)
        self.phase("accept", sha)
        self.assertEqual(self.phase("status")["last_accepted"], sha)

    def test_budget_reserve_cannot_authorize_more_than_cap(self):
        state = self.launch(self.limited(usd=10))
        sha = self.single_edit(state, 2)
        args = ("meter", state["run"])
        self.phase(*args, "--agents", "0", "--usd", "8")
        self.phase(*args, "--reserve", "decision-1")
        self.phase("focus", sha, "--execute")
        self.verdict(sha, "one", {"T1": dict(verdict="PASS", evidence="Observed")}, 0)
        self.phase(*args, "--agents", "1", "--usd", "10")
        self.phase("verify", sha, "--execute", blocked="Budget pause")
        self.phase(*args, "--reserve", "decision-2", blocked="first pause")
        self.phase("abort", state["run"], "--stopped")

    def test_existing_commit_and_new_work_share_review_and_one_gate(self):
        spec = self.limited()
        prior = self.call("git", "rev-parse", "HEAD").strip()
        spec["budget"]["review_base"] = prior
        spec["cap"] = 3
        spec["tasks"]["T2"] = dict(write=["b"], cases=["extra"])
        (self.root / "a").write_text("2")
        self.call("git", "commit", "-qam", "Already implemented")
        state = self.launch(spec)
        self.assertEqual(state["packets"]["T1"]["existing_changes"], ["a"])
        self.assertEqual(state["packets"]["T2"]["existing_changes"], [])
        self.phase("collect", state["wave"], "--stopped", blocked="No edits")
        (Path(state["packets"]["T2"]["path"]) / "b").write_text("3")
        sha = self.phase("collect", state["wave"], "--stopped")["candidate"]
        self.phase("meter", state["run"], "--agents", "1")
        self.phase("focus", sha, "--execute")
        brief = self.phase("brief", sha)
        self.assertEqual(brief["origin"], prior)
        self.assertEqual(brief["base"], state["base"])
        self.phase("verify", sha, "--execute", "--overlap", "stale", blocked="current focused")
        self.phase("meter", state["run"], "--agents", "2")
        full = self.phase("verify", sha, "--execute", "--overlap", brief["review_id"])
        self.assertEqual(full["stage"], "verified")
        self.phase("accept", sha, blocked="independent review")
        verdict = dict(
            candidate=sha,
            review_id=brief["review_id"],
            tasks={k: dict(verdict="PASS", evidence="Checked both effects") for k in ("T1", "T2")},
        )
        self.phase("review", sha, "--reviewer", "independent", data=verdict)
        self.assertEqual(self.phase("accept", sha)["last_accepted"], sha)

    def test_existing_work_review_keeps_head_and_repairs_only_the_gap(self):
        spec = self.limited()
        spec["budget"]["review_base"] = "HEAD"
        preview = self.phase("preview", data=spec)
        self.assertIn("full commit ID", preview["blocker"])
        spec["budget"]["review_base"] = self.call("git", "rev-parse", "HEAD").strip()
        (self.root / "a").write_text("2")
        self.call("git", "commit", "-qam", "Existing behavior")
        state = self.launch(spec)
        sha = self.phase("collect", state["wave"], "--stopped")["candidate"]
        self.assertEqual(sha, state["base"])
        self.phase("meter", state["run"], "--agents", "0")
        self.phase("focus", sha, "--execute")
        review = self.phase("brief", sha)["review_id"]
        self.phase("verify", sha, "--execute", "--overlap", review)
        self.verdict(sha, "one", {"T1": dict(verdict="REVISE", evidence="Gap", cases=["extra"])}, 1)
        self.phase("meter", state["run"], "--agents", "1")
        repair = self.phase("retry", state["wave"], "--stopped")
        self.phase("collect", repair["wave"], "--stopped", blocked="Unchanged rejected")
        self.assertNotEqual(self.single_edit(repair, 3), sha)

    def test_new_finding_during_overlapping_gate_retires_inflight_review(self):
        spec = self.limited()
        spec.update(cap=3, peer=True)
        spec["tasks"]["T2"] = dict(write=["b"], cases=["extra"])
        (self.root / "check.py").write_text(
            """import time
from pathlib import Path
Path(".forge/local/started").touch()
while not Path(".forge/local/resume").exists():
    time.sleep(.02)
"""
            + DRIVER
        )
        self.call("git", "commit", "-qam", "Hold full check")
        state = self.launch(spec)
        sha = self.edit(state, 2, 2)
        self.phase("meter", state["run"], "--agents", "1")
        path = Path(self.phase("focus", sha, "--execute")["review"])
        response = self.response(
            sha, {k: dict(verdict="PASS", evidence="Checked") for k in ("T1", "T2")}
        )
        args = [
            sys.executable,
            "-B",
            ".forge/orchestration.py",
            "verify",
            sha,
            "--execute",
            "--overlap",
            response["review_id"],
        ]
        with subprocess.Popen(
            args, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        ) as proc:
            try:
                deadline = time.monotonic() + 8
                while not (path / ".forge/local/started").exists():
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(0.02)
                self.phase(
                    "review", sha, "--reviewer", "one", data=response, blocked="current candidate"
                )
                event = dict(type="finding", to=["T2"], summary="Check rounding", evidence="a:1")
                self.phase("signal", state["wave"], "T1", data=event)
            finally:
                (path / ".forge/local/resume").touch()
                _, err = proc.communicate(timeout=15)
        self.assertEqual(proc.returncode, 0, err)
        self.phase("review", sha, "--reviewer", "one", data=response, blocked="stale review ID")
        self.phase("accept", sha, blocked="independent review")

    def test_overlapping_failure_cannot_accept_early_pass(self):
        state = self.launch(self.limited())
        sha = self.single_edit(state, 8)
        self.phase("meter", state["run"], "--agents", "0")
        self.phase("focus", sha, "--execute")
        verdict = self.response(sha, {"T1": dict(verdict="PASS", evidence="Looks fine")})
        self.phase(
            "verify", sha, "--execute", "--overlap", verdict["review_id"], blocked="gate failed"
        )
        self.phase("review", sha, "--reviewer", "one", data=verdict, blocked="Run the gate first")
        self.phase("accept", sha, blocked="independent review")

    def test_changed_focus_cannot_approve_or_reuse_review(self):
        state = self.launch(self.limited())
        sha = self.single_edit(state, 2)
        self.phase("meter", state["run"], "--agents", "0")
        path = Path(self.phase("focus", sha, "--execute")["review"])
        self.verdict(sha, "one", {"T1": dict(verdict="PASS", evidence="Observed")}, 0)
        self.phase("meter", state["run"], "--agents", "1")
        (path / ".forge/local/focus.json").write_text("{}")
        self.phase("verify", sha, "--execute", blocked="Focus evidence changed")
        self.phase("accept", sha, blocked="independent review")
        self.assertFalse((path / ".forge/local/full-ran").exists())

    def test_budget_pauses_for_host_counter_and_target_drift(self):
        spec = self.limited(usd=10, tokens=10000, target="refs/heads/landing")
        self.call("git", "branch", "landing")
        state = self.launch(spec)
        sha = self.single_edit(state, 2)
        args = ("meter", state["run"])
        metered = self.phase(*args, "--agents", "1", "--usd", "7", "--tokens", "5300")
        self.assertEqual(metered["meter"]["pause"], ["usd"])
        self.phase("focus", sha, "--execute", blocked="Budget pause")
        self.phase(*args, "--usd", "1", blocked="nondecreasing")
        self.phase(*args, "--reserve", "approved-1")
        self.phase("focus", sha, "--execute")
        self.call("git", "branch", "-f", "landing", sha)
        self.phase("brief", sha, blocked="Target moved")
        self.phase("abort", state["run"], "--stopped")

    def test_tripwire_stops_on_first_rejection_and_tracks_renamed_task(self):
        spec = self.limited(tripwire=True)
        state = self.launch(spec)
        sha = self.single_edit(state, 2)
        self.phase("meter", state["run"], "--agents", "0")
        self.phase("focus", sha, "--execute")
        row = dict(verdict="REVISE", evidence="Cannot establish universal claim", cases=["extra"])
        result = self.verdict(sha, "first", {"T1": row}, 2)
        self.assertEqual(result["stage"], "blocked")
        self.phase("retry", state["wave"], "--stopped", blocked="Review blocked")
        self.phase("abort", state["run"], "--stopped")
        spec["tasks"]["T2"] = spec["tasks"].pop("T1")
        preview = self.phase("preview", data=spec)["preview"]
        self.phase("start", preview, data=spec, blocked="Finding already attempted")
        renamed = dict(spec, budget=dict(spec["budget"], finding="alias", tripwire=False))
        unbounded = dict(cap=2, tasks={"T2": {"write": ["b", "a"]}})
        for other in (renamed, unbounded):
            token = self.phase("preview", data=other)["preview"]
            self.phase("start", token, data=other, blocked="Stopped tripwire total")
        unrelated = self.launch(dict(cap=2, tasks={"T2": {"write": ["b"]}}))
        self.phase("abort", unrelated["run"], "--stopped")
        restart = self.phase("start", preview, "--decision-ref", "decision-2", data=spec)
        self.phase("abort", restart["run"], "--stopped")
        self.phase("start", token, data=unbounded, blocked="Stopped tripwire total")
        self.phase(
            "start",
            preview,
            "--decision-ref",
            "decision-2",
            data=spec,
            blocked="Finding already attempted",
        )
        approved = self.phase("start", preview, "--decision-ref", "decision-3", data=spec)
        (Path(approved["packets"]["T2"]["path"]) / "a").write_text("3")
        candidate = self.phase("collect", approved["wave"], "--stopped")["candidate"]
        self.phase("meter", approved["run"], "--agents", "1")
        self.phase("focus", candidate, "--execute")
        self.verdict(candidate, "fresh", {"T2": dict(verdict="PASS", evidence="Observed")}, 0)
        self.phase("meter", approved["run"], "--agents", "2")
        self.phase("verify", candidate, "--execute")
        self.phase("accept", candidate)
        self.phase("start", token, data=unbounded)

    def test_bounded_preview_catches_misconfiguration_and_long_plan(self):
        spec = self.limited()
        self.phase("preview", data=dict(SPEC, budget=spec["budget"]), blocked="one wave")
        spec["budget"].pop("focus")
        (self.store / "gate.json").write_text("{}")
        self.call("git", "commit", "-qam", "Wrong policy")
        self.phase("preview", data=spec, blocked="required case IDs")
        self.assertFalse((self.store / "local").exists())

    def test_late_peer_event_disarms_approval(self):
        state = self.launch({**SPEC, "peer": True})
        sha = self.edit(state, 2, 3)
        self.phase("verify", sha, "--execute")
        tasks = {k: dict(verdict="PASS", evidence="Observed") for k in ("T1", "T2")}
        args = ("review", sha, "--reviewer", "one")
        stale = self.response(sha, tasks)
        finding = dict(type="finding", to=["T2"], summary="New concern", evidence="a:1")
        self.peer(state, "T1", "signal", finding)
        self.phase(*args, data=stale, blocked="stale review ID")
        brief = self.phase("brief", sha)
        self.assertEqual(brief["untrusted_findings"], [dict(to=["T2"], source="a:1")])
        self.assertNotIn("New concern", json.dumps(brief))
        self.assertIn("quality", brief)
        self.assertTrue(all("quality" not in t["context"] for t in brief["tasks"].values()))
        valid = dict(stale, review_id=brief["review_id"])
        self.phase(*args, data=valid)
        self.peer(state, "T1", "signal", finding)
        self.assertEqual(self.phase("status")["stage"], "approved")
        self.peer(state, "T1", "signal", dict(finding, evidence="a:2"))
        self.phase("accept", sha, blocked="independent review")
        self.phase(*args, data=valid, blocked="stale review ID")
        self.verdict(sha, "two", tasks, 0)
        self.peer(state, "T1", "signal", dict(finding, type="blocked"))
        self.phase("accept", sha, blocked="Stale wave")

    def test_unbudgeted_loop_stops_on_failure_and_after_one_repair(self):
        state = self.start()
        sha = self.edit(state, 3, 3)
        args = ("verify", sha, "--execute")
        self.phase(*args, blocked="gate failed")
        self.assertIn("paused", self.phase("status")["next"])
        self.phase(*args, blocked="Repeated execution")
        self.phase(*args, "--decision-ref", "inspect-1", blocked="gate failed")
        self.phase(*args, "--decision-ref", "inspect-1", blocked="Repeated execution")
        retry = self.phase("retry", state["wave"], "--stopped")
        new = self.edit(retry, 4, 3)
        self.phase("verify", new, "--execute", blocked="gate failed")
        self.phase("verify", new, "--execute", blocked="Repeated execution")
        self.phase("retry", retry["wave"], "--stopped", blocked="Repair limit")
        self.assertIn("Escalate", self.phase("status")["next"])

    def test_review_expires_on_same_commit_with_new_case_or_new_execution(self):
        state = self.launch(dict(cap=2, tasks={"T1": {"write": ["a"]}}))
        (Path(state["packets"]["T1"]["path"]) / "a").write_text("2")
        sha = self.phase("collect", state["wave"], "--stopped")["candidate"]
        tasks = {"T1": dict(verdict="PASS", evidence="Total 3")}
        args = ("review", sha, "--reviewer", "one")
        self.phase("verify", sha, "--execute")
        self.phase(*args, data=dict(candidate=sha, tasks=tasks), blocked="review ID")
        old = self.response(sha, tasks)
        self.phase(
            "verify",
            sha,
            "--execute",
            "--require-case",
            "T1",
            "extra",
            "--decision-ref",
            "extra-check",
        )
        self.phase(*args, data=old, blocked="stale review ID")
        updated = self.response(sha, tasks)
        self.phase(*args, data=updated)
        self.phase("verify", sha, "--execute", blocked="Repeated execution")
        self.phase("verify", sha, "--execute", "--decision-ref", "after-approval")
        self.phase(*args, data=updated, blocked="stale review ID")
        self.assertEqual(self.accept(sha, {"T1": "3, extra checked"})["stage"], "complete")

    def test_declared_local_change_and_newer_gate_invalidate_approval(self):
        driver = DRIVER.replace(
            "sum(values)<=5", 'sum(values)<=int(Path(".forge/local/limit").read_text())'
        )
        (self.root / "check.py").write_text(driver)
        gate = self.store / "gate.json"
        spec = json.loads(gate.read_text())
        spec["inputs"].append(".forge/local/limit")
        gate.write_text(json.dumps(spec))
        self.call("git", "commit", "-qam", "Declare local threshold")
        state = self.launch(dict(cap=3, tasks={k: SPEC["tasks"][k] for k in ["T1", "T2"]}))
        sha = self.edit(state, 2, 2)
        path = self.store / "local/runs" / state["wave"] / "review"
        limit = path / ".forge/local/limit"
        limit.parent.mkdir(parents=True, exist_ok=True)
        tasks = {k: dict(verdict="PASS", evidence="Total 4") for k in ["T1", "T2"]}
        for change in ("input", "rerun", "missing", "incomplete"):
            limit.write_text("5")
            self.phase("verify", sha, "--execute", "--decision-ref", "check-" + change)
            self.verdict(sha, "one", tasks, 0)
            slot = limit.with_name("gate.json")
            if change == "input":
                limit.write_text("3")
            elif change == "rerun":
                self.call(sys.executable, "-B", ".forge/forge.py", "gate", "--execute", root=path)
            elif change == "missing":
                slot.unlink()
            else:
                slot.write_text('{"result":"incomplete"}')
            self.phase("accept", sha, blocked="Evidence changed")
            self.assertEqual(self.phase("status")["stage"], "review")
        result = self.phase("verify", sha, "--execute", "--decision-ref", "final-read")
        self.assertEqual(result["attempt"], 1)
        self.verdict(sha, "one", tasks, 0)
        self.assertEqual(self.phase("accept", sha)["stage"], "complete")

    def test_solo_review_detects_failed_out_of_band_rerun(self):
        (self.root / "check.py").write_text(
            DRIVER.replace(
                "sum(values)<=5", 'sum(values)<=5 and not Path(".forge/local/outage").exists()'
            )
        )
        self.call("git", "commit", "-qam", "Simulate dependency outage")
        state = self.launch(dict(cap=2, tasks={"T1": {"write": ["a"]}}))
        (Path(state["packets"]["T1"]["path"]) / "a").write_text("2")
        sha = self.phase("collect", state["wave"], "--stopped")["candidate"]
        path = Path(self.phase("verify", sha, "--execute")["review"])
        self.verdict(sha, "one", {"T1": dict(verdict="PASS", evidence="Total 3")}, 0)
        (path / ".forge/local/outage").touch()
        check = subprocess.run(
            [sys.executable, "-B", ".forge/forge.py", "gate", "--execute"],
            cwd=path,
            capture_output=True,
            timeout=15,
        )
        self.assertEqual(check.returncode, 1)
        self.phase("accept", sha, blocked="Evidence changed")
        self.assertEqual(self.phase("status")["counts"]["accepted"], 0)

    def test_blocker_during_gate_prevents_late_pass(self):
        driver = """import time
from pathlib import Path
Path(".forge/local/started").touch()
while not Path(".forge/local/resume").exists():
    time.sleep(.02)
"""
        (self.root / "check.py").write_text(driver + DRIVER)
        self.call("git", "commit", "-qam", "Pause check")
        state = self.start()
        sha = self.edit(state, 2, 2)
        path = self.store / "local/runs" / state["wave"] / "review"
        args = [sys.executable, "-B", ".forge/orchestration.py", "verify", sha, "--execute"]
        with subprocess.Popen(
            args, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        ) as proc:
            try:
                deadline = time.monotonic() + 6
                while not (path / ".forge/local/started").exists():
                    self.assertLess(time.monotonic(), deadline)
                    time.sleep(0.02)
                self.assertEqual(self.phase("status")["stage"], "verifying")
                self.call(
                    sys.executable,
                    "-B",
                    ".forge/forge.py",
                    "gate",
                    "--execute",
                    root=path,
                    blocked="Gate busy",
                )
                event = dict(type="blocked", to=["T2"], summary="Unexpected unit", evidence="a:1")
                self.assertEqual(
                    self.phase("signal", state["wave"], "T1", data=event)["stage"], "stale"
                )
            finally:
                (path / ".forge/local/resume").touch()
                _, err = proc.communicate(timeout=15)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("superseded", err)
        self.assertEqual(
            json.loads((path / ".forge/local/gate.json").read_text())["result"], "passed"
        )
        self.assertEqual(self.phase("status")["stage"], "stale")
        self.phase("accept", sha, blocked="Stale wave")

    def test_preview_is_read_only_and_validates_dag(self):
        self.assertEqual(self.phase("preview", data=SPEC)["waves"], [["T1", "T2"], ["T3"]])
        for one, two in [
            ({"write": ["app"]}, {"write": ["app/src"]}),
            ({"write": ["x"], "locks": ["db"]}, {"write": ["y"], "locks": ["db"]}),
        ]:
            tasks = {"T1": one, "T2": two}
            self.assertEqual(
                self.phase("preview", data=dict(cap=4, tasks=tasks))["waves"], [["T1"], ["T2"]]
            )
        self.assertEqual(len(self.phase("preview", data={**SPEC, "cap": 2})["waves"]), 3)
        for item, err in [
            ({"after": ["T1"]}, "Cycle"),
            ({"after": ["T8"]}, "Unknown dependency"),
            ({"write": ["PLAN.md"]}, "Protected"),
            ({"write": [".forge"]}, "Protected"),
            ({"write": ["../x"]}, "relative"),
        ]:
            self.phase(
                "preview", data={"cap": 3, "tasks": {"T1": {"write": ["x"], **item}}}, blocked=err
            )
        self.assertFalse((self.store / "local").exists())
        self.assertFalse((self.root / ".git/forge.active").exists())
        self.assertEqual(self.call("git", "status", "--porcelain"), "")

    def test_individually_safe_edits_fail_together_and_retry(self):
        for name in ("a", "b"):
            (self.root / name).write_text("3")
            self.call(sys.executable, "-B", ".forge/forge.py", "gate", "--execute")
            (self.root / name).write_text("1")
        state = self.start()
        self.assertEqual(set(state["packets"]), {"T1", "T2"})
        self.phase(
            "start",
            state["preview"],
            data=SPEC,
            root=state["packets"]["T1"]["path"],
            blocked="active run",
        )
        sha = self.edit(state, 3, 3)
        self.phase("verify", sha, "--execute", blocked="gate failed")
        self.accept(sha, {"T1": "a", "T2": "b"}, "gate first")
        retry = self.phase("retry", state["wave"], "--stopped")
        self.phase("collect", state["wave"], "--stopped", blocked="Stale wave")
        self.phase("retry", retry["wave"], "--stopped", blocked="Repair limit")
        good = self.edit(retry, 2, 3)
        self.phase("verify", sha, "--execute", blocked="current candidate")
        reviewed = self.phase("verify", good, "--execute")
        self.assertEqual(self.phase("status", "--full")["evidence"]["cases"], ["within-limit"])
        self.accept(good, {"T1": "OK"}, "per task")
        file = Path(reviewed["review"]) / "a"
        file.write_text("4")
        self.accept(good, {"T1": "a", "T2": "b"}, "clean checkout")
        file.write_text("2")
        nxt = self.accept(good, {"T1": "2 verified", "T2": "sum is 5"})
        docs = Path(nxt["packets"]["T3"]["path"])
        self.assertEqual((docs / "a").read_text(), "2")
        (docs / "docs").mkdir()
        (docs / "docs/example.md").write_text("2 + 3")
        final = self.phase("collect", nxt["wave"], "--stopped")["candidate"]
        self.phase("verify", final, "--execute")
        self.assertEqual(self.accept(final, {"T3": "Example verified"})["stage"], "complete")
        self.assertEqual(self.call("git", "show", final + ":docs/example.md"), "2 + 3")
        self.assertEqual(self.call("git", "rev-parse", "HEAD").strip(), state["origin"])
        self.assertEqual(self.call("git", "status", "--porcelain"), "")
        self.assertFalse((self.root / ".git/forge.active").exists())

    def test_unowned_files_stale_plan_and_abort(self):
        state = self.start()
        worker = Path(state["packets"]["T1"]["path"])
        for name in ("note.txt", "b"):
            path = worker / name
            path.write_text("out of scope")
            self.phase("collect", state["wave"], "--stopped", blocked="Outside ownership")
            if name == "note.txt":
                path.unlink()
        (self.root / "PLAN.md").write_text("Changed intent")
        self.phase("collect", state["wave"], "--stopped", blocked="clean checkout")
        self.phase("abort", state["preview"], "--stopped", blocked="active run ID")
        self.phase("abort", state["run"], "--stopped")
        self.assertEqual((worker / "b").read_text(), "out of scope")
        self.assertEqual(self.phase("status")["stage"], "aborted")

    def test_missing_case_with_zero_exit_withholds_dependents(self):
        pilot = (sys.executable, "-B", ".forge/forge.py", "evaluate")
        self.call(*pilot, "--enable")
        state = self.start()
        sha = self.edit(state, 9, 2)
        self.phase("verify", sha, "--execute", blocked="gate failed")
        self.assertEqual(self.phase("status", "--full")["accepted"], [])
        report = json.loads(self.call(*pilot))
        self.assertEqual(report["outcomes"], {"gate.insufficient": 1})
        self.assertEqual(report["accepted_task_instances"], 0)

    def test_policy_outage_detects_effect_even_when_response_denies(self):
        # Two independently compatible changes disagree on an unavailable decision.
        # Only synthetic identities and in-memory effects are used.
        source = """import json, os
from pathlib import Path
from policy import decide
from delivery import enqueue

def exercise(owner, available):
    events = []
    decision = decide("A", owner, available)
    enqueue(events, decision, owner)
    return decision is True, events

checks = {
    "own": exercise("A", True) == (True, ["A"]),
    "foreign": exercise("B", True) == (False, []),
    "outage": exercise("B", False) == (False, []),
}
Path(os.environ["FORGE_REPORT"]).write_text(json.dumps({
    name: "passed" if ok else "failed" for name, ok in checks.items()
}))
"""
        original = "def decide(actor, owner, up):\n    return up and actor == owner\n"
        changed = "def decide(actor, owner, up):\n    return actor == owner if up else None\n"
        safe = "def enqueue(events, ok, owner):\n    if ok is True: events.append(owner)\n"
        incompatible = safe.replace("is True", "is not False")
        policy, delivery = self.root / "policy.py", self.root / "delivery.py"
        (self.root / "check.py").write_text(source)
        risk = "An export needs a positive decision"
        spec = dict(
            check="limit",
            startup="load",
            required={risk: dict(normal=["own"], adverse=["foreign"], failure=["outage"])},
            inputs=["policy.py", "delivery.py", "check.py"],
        )
        (self.store / "gate.json").write_text(json.dumps(spec))
        # Run the same installed gate on each individual edit and their combination.
        for left, right, rc in [
            (changed, safe, 0),
            (original, incompatible, 0),
            (changed, incompatible, 1),
            (original, safe, 0),
        ]:
            policy.write_text(left)
            delivery.write_text(right)
            run = subprocess.run(
                [sys.executable, "-B", ".forge/forge.py", "gate", "--execute"],
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(run.returncode, rc, run.stdout + run.stderr)
            if rc:
                report = json.loads(run.stdout.splitlines()[-1])
                self.assertEqual(report["missing_outcomes"], {risk: ["failure"]})
        self.call("git", "add", ".")
        self.call("git", "commit", "-qm", "Synthetic export")
        tasks = {"T1": {"write": ["policy.py"]}, "T2": {"write": ["delivery.py"]}}
        state = self.launch(dict(cap=3, tasks=tasks))
        repaired = "def enqueue(events, ok, owner):\n    if ok is not True: return\n    events.append(owner)\n"
        for attempt, body in enumerate((incompatible, repaired)):
            packets = state["packets"]
            self.assertEqual(packets["T2"]["context"]["quality"]["risks"], [risk])
            (Path(packets["T1"]["path"]) / policy.name).write_text(changed)
            (Path(packets["T2"]["path"]) / delivery.name).write_text(body)
            candidate = self.phase("collect", state["wave"], "--stopped")
            sha = candidate["candidate"]
            if attempt == 0:
                self.phase("verify", sha, "--execute", blocked="gate failed")
                result = json.loads(
                    (Path(candidate["review"]) / ".forge/local/gate.json").read_text()
                )
                self.assertEqual(result["nonpassing"], ["outage"])
                self.accept(sha, {"T1": "ok", "T2": "ok"}, "gate first")
                state = self.phase("retry", state["wave"], "--stopped")
            else:
                verified = self.phase("verify", sha, "--execute")
                self.assertEqual(verified["evidence"]["cases"], ["foreign", "outage", "own"])

    def test_new_regression_survives_failed_verification_and_repair(self):
        state = self.start()
        self.assertTrue(state["packets"]["T1"]["context"]["quality"]["configured"])
        sha = self.edit(state, 2, 2)
        self.phase("verify", sha, "--execute")
        args = ("verify", sha, "--execute", "--decision-ref", "new-case", "--require-case")
        self.phase(*args, "T3", "absent", blocked="current task")
        self.phase(*args, "T2", "absent", blocked="gate failed")
        self.accept(sha, {"T1": "ok", "T2": "ok"}, "gate first")
        self.phase("verify", sha, "--execute", blocked="Repeated execution")
        retry = self.phase("retry", state["wave"], "--stopped", "--require-case", "T1", "extra")
        self.assertEqual(retry["packets"]["T2"]["cases"], ["absent"])
        self.assertEqual(retry["packets"]["T1"]["cases"], ["extra"])
        fixed = self.edit(retry, 2, 3)
        self.phase("verify", fixed, "--execute", blocked="gate failed")
        self.assertEqual(self.phase("status", "--full")["task_cases"]["T2"], ["absent"])

    def test_regression_discovered_in_review_remains_mandatory_on_later_waves(self):
        state = self.start()
        sha = self.edit(state, 2, 3)
        self.phase("verify", sha, "--execute", "--require-case", "T1", "extra")
        second = self.accept(sha, {"T1": "checked", "T2": "checked"})
        (Path(second["packets"]["T3"]["path"]) / "docs").write_text("New behavior")
        final = self.phase("collect", second["wave"], "--stopped")
        self.phase("verify", final["candidate"], "--execute", blocked="gate failed")
        self.assertEqual(self.phase("status")["counts"]["accepted"], 1)

    def test_added_case_must_still_run_on_final_candidate(self):
        spec = json.loads(json.dumps(SPEC))
        spec["tasks"]["T1"]["cases"] = ["extra"]
        plan = self.phase("preview", data=spec)
        self.phase("start", plan["preview"], data=SPEC, blocked="Stale preview")
        state = self.phase("start", plan["preview"], data=spec)
        first = self.edit(state, 2, 3)
        result = self.phase("verify", first, "--execute")
        self.assertIn("extra", result["evidence"]["cases"])
        state = self.accept(first, {"T1": "extra passed", "T2": "sum passed"})
        (Path(state["packets"]["T3"]["path"]) / "docs").write_text("2 + 3")
        final = self.phase("collect", state["wave"], "--stopped")
        self.phase("verify", final["candidate"], "--execute", blocked="gate failed")
        report = json.loads((Path(final["review"]) / ".forge/local/gate.json").read_text())
        self.assertEqual(report["unmatched"], ["extra"])
        self.assertEqual(self.phase("status", "--full")["accepted"], [first])

    def test_preview_available_without_execution_prerequisites(self):
        (self.store / "gate.json").unlink()
        state = self.phase("preview", data=SPEC)
        self.assertEqual(state["waves"][0], ["T1", "T2"])
        self.assertIsNone(state["preview"])
        self.assertTrue(state["blocker"])
        self.assertFalse((self.store / "local").exists())

    def launch(self, spec):
        preview = self.phase("preview", data=spec)
        return self.phase("start", preview["preview"], data=spec)

    def peer(self, state, task, op, event=None, blocked=None, acting=None):
        packet = state["packets"][task]
        out = self.call(
            sys.executable,
            "-B",
            packet["lead_cli"],
            op,
            state["wave"],
            acting or task,
            root=packet["path"],
            data=event,
            blocked=blocked,
        )
        return json.loads(out) if out else None

    def test_contract_and_read_edges_reverse_order_and_propagate_holds(self):
        spec = {
            "cap": 4,
            "tasks": {
                "T3": {"write": ["docs"], "reads": ["b"]},
                "T2": {"write": ["b"], "consumes": ["Amount"]},
                "T1": {"write": ["a"], "provides": ["Amount"]},
            },
        }
        result = self.phase("preview", data=spec)
        self.assertEqual(result["waves"], [["T1"], ["T2"], ["T3"]])
        self.assertEqual(result["ready"], ["T1"])
        self.assertEqual(len(result["inferred"]), 2)
        spec["tasks"]["T1"]["hold"] = ["scope"]
        held = self.phase("preview", data=spec)
        self.assertEqual(set(held["held"]), set(spec["tasks"]))
        self.assertEqual(held["waves"], [])
        self.assertIsNone(held["preview"])
        spec["tasks"]["T1"]["after"] = ["T3"]
        self.phase("preview", data=spec, blocked="Cycle")
        spec["tasks"].pop("T1")
        self.phase("preview", data=spec, blocked="unknown contract")
        self.assertEqual(
            self.phase("preview", data={**spec, "stable": ["Amount"]})["ready"], ["T2"]
        )

    def test_shorter_order_is_advisory_and_requires_repreview(self):
        with (self.root / "PLAN.md").open("a") as file:
            file.write("## T4 Consumer\n")
        self.call("git", "commit", "-qam", "Add downstream task")
        tasks = {
            "T1": {"write": ["a"]},
            "T2": {"write": ["b"]},
            "T3": {"write": ["c"], "provides": ["Currency"]},
            "T4": {"write": ["d"], "consumes": ["Currency"]},
        }
        spec = dict(cap=3, tasks=tasks)
        base = self.phase("preview", data=spec)
        compared = self.phase("preview", "--compare", data=spec)
        suggestion = compared.pop("suggestion")
        self.assertEqual(compared, base)
        self.assertEqual(suggestion, dict(order=["T3", "T1", "T2", "T4"], waves_saved=1))
        new = dict(cap=3, tasks={name: tasks[name] for name in suggestion["order"]})
        self.assertEqual(self.phase("preview", data=new)["waves"], [["T3", "T1"], ["T2", "T4"]])
        self.phase("start", base["preview"], data=new, blocked="Stale preview")
        self.assertFalse((self.store / "local").exists())
        tasks["T2"]["hold"] = ["unresolved"]
        self.assertNotIn("suggestion", self.phase("preview", "--compare", data=spec))

    def test_no_suggestion_for_slower_lock_order(self):
        tasks = dict(A={}, B={}, C={}, D={"after": ["C"]}, E={"locks": ["db"]}, F={"locks": ["db"]})
        result = self.phase("order", "--compare", data=dict(cap=3, tasks=tasks))
        self.assertEqual(result["waves"], [["A", "B"], ["C", "E"], ["D", "F"]])
        self.assertNotIn("suggestion", result)
        del tasks["E"], tasks["F"]
        tasks["D"] = {"reads": ["contract"]}
        tasks["C"] = {"write": ["contract"]}
        result = self.phase("order", "--compare", data=dict(cap=3, tasks=tasks))
        self.assertEqual(result["suggestion"]["waves_saved"], 1)

    def test_status_is_compact_and_packets_are_scoped(self):
        state = self.launch({**SPEC, "peer": True})
        self.assertNotIn("serialized", state)
        brief = self.phase("status")
        self.assertEqual(brief["tasks"], ["T1", "T2"])
        self.assertEqual(brief["counts"]["waves"], 2)
        self.assertIn("next", brief)
        self.assertFalse({"waves", "serialized", "inferred", "events", "packets"} & brief.keys())
        full = self.phase("status", "--full")
        self.assertEqual(full["packets"], state["packets"])
        self.assertEqual(full["waves"], [["T1", "T2"], ["T3"]])
        self.assertIn("serialized", full)
        self.phase("status", "--packet", "T3", blocked="No active")
        event = dict(type="finding", to=["T2"], summary="Read first", evidence="a:1")
        self.peer(state, "T1", "signal", event)
        packet = self.phase("status", "--packet", "T2")
        self.assertEqual(packet["packet"]["inbox"][0]["summary"], event["summary"])
        self.assertNotIn(state["packets"]["T1"]["path"], json.dumps(packet))
        self.edit(state, 2, 3)
        self.phase("status", "--packet", "T2", blocked="No active")

    def test_many_readers_and_exclusive_producers(self):
        tasks = {n: {"consumes": ["units"]} for n in ("A", "B", "C")}
        report = self.phase("order", data=dict(cap=4, stable=["units"], tasks=tasks))
        self.assertEqual(report["waves"], [["A", "B", "C"]])
        tasks.update(P={"provides": ["units"]}, Q={"provides": ["units"]})
        report = self.phase("order", data=dict(cap=4, tasks=tasks))
        self.assertEqual(report["waves"], [["P"], ["Q"], ["A", "B", "C"]])
        self.phase("order", data=dict(cap=4, tasks=tasks, stable=["units"]), blocked="stable")
        self.assertFalse((self.store / "local").exists())

    def test_direct_events_concurrent_targeted_and_bounded(self):
        from concurrent.futures import ThreadPoolExecutor

        spec = {
            "cap": 4,
            "peer": True,
            "stable": ["Currency"],
            "tasks": {
                "T1": {"write": ["a"], "consumes": ["Currency"]},
                "T2": {"write": ["b"], "consumes": ["Currency"]},
                "T3": {"write": ["docs"]},
            },
        }
        state = self.launch(spec)
        event = dict(type="finding", contract="Currency", summary="Check default", evidence="a:1")
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda n: self.peer(state, n, "signal", event), ["T1", "T2"]))
        self.peer(state, "T1", "signal", event)
        self.assertEqual(self.peer(state, "T3", "inbox")["events"], [])
        for task, other in [("T1", "T2"), ("T2", "T1")]:
            events = self.peer(state, task, "inbox")["events"]
            self.assertEqual([e["sender"] for e in events], [other])
        self.peer(state, "T1", "inbox", acting="T2", blocked="own assigned")
        self.peer(state, "T1", "signal", {**event, "to": ["BAD"]}, blocked="other task")
        self.peer(state, "T1", "signal", {**event, "summary": "x" * 241}, blocked="summary")
        for i in range(3):
            self.peer(state, "T1", "signal", {**event, "summary": str(i)})
        self.peer(state, "T1", "signal", {**event, "summary": "more"}, blocked="budget")
        self.peer(state, "T1", "signal", {**event, "type": "contract_changed"})
        self.assertEqual(self.phase("status")["invalidated"], ["T1", "T2"])
        self.assertEqual(
            self.peer(state, "T3", "inbox"), dict(stage="stale", wave=state["wave"], events=[])
        )
        self.phase("collect", state["wave"], "--stopped", blocked="Stale wave")

    def test_invalidated_after_green_requires_new_preview_and_evidence(self):
        state = self.launch({**SPEC, "peer": True})
        sha = self.edit(state, 2, 2)
        self.phase("verify", sha, "--execute")
        event = dict(type="dependency_discovered", to=["T2"], summary="B needs A", evidence="a:1")
        self.peer(state, "T1", "signal", event)
        report = self.phase("status")
        self.assertEqual(report["invalidated"], ["T1", "T2", "T3"])
        self.assertEqual(report["blocker"]["summary"], event["summary"])
        self.phase("status", "--packet", "T1", blocked="No active")
        self.assertNotIn("evidence", self.phase("status", "--full"))
        self.accept(sha, {"T1": "ok", "T2": "ok"}, "Stale wave")
        self.phase("retry", state["wave"], "--stopped", blocked="Stale wave")
        updated = {
            "cap": 3,
            "peer": True,
            "tasks": {
                "T1": {"write": ["a"], "provides": ["Amount"]},
                "T2": {"write": ["b"], "consumes": ["Amount"]},
                "T3": SPEC["tasks"]["T3"],
            },
        }
        args = ["replan", state["wave"], "--stopped", "--preview"]
        self.phase(*args, state["preview"], data=updated, blocked="changed")
        revised = self.phase("preview", data=updated)
        nxt = self.phase(*args, revised["preview"], data=updated)
        self.assertEqual(list(nxt["packets"]), ["T1"])
        self.peer(state, "T1", "signal", event, blocked="Stale wave")
        self.accept(sha, {"T1": "ok", "T2": "ok"}, "current candidate")
        self.assertEqual((Path(nxt["packets"]["T1"]["path"]) / "a").read_text(), "1")
        self.peer(
            nxt,
            "T1",
            "signal",
            dict(type="finding", contract="Amount", summary="Use 2", evidence="a:1"),
        )
        (Path(nxt["packets"]["T1"]["path"]) / "a").write_text("2")
        candidate = self.phase("collect", nxt["wave"], "--stopped")["candidate"]
        self.phase("verify", candidate, "--execute")
        consumer = self.accept(candidate, {"T1": "verified"})
        packet = consumer["packets"]["T2"]
        self.assertEqual(packet["upstream"], {"T1": candidate})
        self.assertEqual((Path(packet["path"]) / "a").read_text(), "2")
        self.assertEqual([e["summary"] for e in packet["inbox"]], ["Use 2"])
        self.peer(
            consumer,
            "T2",
            "signal",
            dict(type="blocked", to=["T1"], summary="Unexpected unit", evidence="b:1"),
        )
        updated["tasks"]["T2"]["cases"] = ["extra"]
        new = self.phase("preview", data=updated)
        self.phase(
            "replan",
            consumer["wave"],
            "--stopped",
            "--preview",
            new["preview"],
            data=updated,
            blocked="Accepted work affected",
        )

    def test_lead_can_stop_without_peer_mode(self):
        state = self.start()
        event = dict(type="finding", to=["T2"], summary="Same output", evidence="a:1")
        args = ["signal", state["wave"], "T1"]
        self.phase(*args, data=event, blocked="disabled")
        self.phase(*args, data={**event, "type": "ownership_conflict"})
        self.assertEqual(self.phase("status")["stage"], "stale")

    def test_native_notice_receipts_are_local_scoped_and_optional(self):
        state = self.launch({**SPEC, "peer": True})
        wave = state["wave"]
        first = dict(type="finding", to=["T2", "T3"], summary="Only in the inbox", evidence="a:3")
        response = self.peer(state, "T1", "signal", first)
        self.assertEqual([n["task"] for n in response["notify"]], ["T2"])
        message = response["notify"][0]["message"]
        prefix, kind, issued, target, token = message.split()
        self.assertEqual((prefix, kind, issued, target), ("Forge", "inbox", wave, "T2"))
        self.assertNotIn("a:3", message)
        self.assertNotIn(first["summary"], message)
        self.assertFalse(self.peer(state, "T1", "signal", first)["notify"])
        self.assertEqual(self.peer(state, "T2", "inbox")["events"], [response["event"]])
        self.assertEqual(self.phase("status")["notices"]["unconfirmed"], 1)

        def receive(who, route, receipt, blocked=None):
            packet = state["packets"][who]
            return self.call(
                sys.executable,
                "-B",
                packet["lead_cli"],
                "inbox",
                wave,
                who,
                "--received",
                route,
                receipt,
                root=packet["path"],
                blocked=blocked,
            )

        self.phase("inbox", wave, "T2", "--received", "direct", token, blocked="recipient worktree")
        receive("T1", "direct", token, "Unknown receipt")
        receive("T2", "direct", "bogus", "Unknown receipt")
        for _ in range(2):
            self.assertEqual(
                json.loads(receive("T2", "direct", token))["events"], [response["event"]]
            )
        receive("T2", "relay", token, "another route")
        second = self.peer(state, "T1", "signal", {**first, "summary": "Another finding"})
        receive("T2", "relay", second["notify"][0]["message"].split()[-1])
        self.assertEqual(self.phase("status")["notices"], dict(direct=1, relay=1, unconfirmed=0))
        self.assertNotIn(token, json.dumps(self.phase("status")))
        retry = self.phase("retry", wave, "--stopped")
        self.assertNotIn("notices", retry)
        receive("T2", "direct", token, "Stale wave")
        self.assertEqual(self.peer(retry, "T2", "inbox")["events"], [])
        self.peer(retry, "T1", "signal", first)
        sha = self.edit(retry, 2, 2)
        self.assertEqual(self.phase("verify", sha, "--execute")["stage"], "verified")
        nxt = self.accept(sha, {"T1": "2", "T2": "sum 4"})
        self.assertEqual(nxt["packets"]["T3"]["inbox"][0]["summary"], first["summary"])

    def test_native_alert_does_not_bypass_stale_barrier(self):
        state = self.launch({**SPEC, "peer": True})
        msg = dict(type="blocked", to=["T2"], summary="Stop work", evidence="a:1")
        report = self.peer(state, "T1", "signal", msg)
        self.assertEqual(report["alert_lead"], f"Forge stale {state['wave']} T1")
        self.assertEqual(report["notify"], [])
        self.phase("collect", state["wave"], "--stopped", blocked="Stale wave")
