import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from bootstrap import SOURCE


class Runner(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = self.root / ".forge"
        self.checks = self.store / "checks.json"
        self.call("setup", "--apply")
        self.row = dict(
            argv=[sys.executable, "-B", "-c", "print('ready')"],
            cwd=".",
            kind="behavior",
            expect="ready",
            timeout=10,
        )
        self.register(sample=self.row)

    def register(self, **checks):
        self.checks.write_text(json.dumps(checks))

    def call(self, op, *args, rc=0):
        cmd = (
            [str(SOURCE / "bootstrap.py"), "--host", "both", "--project", "."]
            if op == "setup"
            else [".forge/forge.py", op]
        )
        p = subprocess.run(
            [sys.executable, "-B", *cmd, *args],
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(p.returncode, rc, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_link_after_bootstrap_and_resume(self):
        path = self.root / "docs" / "Delivery plan.md"
        path.parent.mkdir()
        path.write_text("# Returns\nM1. Retry a returned item without double credit.\n")
        self.call("mode", "sdd", "on")
        self.call("save", "--task", "design", "--result", "One owner", "--next", "Assign M1")
        previous = self.checks.read_bytes()
        link = path.relative_to(self.root).as_posix()
        config = json.loads(self.call("plan", link))
        self.assertEqual(config, dict(version=1, plan=link, sdd=True, formal=False))
        self.call("plan", "./" + link)
        self.call("setup", "--apply")
        self.assertEqual(json.loads(self.call("status"))["project"], config)
        self.assertEqual(previous, self.checks.read_bytes())
        self.assertIn("Assign M1", self.call("resume"))
        self.assertIn("Retry a returned item", path.read_text())

    def test_switch_requires_an_explicit_choice(self):
        for name in ("first.md", "second.md"):
            (self.root / name).write_text("Team plan " + name)
        self.call("plan", "first.md")
        self.call("plan", "second.md", rc=2)
        self.assertEqual(json.loads(self.call("status"))["project"]["plan"], "first.md")
        self.call("plan", "second.md", "--replace")
        self.assertEqual(json.loads(self.call("status"))["project"]["plan"], "second.md")
        for name in ("first.md", "second.md"):
            self.assertEqual((self.root / name).read_text(), "Team plan " + name)

    def test_invalid_plan_preserves_settings(self):
        (self.root / "empty.md").write_text("   \n")
        other = self.root / "good.md"
        other.write_text("M1")
        self.call("plan", "good.md")
        config = self.store / "project.json"
        original = config.read_bytes()
        for path in (
            "../outside",
            str(other),
            ".",
            "missing.md",
            "empty.md",
            ".forge/project.json",
        ):
            self.call("plan", path, "--replace", rc=2)
            self.assertEqual(config.read_bytes(), original)
        self.assertFalse((self.root / "missing.md").exists())

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_plan_rejects_redirects(self):
        (self.root / "real.md").write_text("M1")
        (self.root / "alias.md").symlink_to("real.md")
        (self.root / "alias").symlink_to(self.root)
        for name in ("alias.md", "alias/real.md"):
            self.call("plan", name, rc=2)
        self.assertIsNone(json.loads(self.call("status"))["project"]["plan"])

    def test_register_command(self):
        self.checks.unlink()
        cmd = [
            "register",
            "report",
            "--kind",
            "behavior",
            "--expect",
            "three tests",
            "--",
            sys.executable,
            "-c",
            "print(3)",
        ]
        self.call(*cmd)
        self.call(*cmd)
        self.assertEqual(json.loads(self.checks.read_text())["report"]["argv"], cmd[-3:])
        self.call(*cmd[:-1], "print(4)", rc=2)
        self.call("run", "report", "--execute")

    def test_preview_and_validation_never_launch(self):
        self.row["argv"][-1] = "open('ran','w').close()"
        self.register(sample=self.row)
        self.call("run", "sample")
        self.call("doctor")
        self.call("run", "sample", "unknown", "--execute", rc=2)
        self.assertFalse((self.root / "ran").exists())
        self.call("run", "sample", "--execute")
        self.assertTrue((self.root / "ran").exists())

    def test_failures_blocked_and_report(self):
        self.register(
            bad=dict(self.row, argv=[sys.executable, "-c", "raise SystemExit(7)"]),
            missing=dict(self.row, argv=["no-such-tool-xyz"]),
            sample=self.row,
        )
        self.call("doctor", rc=2)
        self.call("run", "bad", "--execute", rc=1)
        self.call("run", "sample", "bad", "missing", "--execute", "--record", rc=2)
        folder = self.store / "local/checks"
        for name, expected in [
            ("bad", "command-failed"),
            ("missing", "blocked"),
            ("sample", "command-passed"),
        ]:
            text = (folder / (name + ".json")).read_text()
            self.assertEqual(json.loads(text)["result"], expected)
            self.assertNotIn("ready", text)
            self.assertNotIn("argv", text)

    def test_modes_and_task_override(self):
        self.register(proof=dict(self.row, kind="formal"))

        def settings():
            return json.loads(self.call("status"))["project"]

        self.call("mode", "sdd", "on")
        self.call("run", "proof", "--execute", rc=2)
        self.call("run", "proof", "--formal", "--execute")
        self.assertFalse(settings()["formal"])
        self.call("mode", "formal", "on")
        self.assertTrue(settings()["sdd"])
        self.call("mode", "sdd", "off")
        self.call("run", "proof", "--execute")
        self.assertFalse(settings()["sdd"])

    def test_timeout_is_inconclusive(self):
        self.register(
            slow=dict(
                self.row, timeout=1, argv=[sys.executable, "-c", "import time; time.sleep(20)"]
            )
        )
        self.assertIn('"timeout"', self.call("run", "slow", "--execute", rc=2).splitlines()[-1])

    def test_literal_arguments_and_component(self):
        (self.root / "sub").mkdir()
        literal = "; echo unexpected"
        self.register(
            unit=dict(
                self.row,
                cwd="sub",
                argv=[
                    sys.executable,
                    "-c",
                    "import sys; open('out','w').write(sys.argv[1])",
                    literal,
                ],
            )
        )
        self.call("run", "unit", "--execute")
        self.assertEqual((self.root / "sub/out").read_text(), literal)
        self.assertFalse((self.store / "local").exists())

    def test_invalid_inputs(self):
        for changed in [
            dict(timeout=True),
            dict(timeout=-1),
            dict(kind="unknown"),
            dict(cwd="../"),
            dict(argv="run"),
            dict(argv=[]),
            dict(expect=" "),
        ]:
            self.register(sample=dict(self.row, **changed))
            self.call("run", "sample", "--execute", rc=2)
        self.checks.write_text('{"a": {}, "a": {}}')
        self.assertIn("Duplicate", self.call("doctor", rc=2))
        self.register()
        self.call("doctor", rc=2)

    def test_checkpoint_isolation(self):
        for stream in ["latest", "m2"]:
            self.call(
                "save",
                "--stream",
                stream,
                "--task",
                stream,
                "--result",
                "checked",
                "--next",
                "inspect",
            )
        self.call("setup", "--apply")
        self.assertIn("# m2", self.call("resume", "--stream", "m2"))
        self.assertNotIn("# m2", self.call("resume"))
        self.call("resume", "--stream", "../secret", rc=2)

    def git(self, *args):
        return subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@localhost",
                "-c",
                "commit.gpgSign=false",
                *args,
            ],
            cwd=self.root,
            text=True,
        ).strip()

    def test_resume_shows_changed_head(self):
        self.git("init", "-q")
        self.git("commit", "--allow-empty", "-qm", "one")
        first = self.git("rev-parse", "HEAD")
        self.call("save", "--task", "m1", "--result", "reviewed", "--next", "inspect")
        self.git("commit", "--allow-empty", "-qm", "two")
        result = self.call("resume")
        self.assertIn(first, result)
        self.assertIn(self.git("rev-parse", "HEAD"), result)

    def checkpoint(self, stream="latest"):
        self.call(
            "save", "--stream", stream, "--task", "M1", "--result", "checked", "--next", "review"
        )

    def test_resume_compares_dirty_plan_and_recorded_evidence(self):
        self.git("init", "-q")
        self.git("commit", "--allow-empty", "-qm", "base")
        path = self.root / "PLAN.md"
        path.write_text("First invariant")
        self.call("plan", path.name)
        self.checkpoint()
        initial = json.loads(self.call("resume").splitlines()[-1])
        self.assertEqual(initial["plan_state"], "unchanged")
        self.assertEqual(initial["current"]["tree"], "dirty")
        self.assertEqual(initial["plan"]["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
        self.call("run", "sample", "--execute", "--record")
        evidence = json.loads((self.store / "local/checks/sample.json").read_text())
        self.assertEqual(evidence["plan"], initial["plan"])
        path.write_text("Other invariant")
        self.checkpoint("other")
        stale = self.call("resume")
        changed = json.loads(stale.splitlines()[-1])
        self.assertEqual(initial["current"], changed["current"])
        self.assertEqual(changed["plan_state"], "changed")
        self.assertNotEqual(evidence["plan"], changed["plan"])
        self.assertTrue(stale.startswith("Plan changed"))
        self.assertNotIn("invariant", stale)
        self.assertEqual(
            json.loads(self.call("resume", "--stream", "other").splitlines()[-1])["plan_state"],
            "unchanged",
        )

    def test_fresh_clone_recovers_only_shared_plan(self):
        self.git("init", "-q")
        (self.root / "PLAN.md").write_text("M1. Invariant and evidence pending.")
        self.call("plan", "PLAN.md")
        self.checkpoint()
        self.git("add", ".")
        self.git("commit", "-qm", "shared milestone")
        with tempfile.TemporaryDirectory() as tmp:
            self.git("clone", "--quiet", "--no-local", ".", tmp)
            output = subprocess.check_output(
                [sys.executable, "-B", ".forge/forge.py", "resume"], cwd=tmp, text=True
            )
            report = json.loads(output)
            self.assertEqual(report["plan_state"], "no-checkpoint")
            self.assertFalse(report["checkpoint"])
            self.assertEqual(report["plan"]["path"], "PLAN.md")
            self.assertFalse((Path(tmp) / ".forge/local").exists())
            self.assertNotIn("checked", output)

    def test_unlinked_and_incomplete_checkpoint(self):
        self.assertFalse(json.loads(self.call("resume", rc=2))["checkpoint"])
        self.checkpoint()
        self.assertEqual(json.loads(self.call("resume").splitlines()[-1])["plan_state"], "unlinked")
        path = self.store / "local/latest.md"
        incomplete = '# M1\n\nCheckout {"tree":"dirty"}\n\nResult — unverified\n'
        path.write_text(incomplete)
        self.assertIn("Invalid checkpoint header", self.call("resume", rc=2))
        self.assertEqual(path.read_text(), incomplete)

    def test_same_bytes_different_plan_and_missing_plan(self):
        for name in ("a.md", "b.md"):
            (self.root / name).write_text("Identical")
        self.call("plan", "a.md")
        self.checkpoint()
        self.call("plan", "b.md", "--replace")
        self.assertEqual(json.loads(self.call("resume").splitlines()[-1])["plan_state"], "changed")
        saved = self.store / "local/latest.md"
        original = saved.read_bytes()
        path = self.root / "b.md"
        path.unlink()
        self.assertEqual(json.loads(self.call("resume", rc=2))["plan_state"], "unavailable")
        self.call("save", "--task", "x", "--result", "y", "--next", "z", rc=2)
        self.assertEqual(saved.read_bytes(), original)
        path.write_text("  ")
        self.assertEqual(json.loads(self.call("resume", rc=2))["plan_state"], "unavailable")

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_redirected_plan_cannot_be_fingerprinted(self):
        path = self.root / "PLAN.md"
        path.write_text("Original")
        self.call("plan", path.name)
        self.checkpoint()
        path.unlink()
        path.symlink_to(self.checks)
        report = json.loads(self.call("resume", rc=2))
        self.assertEqual(report["plan_state"], "unavailable")
        self.assertNotIn("sha256", report["plan"])

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_link_out(self):
        (self.store / "local").symlink_to(self.root)
        self.call("save", "--task", "foo", "--result", "bar", "--next", "later", rc=2)
        self.assertFalse((self.root / "latest.md").exists())
        self.register(sample=dict(self.row, cwd=".forge/local"))
        self.call("run", "sample", "--execute", rc=2)

    def test_reinstall_preserves_edits(self):
        file = self.store / "bootstrap.md"
        file.write_text("local edits")
        self.call("setup", "--apply", rc=2)
        self.assertEqual(file.read_text(), "local edits")

    def map_fixture(self):
        fixture = SOURCE / "examples/retries"
        shutil.copytree(fixture, self.root, dirs_exist_ok=True)
        self.checks.write_bytes((fixture / "checks.json").read_bytes())
        base = self.store / "local/maps"
        base.mkdir(parents=True)
        spec = base / "retries.json"
        spec.write_bytes((fixture / "map.json").read_bytes())
        return spec

    def test_inventory_uses_paths_without_execution(self):
        self.git("init", "-q")
        (self.root / "package.json").write_text("not valid JSON")
        (self.root / ".gitignore").write_text("ignored/\n")
        (self.root / "ignored").mkdir()
        (self.root / "ignored" / "go.mod").touch()
        result = json.loads(self.call("map"))
        self.assertEqual(result["manifests"], ["package.json"])
        self.assertFalse((self.store / "local").exists())
        self.map_fixture()
        self.assertEqual(json.loads(self.call("map"))["local_maps"], ["retries"])

    def test_map_render_check_drift_and_repair(self):
        spec = self.map_fixture()
        self.call("map", "retries", "--render")
        out = spec.with_suffix(".html")
        original = out.read_bytes()
        self.assertIn(b"points.py:", original)
        self.assertEqual(json.loads(self.call("map", "retries"))["state"], "references-match")
        (self.root / "unrelated").touch()
        self.call("map", "retries")
        src = self.root / "points.py"
        src.write_text("# new line\n" + src.read_text())
        self.assertEqual(json.loads(self.call("map", "retries", rc=1))["changed"], ["points.py"])
        self.assertEqual(out.read_bytes(), original)
        self.call("map", "retries", "--render")
        self.assertNotEqual(out.read_bytes(), original)
        src.write_text(src.read_text().replace("def apply(", "def credit("))
        self.assertIn("found 0", self.call("map", "retries", rc=2))

    def test_map_treats_content_as_data(self):
        spec = self.map_fixture()
        value = json.loads(spec.read_text())
        value["title"] = "</script><script>unsafe()</script>"
        spec.write_text(json.dumps(value))
        checks = json.loads(self.checks.read_text())
        checks["journey"]["argv"] = [sys.executable, "-c", "open('should_not_run','w').close()"]
        self.register(**checks)
        self.call("map", "retries", "--render")
        html = spec.with_suffix(".html").read_text()
        self.assertNotIn("<script>unsafe()", html)
        self.assertNotIn("should_not_run", html)
        self.assertNotIn("def apply(", html)
        self.assertFalse((self.root / "should_not_run").exists())
        checks["journey"]["timeout"] += 1
        self.register(**checks)
        self.assertIn("check:journey", self.call("map", "retries", rc=1))
        spec.write_text(json.dumps(dict(value, scope="New scope")))
        self.assertIn("map definition", self.call("map", "retries", rc=1))

    def test_map_rejects_invalid_evidence(self):
        spec = self.map_fixture()
        original = spec.read_text()
        for change in (
            dict(to="ghost"),
            dict(refs=[]),
            dict(refs=[["points.py", "self.db"]]),
            dict(refs=[["PLAN.md", "## M1"]]),
            dict(state="verified"),
            dict(check="unknown"),
            dict(refs=[["../bad", "key"]]),
            dict(refs=[[".forge/forge.py", "def main("]]),
        ):
            with self.subTest(change=change):
                value = json.loads(original)
                value["flows"][0]["steps"][0].update(change)
                spec.write_text(json.dumps(value))
                self.call("map", "retries", "--render", rc=2)
        self.assertFalse(spec.with_suffix(".html").exists())
        self.call("map", "../outside", "--render", rc=2)

    @unittest.skipUnless(os.name == "posix", "requires symlinks")
    def test_map_rejects_redirects(self):
        spec = self.map_fixture()
        out = spec.with_suffix(".html")
        src = self.root / "cli.py"
        before = src.read_bytes()
        out.symlink_to(src)
        self.call("map", "retries", "--render", rc=2)
        self.assertEqual(src.read_bytes(), before)
        out.unlink()
        src.rename(self.root / "other.py")
        src.symlink_to(self.root / "other.py")
        self.call("map", "retries", "--render", rc=2)

    def test_pilot_opt_in_disabling_and_privacy(self):
        path = self.store / "local/evaluation"
        self.install_gate("""report.write_text('{"retry":"passed"}')""")
        self.call("gate", "--execute")
        self.call("feedback", "--tag", "other", rc=2)
        self.assertEqual(json.loads(self.call("evaluate"))["records"], 0)
        self.assertFalse(path.exists())
        self.call("evaluate", "--enable")
        self.call("gate", "--status")
        self.call("gate")
        self.call("run", "sample")
        self.assertFalse((path / "sessions.jsonl").exists())
        self.call("gate", "--task", "T2", "--execute")
        self.install_gate("""report.write_text('{"private-case":"passed"}')""")
        self.call("gate", "--task", "T2", "--execute", rc=1)
        self.register(sample=self.row)
        self.call("run", "sample", "--execute", "--assisted", "--task", "T3")
        log = (path / "sessions.jsonl").read_text()
        self.assertNotIn("private-case", log)
        self.assertNotIn("driver.py", log)
        self.assertNotIn("sample", log)
        report = json.loads(self.call("evaluate", "--task", "T2"))
        self.assertEqual(report["outcomes"], {"gate.passed": 1, "gate.insufficient": 1})
        modes = json.loads(self.call("compare", "mode"))
        self.assertTrue(modes["multiple_groups"])
        self.assertEqual(modes["groups"]["assisted"]["events"], {"run": 1})
        self.assertFalse(json.loads(self.call("evaluate", "--disable"))["enabled"])
        self.call("run", "sample", "--execute")
        self.call("feedback", "--tag", "other", rc=2)
        self.assertEqual((path / "sessions.jsonl").read_text(), log)
        self.assertEqual(json.loads(self.call("evaluate"))["records"], 3)

    def test_pilot_feedback_windows_and_runtime_versions(self):
        self.call("evaluate", "--enable")
        self.call(
            "feedback",
            "--task",
            "T1",
            "--tag",
            "intervention=2",
            "--tag",
            "useful-catch",
            "--mode",
            "solo",
            "--minutes",
            "15",
        )
        log = self.store / "local/evaluation/feedback.jsonl"
        first = json.loads(log.read_text())
        first["at"] = "2025-01-01T22:00:00+00:00"
        log.write_text(json.dumps(first) + "\n")
        with (self.store / "coordination.py").open("a") as stream:
            stream.write("\n# installed runtime update\n")
        cmd = [
            sys.executable,
            "-B",
            ".forge/forge.py",
            "feedback",
            "--mode",
            "solo",
            "--task",
            "T2",
            "--note",
            "--tokens",
            "0",
        ]
        note = "Example follow-up feedback"
        result = subprocess.run(
            cmd, input=note + "\n", text=True, capture_output=True, cwd=self.root, timeout=10
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(note, result.stdout)
        self.assertNotIn(note, self.call("evaluate"))
        self.assertIn(note, self.call("evaluate", "--notes"))
        self.assertEqual(json.loads(self.call("evaluate", "--until", "2025-01-01"))["records"], 1)
        self.assertEqual(json.loads(self.call("evaluate", "--since", "2025-01-02"))["records"], 1)
        periods = json.loads(self.call("compare", "period", "--split", "2025-01-02"))["groups"]
        self.assertEqual(periods["before"]["reported_tags"], {"intervention": 2, "useful-catch": 1})
        self.assertEqual(periods["before"]["reported_usage"]["tokens"], dict(samples=0, total=None))
        self.assertEqual(periods["after"]["reported_usage"]["tokens"], dict(samples=1, total=0))
        self.assertEqual(len(json.loads(self.call("compare", "version"))["groups"]), 2)
        self.assertFalse(json.loads(self.call("compare", "mode"))["multiple_groups"])
        self.call("compare", "period", rc=2)
        for args in [
            ["--cost-usd", "nan"],
            ["--tag", "missed-risk=-1"],
            ["--tag", "unknown"],
            ["--tokens", "-1"],
        ]:
            self.call("feedback", *args, rc=2)
        self.assertEqual(len(log.read_text().splitlines()), 2)
        with log.open("a") as stream:
            stream.write("broken\n")
        self.assertIn("line 3", self.call("evaluate", rc=2))

    def test_pilot_rejects_redirects_and_does_not_block_checks(self):
        self.call("evaluate", "--enable")
        path = self.store / "local/evaluation"
        target = self.root / "private.txt"
        target.write_text("untouched")
        (path / "sessions.jsonl").symlink_to(target)
        self.assertIn("observation unavailable", self.call("run", "sample", "--execute"))
        self.assertEqual(target.read_text(), "untouched")
        (self.store / ".gitignore").write_text("")
        self.call("feedback", "--tag", "other", rc=2)
        self.assertFalse((path / "feedback.jsonl").exists())
        self.call("evaluate", "--disable")

    def install_gate(self, body="", required=None, inputs=None, kind="behavior"):
        driver = self.root / "driver.py"
        driver.write_text(
            "import os\nfrom pathlib import Path\nreport = Path(os.environ['FORGE_REPORT'])\n"
            + body
        )
        self.register(
            sample={**self.row, "kind": kind, "argv": [sys.executable, "-B", "driver.py"]}
        )
        spec = dict(
            check="sample",
            required=["retry"] if required is None else required,
            inputs=["driver.py"] if inputs is None else inputs,
        )
        (self.store / "gate.json").write_text(json.dumps(spec))

    def test_startup_before_reporter_and_fresh_evidence(self):
        self.install_gate(
            """Path("ran").touch()
report.write_text('{"retry":"passed"}')""",
            inputs=["driver.py", "app.py"],
        )
        self.assertIn("startup", self.call("gate", "--combined", rc=2))
        data = json.loads(self.checks.read_text())
        data["load"] = dict(self.row, argv=[sys.executable, "-B", "-c", "import app"])
        self.register(**data)
        policy = self.store / "gate.json"
        spec = json.loads(policy.read_text())
        policy.write_text(json.dumps(dict(spec, startup="sample")))
        self.call("gate", "--execute", rc=2)
        policy.write_text(json.dumps(dict(spec, startup="load")))
        app = self.root / "app.py"
        app.write_text("value = 1")
        self.call("gate", "--combined")
        self.assertFalse((self.root / "ran").exists())
        self.call("gate", "--combined", "--execute")
        self.call("gate", "--combined", "--status", "--strict")
        (self.root / "ran").unlink()
        app.write_text("raise ImportError('missing helper')")
        self.call("gate", "--combined", "--execute", rc=1)
        self.assertFalse((self.root / "ran").exists())
        self.assertEqual(
            json.loads((self.store / "local/gate.json").read_text())["failed_step"], "startup"
        )
        app.write_text("value = 1")
        self.call("gate", "--status", rc=1)

    def test_gate_fresh_case_report_and_changed_inputs(self):
        passing = """report.write_text('{"retry":"passed"}')"""
        self.install_gate(passing)
        self.call("gate", "--status", rc=1)
        self.call("gate")
        self.assertFalse((self.store / "local/gate.json").exists())
        self.call("gate", "--execute")
        self.call("gate", "--status")
        path = self.root / "driver.py"
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        self.call("gate", "--status", rc=1)
        path.write_bytes(original)
        self.call("gate", "--status")
        plan = self.root / "master-plan.md"
        plan.write_text("# Version one")
        self.call("plan", plan.name)
        self.call("gate", "--status", rc=1)
        self.call("gate", "--execute")
        plan.write_text("# Version two")
        state = json.loads(self.call("gate", "--status"))
        self.assertTrue(state["execution_current"] and state["review_intent"])
        self.call("gate", "--status", "--strict", rc=1)
        self.call("gate", "--strict", rc=2)
        self.call("gate", "--execute")
        fresh = json.loads(self.call("gate", "--status", "--strict"))
        self.assertNotEqual(fresh["last"]["execution_id"], state["last"]["execution_id"])
        self.install_gate()
        self.call("gate", "--execute", rc=2)
        self.install_gate(passing)
        plan.write_text("# Version one")
        self.call("gate", "--status", rc=1)

    def test_gate_fails_closed(self):
        for report, rc in [
            ("{}", 1),
            ('{"retry":"skipped"}', 1),
            ('{"retry":true}', 1),
            ('{"retry":"passed","second":"failed"}', 1),
            ('{"retry":"skipped","retry":"passed"}', 2),
            ("[]", 2),
            ("not json", 2),
        ]:
            with self.subTest(report=report):
                self.install_gate(f"report.write_text({report!r})")
                self.call("gate", "--execute", rc=rc)
                self.call("gate", "--status", rc=1)
        passing = """report.write_text('{"retry":"passed"}')\n"""
        self.install_gate(passing + "raise SystemExit(1)")
        self.call("gate", "--execute", rc=1)
        self.install_gate(passing + "Path('driver.py').write_text('pass')")
        self.assertIn("inputs-changed", self.call("gate", "--execute", rc=1))

    def test_invalid_gate_definitions(self):
        for params in [
            dict(required=[]),
            dict(required=["a", "a"]),
            dict(inputs=[]),
            dict(inputs=["../outside"]),
            dict(inputs=["missing"]),
            dict(kind="formal"),
        ]:
            with self.subTest(params=params):
                self.install_gate(**params)
                self.call("gate", "--execute", rc=2)

    def test_context_returns_only_assigned_section(self):
        self.call("context", "T5", rc=2)
        plan = self.root / "PLAN.md"
        plan.write_text(
            "# Shop\n## M1 Pay\n~~~md\n### T5 Ignore\n~~~\n### T50 Other\n### T5 Retry\nKeep ID.\n#### Failure\nRefuse.\n### T6 Later\nUnrelated"
        )
        self.call("plan", plan.name)
        result = json.loads(self.call("context", "T5"))
        self.assertEqual(result["section"], "### T5 Retry\nKeep ID.\n#### Failure\nRefuse.")
        self.assertEqual(result["parents"], ["Shop", "M1 Pay"])
        self.assertEqual(result["sha256"], hashlib.sha256(plan.read_bytes()).hexdigest())
        self.assertEqual(result["line"], 7)
        self.assertFalse((self.store / "local").exists())

    def test_context_refuses_ambiguous_or_oversize_input(self):
        plan = self.root / "PLAN.md"
        for content in [
            "## T50 Later",
            "## T5 A\n## T5 B",
            "## T5 Task\n```",
            "## T5\n" + "x" * 6001,
        ]:
            plan.write_text(content)
            self.call("plan", plan.name)
            self.call("context", "T5", rc=2)

    def test_task_in_existing_list_and_table_plans(self):
        plan = self.root / "master-plan.md"
        plan.write_bytes((SOURCE / "evals/export/master-plan.md").read_bytes())
        self.call("plan", plan.name)
        first = json.loads(self.call("context", "M1"))
        self.assertEqual(first["section"], plan.read_text().splitlines()[4])
        plan.write_text(
            "# Project\n- [ ] T5: Check\n  - details\n- [ ] T50 After\n\n| ID | Task |\n|---|---|\n| `UX-3` | Title |\n"
        )
        self.assertEqual(
            json.loads(self.call("context", "T5"))["section"], "- [ ] T5: Check\n  - details"
        )
        self.assertEqual(json.loads(self.call("context", "UX-3"))["section"], "| `UX-3` | Title |")
        plan.write_text("## T5 A\n- T5 Another\n")
        self.call("context", "T5", rc=2)

    def update_policy(self, **fields):
        spec = self.store / "gate.json"
        spec.write_text(json.dumps({**json.loads(spec.read_text()), **fields}))

    def test_policy_reports_missing_risk_among_many_green_tests(self):
        self.install_gate(
            """import json
report.write_text(json.dumps({f'case{i}':'passed' for i in range(10000)}))""",
            required={"Replay": ["case5"], "Lost write": ["case6", "interruption"]},
        )
        result = json.loads(self.call("gate", "--execute", rc=1).splitlines()[-1])
        self.assertEqual(result["unverified_risks"], ["Lost write"])
        self.assertEqual(result["unmatched"], ["interruption"])
        self.update_policy(required={"lost write": []})
        self.call("gate", "--execute", rc=2)

    def test_quality_context_and_missing_outcome_after_restart(self):
        guide = self.store / "verify.md"
        guide.write_text("## Quality requirements\nPreserve owner scope.\n## Feature map\nOther")
        brief = json.loads(self.call("quality"))
        self.assertFalse(brief["configured"])
        self.assertEqual(brief["requirements"], "Preserve owner scope.")
        (self.root / "PLAN.md").write_text("## T1 Add export")
        self.call("plan", "PLAN.md")
        risk = "Only the owner can export"
        cases = dict(normal=["own"], adverse=["foreign"], failure=["unavailable"])
        self.install_gate(
            """report.write_text('{"own":"passed","foreign":"passed","other":"passed"}')""",
            required={risk: cases},
        )
        self.assertEqual(json.loads(self.call("quality"))["required"], {risk: cases})
        for args in [("context", "T1"), ("resume",)]:
            brief = json.loads(self.call(*args))["quality"]
            self.assertEqual(brief["risks"], [risk])
            self.assertEqual(brief["requirements"], "Preserve owner scope.")
            self.assertNotIn("required", brief)
        self.assertFalse((self.store / "local/gate.json").exists())
        result = json.loads(self.call("gate", "--execute", rc=1).splitlines()[-1])
        self.assertEqual(result["missing_outcomes"], {risk: ["failure"]})
        self.assertEqual(result["unmatched"], ["unavailable"])
        for bad in [
            dict(normal=["ok"], adverse=["other"]),
            dict(cases, failure=[]),
            dict(cases, failure=["own"]),
            dict(cases, exception=["another"]),
        ]:
            self.update_policy(required={risk: bad})
            self.call("gate", "--execute", rc=2)
            self.call("quality", rc=2)

    def test_quality_brief_limit_never_reduces_gate_coverage(self):
        (self.root / "PLAN.md").write_text("## T1 Save")
        self.call("plan", "PLAN.md")
        (self.store / "verify.md").write_text("## Quality requirements\n" + "x" * 801)
        risks = {f"Risk {i}": ["ok"] for i in range(8)}
        risks["Missing"] = ["no"]
        self.install_gate("""report.write_text('{"ok":"passed"}')""", required=risks)
        brief = json.loads(self.call("context", "T1"))["quality"]
        self.assertEqual(brief["omitted"], 1)
        self.assertTrue(brief["read_runbook"])
        self.assertEqual(len(brief["requirements"]), 800)
        self.assertEqual(json.loads(self.call("quality"))["required"], risks)
        report = json.loads(self.call("gate", "--execute", rc=1).splitlines()[-1])
        self.assertEqual(report["unverified_risks"], ["Missing"])

    def test_requirement_changes_beyond_brief_block_reuse_without_expiring_for_notes(self):
        guide = self.store / "verify.md"
        original = "## Quality requirements\n" + "x" * 801
        guide.write_text(original)
        self.install_gate("""report.write_text('{"retry":"passed"}')""")
        self.call("gate", "--execute")
        guide.write_text(original + "\n## Notes\nObserved success")
        self.call("gate", "--status")
        guide.write_text(original + " and check recovery")
        state = json.loads(self.call("gate", "--status", rc=1))
        self.assertTrue(state["execution_current"])
        self.assertTrue(state["review_intent"])
        self.assertFalse(state["decisions_match"])

    def test_changed_scope_and_decision_state_are_independent(self):
        src = self.root / "src"
        src.mkdir()
        (src / "owner.py").write_text("x = 1")
        self.install_gate(
            """report.write_text('{"retry":"passed"}')""", inputs=["driver.py", "src/**/*.py"]
        )
        policy = self.root / "POLICY.md"
        policy.write_text("Retry once.")
        self.update_policy(decisions=[policy.name])
        self.call("gate", "--execute")
        self.call("gate", "--status")
        policy.write_text("Changed product decision.")
        state = json.loads(self.call("gate", "--status", rc=1))
        self.assertTrue(state["execution_current"])
        self.assertFalse(state["decisions_match"])
        policy.write_text("Retry once.")
        (src / "more").mkdir()
        caller = src / "more" / "reader.py"
        caller.write_text("import owner")
        state = json.loads(self.call("gate", "--status", rc=1))
        self.assertTrue(state["decisions_match"])
        self.assertFalse(state["execution_current"])
        self.call("gate", "--execute")
        caller.unlink()
        self.call("gate", "--status", rc=1)
        self.update_policy(inputs=["../*.py"])
        self.call("gate", rc=2)
        self.update_policy(inputs=["src/**/*.missing"])
        self.call("gate", rc=2)
        self.update_policy(inputs=["src/**/*.py"])
        if os.name == "posix":
            caller.symlink_to(policy)
            self.call("gate", rc=2)

    def test_inspect_junit_discovers_exact_ids_without_awarding_credit(self):
        self.install_gate(required=["Save.retry"])
        self.update_policy(format="junit")
        (self.root / "ids.xml").write_text(
            '<testsuite tests="1"><testcase classname="Save" name="retry"/></testsuite>'
        )
        args = ("gate", "--inspect-report", "ids.xml", "--require-case")
        failed = json.loads(self.call(*args, "retry", rc=1))
        self.assertEqual(failed["missing"], ["retry"])
        self.assertEqual(failed["sample"], ["Save.retry"])
        self.assertTrue(json.loads(self.call(*args, "Save.retry"))["preflight_only"])
        self.assertFalse((self.store / "local/gate.json").exists())

    def test_fresh_junit_output_and_nonpassing_cases(self):
        self.install_gate(
            """import sys
assert sys.argv[1]==str(report)
report.write_text(Path('observed.xml').read_text())""",
            required={"Lost edit": ["Save.retry"]},
        )
        self.register(sample={**self.row, "argv": [sys.executable, "-B", "driver.py", "{report}"]})
        self.update_policy(format="junit")
        self.call("run", "sample", "--execute", rc=2)
        fixture = self.root / "observed.xml"
        case = '<testcase classname="Save" name="retry"/>'
        fixture.write_text(f'<testsuites><testsuite tests="1">{case}</testsuite></testsuites>')
        self.call("gate", "--execute")
        self.call("gate", "--status")
        for body, rc in [
            ("", 1),
            (case + case, 2),
            ('<testcase name="other"/>', 1),
            ('<testcase classname="Save" name="retry" status="notrun"/>', 1),
            ('<testcase classname="Save" name="retry"><skipped/></testcase>', 2),
            (case + '<testcase name="neighbor"><failure/></testcase>', 2),
            (f'<testsuite tests="2">{case}</testsuite>', 2),
            (f'<testsuite errors="1">{case}</testsuite>', 2),
            (f"<properties>{case}</properties>", 2),
        ]:
            with self.subTest(body=body):
                fixture.write_text(f"<testsuite>{body}</testsuite>")
                self.call("gate", "--execute", rc=rc)
                self.call("gate", "--status", rc=1)
        for xml in ("<testsuite>", "<!DOCTYPE testsuite><testsuite/>"):
            fixture.write_text(xml)
            self.call("gate", "--execute", rc=2)
