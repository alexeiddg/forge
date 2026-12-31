"""Exercise the installed phase workflow in disposable Git worktrees."""

import json
import subprocess
import sys
import tempfile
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
                dict(check="limit", required=["within-limit"], inputs=["a", "b", "check.py"])
            )
        )
        (self.store / "checks.json").write_text(
            json.dumps(
                dict(
                    limit=dict(
                        argv=[sys.executable, "-B", "check.py"],
                        kind="behavior",
                        timeout=10,
                        cwd=".",
                        expect="Sum <= 5",
                    )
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

    def start(self):
        preview = self.phase("preview", data=SPEC)
        return self.phase("start", preview["preview"], data=SPEC)

    def edit(self, state, a, b):
        for task, name, value in [("T1", "a", a), ("T2", "b", b)]:
            (Path(state["packets"][task]["path"]) / name).write_text(str(value))
        return self.phase("collect", state["wave"], "--stopped")["candidate"]

    def accept(self, sha, findings, blocked=None):
        return self.phase("accept", sha, "--reviewer", "fixture", data=findings, blocked=blocked)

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
        self.assertEqual(self.phase("status")["evidence"]["cases"], ["within-limit"])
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
        state = self.start()
        sha = self.edit(state, 9, 2)
        self.phase("verify", sha, "--execute", blocked="gate failed")
        self.assertEqual(self.phase("status")["accepted"], [])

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
        self.assertEqual(self.phase("status")["accepted"], [first])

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
        self.assertNotIn("evidence", report)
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
