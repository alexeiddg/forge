"""Opt-in local Forge waves. The authorized host manages sessions and approvals."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

sys.dont_write_bytecode = True
import budget  # noqa: E402
from coordination import compare_order, contains, labels, overlaps, plan, route  # noqa: E402
from forge import (  # noqa: E402
    ROOT,
    STORE,
    emit,
    file_lock,
    load,
    observe,
    profile,
    registry,
    require,
    safe,
    startup_check,
    task_context,
    unique,
    write,
)
from forge import key as identifier  # noqa: E402

Data = dict[str, Any]
SLOT = "local/wave.json"
PROTECTED = {".git", ".github", ".forge", ".claude", ".agents", ".codex", "agents.md", "claude.md"}


def git(*args: str, root: Path = ROOT, index: str | None = None, stdin: bytes = b"") -> bytes:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1")
    if index:
        env["GIT_INDEX_FILE"] = index
    run = subprocess.run(
        ["git", *args], cwd=root, input=stdin, capture_output=True, env=env, timeout=120
    )
    require(run.returncode == 0, run.stderr.decode(errors="replace").strip() or "Git failed")
    return run.stdout


def revision(root: Path, clean: bool = True) -> str:
    top = git("rev-parse", "--show-toplevel", root=root).decode().strip()
    require(Path(top).resolve() == root, "Expected a dedicated Git checkout")
    if clean:
        require(
            not git("status", "--porcelain", "-uall", "--ignore-submodules=none", root=root),
            f"Expected clean checkout: {root}",
        )
    return git("rev-parse", "HEAD", root=root).decode().strip()


def read_input() -> Data:
    value = json.load(sys.stdin, object_pairs_hook=unique)
    require(isinstance(value, dict) and value, "Expected a JSON object on stdin")
    return dict(value)


def target_tip(spec: Data) -> str | None:
    ref = spec.get("budget", {}).get("target")
    if ref is None:
        return None
    require(
        isinstance(ref, str) and ref.startswith(("refs/heads/", "refs/remotes/")),
        "Name a local branch or tracking ref",
    )
    git("check-ref-format", ref)
    return git("rev-parse", "--verify", ref + "^{commit}").decode().strip()


def unchanged_target(state: Data) -> None:
    require(
        target_tip(state) == state.get("target_tip"),
        "Target moved. Stop, reconcile callers and re-preview.",
    )


def preview(spec: Data) -> Data:
    graph = plan(spec)
    project = profile()
    for name, task in spec["tasks"].items():
        task_context(project, name)
        require(task["write"], "Assign a bounded write scope")
        for path in task["write"] + task["reads"]:
            require(
                path.isprintable()
                and path.strip() == path
                and path != "."
                and Path(path).as_posix() == path
                and not any(c in path for c in "*?[]\\:")
                and safe(path) != ROOT,
                "Use literal relative paths without trailing slashes",
            )
            require(
                path not in task["write"]
                or (
                    Path(path).parts[0].casefold() not in PROTECTED
                    and not contains(path.casefold(), Path(project["plan"]).as_posix().casefold())
                ),
                f"Protected path: {path}",
            )
    blocker = None
    tip = None
    if "budget" in spec:
        budget.validate(spec, graph["waves"])
    try:
        head = revision(ROOT)
        git("var", "GIT_AUTHOR_IDENT")
        git("var", "GIT_COMMITTER_IDENT")
        managed = (
            *(("verify.md",) if (STORE / "verify.md").exists() else ()),
            "project.json",
            "orchestration.py",
            "coordination.py",
            "budget.py",
            "forge.py",
            "evidence.py",
            "checks.json",
            "gate.json",
        )
        git(
            "--literal-pathspecs",
            "ls-files",
            "--error-unmatch",
            "--",
            project["plan"],
            *[".forge/" + n for n in managed],
        )
        git("check-ignore", "-q", ".forge/local/wave.json")
        if "budget" in spec:
            if "review_base" in spec["budget"]:
                prior = spec["budget"]["review_base"]
                require(
                    isinstance(prior, str)
                    and len(prior) == len(head)
                    and all(c in "0123456789abcdef" for c in prior)
                    and prior != head,
                    "Use the full commit ID immediately before existing work",
                )
                git("merge-base", "--is-ancestor", prior, head)
            tip = target_tip(spec)
            if tip:
                git("merge-base", "--is-ancestor", tip, head)
        parallel = any(len(batch) > 1 for batch in graph["waves"])
        if parallel:
            # Some declared local inputs are available only in the review checkout.
            policy = load("gate.json")
            startup_check(policy, registry(), policy.get("check", ""), True)
        if "budget" in spec:
            flags = ["--combined"] if parallel else []
            preflight = subprocess.run(
                [sys.executable, "-B", ".forge/forge.py", "gate", *flags],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=120,
            )
            require(
                preflight.returncode == 0,
                "Gate preflight failed. " + preflight.stderr.strip()[:300],
            )
    except (OSError, ValueError) as error:
        head = ""
        blocker = str(error)
    if graph["held"]:
        blocker = "Unresolved holds. Resolve or preview only the unblocked scope."
    digest = hashlib.sha256(json.dumps([head, spec, tip]).encode()).hexdigest()
    return dict(
        base=head,
        target_tip=tip,
        preview=digest if not blocker else None,
        blocker=blocker,
        **graph,
    )


@contextmanager
def exclusive() -> Iterator[Path]:
    """Coordinate cooperating leads, including those in other linked worktrees."""
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    with file_lock(common / "forge.lock", "Coordinator", retries=40):
        yield common / "forge.active"


def record(state: Data, stage: str) -> None:
    state["stage"] = stage
    write(SLOT, json.dumps(state) + "\n")


def folder(state: Data) -> Path:
    return safe(".forge/local/runs/" + state["wave"])


def checkout(path: Path, sha: str) -> None:
    require(not path.exists() and not path.is_symlink(), "Expected fresh directory")
    git("worktree", "add", "--detach", str(path), sha)
    require(revision(path) == sha, "Unexpected checkout revision")


def activity(state: Data, event: str, **fields: Any) -> None:
    tasks = list(state.get("packets", {}))
    observe(event, "parallel" if len(tasks) > 1 else "reviewed", tasks, **fields)


def dispatch(state: Data, reason: str = "assigned") -> None:
    restore = state.get("candidate") if "budget" in state else None
    state["wave"] = secrets.token_hex(8)
    state["packets"] = {}
    for key in ("screen", "full_tried", "pending", "candidate", "evidence", "receipts", "decision"):
        state.pop(key, None)
    record(state, "preparing")
    for name in state["waves"][len(state["accepted"])]:
        path = folder(state) / ("edit-" + name)
        checkout(path, state["base"])
        state["packets"][name] = dict(
            **{k: v for k, v in state["tasks"][name].items() if v},
            path=str(path),
            base=state["base"],
            context=task_context(profile(), name),
            wave=state["wave"],
        )
        peers = {
            other: state["tasks"][other]["write"]
            for other in state["waves"][len(state["accepted"])]
            if other != name
        }
        if peers:
            state["packets"][name]["concurrent_writes"] = peers
            state["packets"][name]["handoff"] = (
                "Use stable interfaces. Report new dependencies on concurrent writes "
                "and new regression IDs before collection."
            )
        if "budget" in state:
            state["packets"][name]["bar"] = state["budget"]["bar"]
        if prior := state.get("budget", {}).get("review_base"):
            changed = git(
                "--literal-pathspecs",
                "diff",
                "--name-only",
                "--no-renames",
                "-z",
                prior,
                state["base"],
                "--",
                *state["tasks"][name]["write"],
            )
            state["packets"][name]["review_base"] = prior
            state["packets"][name]["existing_changes"] = [
                f for f in state["tasks"][name]["write"] if f.encode() in changed.split(b"\0")
            ]
        if restore:
            patch = git(
                "--literal-pathspecs",
                "diff",
                "--binary",
                "--no-renames",
                "--no-ext-diff",
                "--no-textconv",
                state["base"],
                restore,
                "--",
                *state["tasks"][name]["write"],
            )
            if patch:
                git("apply", "--whitespace=nowarn", "-", root=path, stdin=patch)
            state["packets"][name]["restored_from"] = restore
        if state.get("rejected_tree"):
            previous = state["rejections"][-1]
            finding = previous["tasks"][name]
            if finding["verdict"] == "REVISE":
                state["packets"][name]["repair"] = dict(
                    candidate=previous["candidate"], evidence=finding["evidence"]
                )
        sources = {edge["source"] for edge in state["inferred"] if edge["target"] == name}
        if sources:
            state["packets"][name]["upstream"] = {
                task: state["accepted"][i]["revision"]
                for i, batch in enumerate(state["waves"])
                for task in batch
                if task in sources
            }
        if state.get("peer"):
            state["packets"][name]["lead_cli"] = str(STORE / "orchestration.py")
            state["packets"][name]["handoff"] = (
                "Check live messaging permissions. After signal, send only returned notices "
                "to mapped active workers. Acknowledge on inbox read. See .forge/orchestration.md#native-notifications."
            )
            state["packets"][name]["inbox"] = inbox(state, name)
    record(state, "editing")
    activity(state, reason)


def snapshot(path: Path, base: str, scope: list[str], temp: Path, existing: bool = False) -> bytes:
    """Freeze all non-ignored edits without changing the worker's index."""
    safe(str(path.relative_to(ROOT)))
    require(revision(path, False) == base, "Workers must not move HEAD")
    require(not git("diff", "--cached", "--name-only", root=path), "Workers must not stage edits")
    index = str(temp / path.name)
    git("read-tree", base, root=path, index=index)
    changes = git(
        "ls-files", "-z", "--modified", "--others", "--exclude-standard", root=path, index=index
    )
    names = [raw.decode() for raw in changes.split(b"\0") if raw]
    if existing and not names:
        return b""
    require(names, f"No edits in {path}")
    for name in names:
        require(any(contains(p, name) for p in scope), f"Outside ownership: {name!r}")
        require(not (path / name).is_symlink(), "Review symlinks separately")
    git("--literal-pathspecs", "add", "-A", "--", *names, root=path, index=index)
    diff = git(
        "diff-index",
        "--cached",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "-z",
        base,
        root=path,
        index=index,
    )
    require(diff, f"No edits in {path}")
    fields = iter(diff.rstrip(b"\0").split(b"\0"))
    entries = bytearray()
    for meta in fields:
        raw = next(fields)
        name = raw.decode()
        require(
            all(c.isprintable() for c in name) and any(contains(p, name) for p in scope),
            f"Outside ownership: {name!r}",
        )
        old, mode, _, oid, _ = meta[1:].split()
        require(
            {old, mode} <= {b"100644", b"100755", b"000000"},
            "Review symlinks or submodules separately",
        )
        entries.extend(mode + b" " + oid + b"\t" + raw + b"\0")
    return bytes(entries)


def check_dependencies(state: Data, additions: list[list[str]] | None) -> None:
    """Check newly reported implementation dependencies before assembling a wave."""
    for task, path in additions or []:
        require(task in state["packets"], "Expected a current task")
        require(
            path.isprintable()
            and path.strip() == path
            and len(path) <= 240
            and Path(path).as_posix() == path
            and not any(c in path for c in "*?[]\\:")
            and safe(path) != ROOT,
            "Use a literal project path",
        )
        owners = [
            name
            for name, packet in state["packets"].items()
            if name != task and overlaps([path], packet["write"])
        ]
        if owners:
            event = route(
                state,
                task,
                dict(
                    type="dependency_discovered",
                    to=owners,
                    summary="New dependency on a concurrent writer",
                    evidence=path,
                ),
            )
            state.setdefault("events", []).append(event)
            record(state, "stale")
            activity(state, "stale")
            raise ValueError(
                f"{task} depends on {path} owned by {owners}. Replan before collecting."
            )


def collect(state: Data) -> None:
    base = state["base"]
    with tempfile.TemporaryDirectory() as tmp:
        index = str(Path(tmp) / "combined")
        git("read-tree", base, index=index)
        for name, p in state["packets"].items():
            worker = folder(state) / ("edit-" + name)
            if "budget" in state:
                require(
                    not any((worker / rel).is_dir() for rel in p["write"]),
                    "Budgeted scope is exact files only",
                )
            entries = snapshot(worker, base, p["write"], Path(tmp), bool(p.get("existing_changes")))
            if entries:
                git("update-index", "-z", "--index-info", index=index, stdin=entries)
        tree = git("write-tree", index=index).decode().strip()
    require(tree != state.get("rejected_tree"), "Unchanged rejected tree. Revise the repair.")
    title = "Forge candidate " + state["wave"] + " " + ", ".join(state["packets"])
    if tree == git("rev-parse", base + "^{tree}").decode().strip():
        require(state.get("budget", {}).get("review_base"), "No changes to review")
        sha = base
    else:
        sha = git("commit-tree", tree, "-p", base, "-m", title).decode().strip()
    checkout(folder(state) / "review", sha)
    state["candidate"] = sha
    budget.checkpoint(state)
    record(state, "review")


def require_regressions(state: Data, additions: list[list[str]] | None) -> None:
    """Keep newly discovered case obligations on their owner through repair and replan."""
    for task, case in additions or []:
        require(task in state["packets"], "Assign the regression to a current task")
        labels([case], "case ID")
        cases = state["tasks"][task]["cases"]
        if case not in cases:
            cases.append(case)


def case_flags(state: Data) -> list[str]:
    included = state["waves"][: len(state["accepted"]) + 1]
    cases = {case for batch in included for name in batch for case in state["tasks"][name]["cases"]}
    combined = ["--combined"] if any(len(batch) > 1 for batch in included) else []
    return combined + ["--require-case=" + case for case in sorted(cases)]


def phase_failure(path: Path, token: str, default: str) -> str:
    try:
        report = json.loads((path / ".forge/local/gate.json").read_text())
        if (
            isinstance(report, dict)
            and report.get("phase_attempt") == token
            and report.get("result") == "insufficient"
        ):
            return "insufficient"
    except (ValueError, OSError):
        pass
    return default


def finish_gate(state: Data, focused: bool) -> Data:
    """Run outside the coordinator lock so invalidations can arrive during long checks."""
    path = folder(state) / "review"
    token = state["pending"]
    kind = "focus" if focused else "gate"
    options = ["--focus=" + state["budget"]["focus"]] if focused else []
    start = time.monotonic()
    rc = subprocess.run(
        [
            sys.executable,
            "-B",
            ".forge/forge.py",
            "gate",
            "--execute",
            *options,
            *case_flags(state),
        ],
        cwd=path,
        stdout=sys.stderr,
        env=dict(os.environ, FORGE_PHASE_ATTEMPT=token),
    ).returncode
    elapsed = round(time.monotonic() - start, 3)
    with exclusive() as marker:
        live = load(SLOT)
        current = (
            marker.is_file()
            and marker.read_text() == str(ROOT)
            and live["stage"] == "verifying"
            and live.get("pending") == token
        )
        if not current:
            activity(state, kind, result="superseded", seconds=elapsed)
            raise ValueError("Verification superseded. Check phase status before continuing.")
        live.pop("pending")
        prior = live.pop("decision", None)
        parallel_review = live.pop("parallel_review", None)
        record(live, "review")
        if rc:
            outcome = "blocked" if rc == 2 else "failed"
            if (STORE / "local/evaluation/enabled").is_file():
                outcome = phase_failure(path, token, outcome)
            activity(state, kind, result=outcome, seconds=elapsed)
            raise ValueError("Combined gate failed. Inspect the evidence before retrying.")
        require(revision(ROOT) == live["origin"], "Base changed. Abort and re-preview.")
        require(revision(path) == live["candidate"], "Gate changed candidate")
        unchanged_target(live)
        result = json.loads((path / f".forge/local/{kind}.json").read_text())
        require(
            result.get("phase_attempt") == token
            and result["result"] == "passed"
            and not result.get("review_intent"),
            "Incomplete or superseded evidence",
        )
        if focused:
            live["screen"] = result
            record(live, "screened")
        else:
            live["evidence"] = result
            screen = live.get("screen")
            if (
                screen
                and screen_current(live, path)
                and (prior["review_id"] if prior else parallel_review) == review_id(live)
                and all(screen[k] == result[k] for k in ("sha256", "decisions", "plan"))
                and set(screen["cases"]) <= set(result["cases"])
            ):
                if prior:
                    live["decision"] = prior
                    record(live, "approved")
                else:
                    # Preserve the exact focused brief while awaiting the independent verdict.
                    record(live, "verified")
            else:
                live.pop("screen", None)
                record(live, "verified")
        activity(live, kind, result="passed", seconds=elapsed)
        return live


def screen_current(state: Data, path: Path) -> bool:
    if not state.get("screen"):
        return True
    try:
        return bool(json.loads((path / ".forge/local/focus.json").read_text()) == state["screen"])
    except (ValueError, OSError):
        return False


def check_evidence(state: Data, path: Path) -> None:
    check = subprocess.run(
        [
            sys.executable,
            "-B",
            ".forge/forge.py",
            "gate",
            "--status",
            "--strict",
            *case_flags(state),
        ],
        cwd=path,
        stdout=subprocess.PIPE,
        timeout=120,
    )
    if (
        check.returncode == 0
        and json.loads(check.stdout)["last"] == state["evidence"]
        and screen_current(state, path)
    ):
        return
    for field in ("decision", "evidence", "screen"):
        state.pop(field, None)
    record(state, "review")
    activity(state, "expired")
    raise ValueError("Evidence changed. Verify this candidate again and request a new review.")


def inbox(state: Data, task: str) -> list[Data]:
    valid = {a["wave"] for a in state["accepted"]} | {state["wave"]}
    return [
        event for event in state.get("events", []) if event["wave"] in valid and task in event["to"]
    ]


def exchange(args: argparse.Namespace, state: Data) -> Data:
    require(args.id == state["wave"], "Stale wave")
    require(args.task in state["packets"], "Task is not active")
    require(
        state["stage"]
        in (
            "editing",
            "review",
            "verifying",
            "verified",
            "approved",
            "screened",
            "reviewed",
            "stale",
        ),
        "No active wave",
    )
    here = Path.cwd().resolve()
    require(
        here == ROOT or (state.get("peer") and here == Path(state["packets"][args.task]["path"])),
        "Run from lead or own assigned peer worktree",
    )
    if args.op == "inbox":
        if args.received:
            via, token = args.received
            require(
                here != ROOT and via in ("direct", "relay"),
                "Acknowledge from the recipient worktree with direct or relay",
            )
            item = state.get("receipts", {}).get(token)
            require(item and item["task"] == args.task, "Unknown receipt for this task")
            require(item["via"] in (None, via), "Receipt already recorded for another route")
            if item["via"] is None:
                item["via"] = via
                record(state, state["stage"])
        return dict(stage=state["stage"], wave=state["wave"], events=inbox(state, args.task))
    require(state["stage"] != "stale", "Stale wave. Replan first.")
    events = state.setdefault("events", [])
    editing = state["stage"] == "editing"
    event = route(state, args.task, args.payload)
    notices = []
    if event not in events:
        if event["type"] == "finding":
            require(
                sum(e["wave"] == args.id and e["sender"] == args.task for e in events) < 4,
                "Finding budget exhausted. Escalate material blockers.",
            )
        events.append(event)
        state.pop("decision", None)
        if state["stage"] == "reviewed":
            state["stage"] = "screened"
        if state["stage"] == "approved":
            state.pop("screen", None)
            # A late finding needs a new review. Invalidation events already set stale.
            state["stage"] = "verified"
        # Only the host knows which assigned tasks still have a live worker.
        if state.get("peer") and state["stage"] == "editing":
            for task in event["to"]:
                if task in state["packets"]:
                    token = secrets.token_hex(12)
                    state.setdefault("receipts", {})[token] = dict(task=task, via=None)
                    notices.append(dict(task=task, message=f"Forge inbox {args.id} {task} {token}"))
        record(state, state["stage"])
        if state["stage"] == "stale":
            activity(state, "stale")
    result = dict(stage=state["stage"], event=event, notify=notices)
    if here != ROOT and editing and state["stage"] == "stale":
        result["alert_lead"] = f"Forge stale {args.id} {args.task}"
    return result


def replan(args: argparse.Namespace, state: Data) -> None:
    require(state["stage"] == "stale" and args.id == state["wave"], "Expected current stale wave")
    require(state["attempt"] == 1, "Repair limit reached. Escalate.")
    spec = args.payload
    revised = preview(spec)
    require(
        revised["preview"] == args.preview and args.preview != state["preview"],
        "Review a changed, unblocked preview first",
    )
    require(
        state["tasks"].keys() == spec["tasks"].keys()
        and state["cap"] == spec["cap"]
        and state.get("peer", False) == spec.get("peer", False)
        and state.get("stable", []) == spec.get("stable", []),
        "Scope or assumptions changed. Restart the run.",
    )
    previous = state["waves"][: len(state["accepted"])]
    completed = {name for batch in previous for name in batch}
    require(
        revised["waves"][: len(previous)] == previous
        and not completed.intersection(state["invalidated"])
        and all(state["tasks"][name] == spec["tasks"][name] for name in completed),
        "Accepted work affected. Restart the run.",
    )
    for name, task in spec["tasks"].items():
        old = state["tasks"][name]
        require(
            all(
                set(old[k]) <= set(task[k])
                for k in ("cases", "after", "locks", "reads", "provides", "consumes")
            ),
            "Cannot remove prior constraints in a replan",
        )
    require(
        any(state["tasks"][n] != spec["tasks"][n] for n in state["invalidated"]),
        "Revise an affected task before replanning",
    )
    budget.check_scope(spec)
    state.update(spec)
    state.update(revised)
    state["base"] = state["accepted"][-1]["revision"] if previous else state["origin"]
    state["attempt"] += 1
    state.pop("invalidated")
    dispatch(state, "replanned")


def summary(state: Data, *, full: bool = False, status: bool = False) -> Data:
    internal = {"tasks", "packets", "events", "ready", "receipts", "rejections", "rejected_tree"}
    result = {k: v for k, v in state.items() if k not in internal}
    result["accepted"] = [a["revision"] for a in state["accepted"]]
    if "meter" in state:
        result["meter"] = budget.progress(state)
    if state.get("accepted"):
        result["last_accepted"] = state["accepted"][-1]["revision"]
    if state.get("receipts"):
        routes = [r["via"] for r in state["receipts"].values()]
        result["notices"] = dict(
            direct=routes.count("direct"),
            relay=routes.count("relay"),
            unconfirmed=routes.count(None),
        )
    if not full:
        result.pop("pending", None)
        result.pop("full_tried", None)
        result.pop("screen", None)
        result["counts"] = dict(
            waves=len(state["waves"]),
            accepted=len(state["accepted"]),
            conflicts=len(state["serialized"]),
            inferred=len(state["inferred"]),
        )
        for field in ("waves", "serialized", "inferred", "stable", "held"):
            result.pop(field, None)
        if status:
            stage = state["stage"]
            result["next"] = {
                "starting": "Reconcile interrupted setup before aborting",
                "preparing": "Check worktrees and stop workers before recovery",
                "editing": "Check inboxes and stop workers before collection",
                "review": "Run focused checks before review"
                if state.get("budget", {}).get("focus")
                else "Inspect candidate before running the gate",
                "verifying": "Wait for the gate. If interrupted, stop checks and abort the run.",
                "screened": "Obtain one independent review before the full gate",
                "reviewed": "Run the mandatory full gate on this reviewed candidate",
                "verified": "Record the pending independent verdict if its review ID still matches"
                if state.get("screen")
                else "Request a fresh independent review of this candidate",
                "approved": "Accept only after checking the recorded verdicts",
                "revise": "Repair once with the required cases"
                if state["attempt"] == 1
                else "Repair exhausted. Escalate and abort",
                "blocked": "Escalate the blocker and abort before restarting",
                "stale": "Stop workers and replan or abort",
                "aborted": "Reconcile preserved worktrees",
                "complete": "Report the final local candidate",
            }[stage]
            if stage == "review" and state.get("full_tried"):
                result["next"] = (
                    "Verification paused. Diagnose and repair once or obtain an engineer "
                    "decision before repeating a check."
                    if state["attempt"] == 1
                    else "Verification paused after repair. Escalate before further work."
                )
            if (
                "meter" in state
                and result["meter"]["pause"]
                and stage not in ("complete", "aborted", "blocked", "stale")
            ):
                result["next"] = "Budget pause. Preserve work and ask before further spending."
            elif (
                "meter" in state
                and result["meter"]["unknown"]
                and stage in ("editing", "review", "reviewed", "revise", "screened", "verified")
            ):
                result["next"] = "Report cumulative host counters with meter before continuing"
            result["tasks"] = (
                list(state.get("packets", {})) if stage not in ("complete", "aborted") else []
            )
            result.pop("accepted")
            result.pop("evidence", None)
            if decision := result.pop("decision", None):
                result["verdicts"] = {k: v["verdict"] for k, v in decision["tasks"].items()}
            events = [e for e in state.get("events", []) if e["wave"] == state["wave"]]
            result["counts"]["events"] = len(events)
            if stage == "stale":
                result["blocker"] = events[-1]
            return result
    if full:
        result["rejections"] = state.get("rejections", [])
        result["task_cases"] = {
            task: item["cases"] for task, item in state["tasks"].items() if item["cases"]
        }
    if state.get("events"):
        result["events"] = [e for e in state["events"] if e["wave"] == state["wave"]]
    if state["stage"] == "editing":
        result["packets"] = state["packets"]
    elif "candidate" in state:
        result["review"] = str(folder(state) / "review")
        result["tasks"] = list(state["packets"])
    return result


def review_id(state: Data) -> str:
    # Delivery receipts and repeated requests for the same brief do not change scope.
    inputs = [state[k] for k in ("run", "wave", "base", "candidate", "preview", "tasks")]
    inputs.append(state.get("screen") or state["evidence"])
    inputs.append(state.get("events", []))
    return hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()[:24]


def repairs(state: Data) -> Data:
    if not state.get("rejected_tree"):
        return {}
    rejected = state["rejections"][-1]
    return {
        name: dict(candidate=rejected["candidate"], cases=row["cases"])
        for name, row in rejected["tasks"].items()
        if row["verdict"] == "REVISE"
    }


def review_brief(state: Data, path: Path) -> Data:
    """Share project policy once. Leave worker claims and conversations out."""
    tasks: Data = {}
    quality = next(iter(state["packets"].values()))["context"]["quality"]
    for name, packet in state["packets"].items():
        context = dict(packet["context"])
        require(
            context.pop("quality") == quality, "Inconsistent project policy. Reconcile packets."
        )
        tasks[name] = dict(context=context, **{k: v for k, v in state["tasks"][name].items() if v})
    brief = dict(
        review_id=review_id(state),
        path=str(path),
        base=state["base"],
        candidate=state["candidate"],
        origin=state["origin"],
        final=len(state["accepted"]) + 1 == len(state["waves"]),
        quality=quality,
        tasks=tasks,
        instructions="Independent review in .forge/orchestration.md. Report only. No edits.",
    )
    checks = repairs(state)
    if "budget" in state:
        if prior_base := state["budget"].get("review_base"):
            brief["origin"] = prior_base
            brief["instructions"] += (
                " Include existing work from origin to base and the combined result."
            )
        brief["format"] = (
            "Echo candidate and review_id. One tasks row per task. PASS and BLOCKED have only "
            "verdict and evidence (<=600 chars). REVISE adds cases."
        )
        if checks:
            brief["format"] += (
                " Exception: PASS for a task in repairs must add regressions keyed by its "
                "repair cases with before, after, neighbor (<=240 each)."
            )
        if state["stage"] == "screened":
            brief["instructions"] += " See .forge/local/focus.json in the review checkout."
        brief["bar"] = state["budget"]["bar"]
        brief["tripwire"] = state["budget"].get("tripwire", False)
        brief["full_gate_pending"] = state["stage"] == "screened"
    if checks:
        brief["repairs"] = checks
    prior = {a["wave"] for a in state["accepted"]}
    findings = [
        dict(to=e["to"], source=e["evidence"])
        for e in state.get("events", [])
        if e["type"] == "finding"
        and (
            e["wave"] == state["wave"]
            or (e["wave"] in prior and state["packets"].keys() & set(e["to"]))
        )
    ]
    if findings:
        brief["untrusted_findings"] = findings
    return brief


def check_regressions(row: Data, cases: list[str]) -> None:
    observations = row.get("regressions")
    require(
        isinstance(observations, dict) and observations.keys() == set(cases),
        "Supply regression observations for every repaired case",
    )
    for item in row["regressions"].values():
        require(
            isinstance(item, dict)
            and item.keys() == {"before", "after", "neighbor"}
            and all(
                isinstance(v, str) and v.strip() and v.isprintable() and len(v) <= 240
                for v in item.values()
            ),
            "Expected concise before, after and neighbor observations",
        )


def record_review(state: Data, payload: Data, reviewer: str, validate_only: bool = False) -> None:
    require(
        payload.get("candidate") == state["candidate"] and "tasks" in payload,
        "Review must name the exact current candidate and tasks",
    )
    require(
        payload.keys() == {"candidate", "review_id", "tasks"}
        and payload["review_id"] == review_id(state),
        "Missing or stale review ID. Request a fresh brief.",
    )
    checks = repairs(state)
    rows = payload["tasks"]
    require(
        isinstance(rows, dict) and rows.keys() == state["packets"].keys(),
        "Supply one structured verdict per task",
    )
    require(
        not any(r["reviewer"] == reviewer for r in state.get("rejections", [])),
        "Use a fresh independent reviewer after repair",
    )
    additions: list[list[str]] = []
    blocked = False
    for task, row in rows.items():
        require(isinstance(row, dict), "Expected a structured verdict per task")
        verdict = row.get("verdict")
        note = row.get("evidence")
        if isinstance(note, str):
            note = row["evidence"] = " ".join(note.split())
        require(verdict in ("PASS", "REVISE", "BLOCKED"), "Expected PASS, REVISE or BLOCKED")
        keys = {"verdict", "evidence"}
        if verdict == "PASS" and task in checks:
            keys.add("regressions")
            check_regressions(row, checks[task]["cases"])
        if verdict == "REVISE":
            keys.add("cases")
            cases = labels(row.get("cases"), "regression case IDs")
            require(cases, "REVISE needs a regression case")
            additions.extend([task, case] for case in cases)
        require(row.keys() == keys, "Unexpected or missing review fields")
        require(
            isinstance(note, str) and note.strip() and note.isprintable() and len(note) <= 600,
            "Supply concise single-line evidence per task",
        )
        blocked |= verdict == "BLOCKED"
    if validate_only:
        return
    if state.get("budget", {}).get("tripwire") and (blocked or additions):
        budget.stop(state, rows)
        blocked = True
    decision = dict(reviewer=reviewer, **payload)
    state["decision"] = decision
    budget.checkpoint(state)
    if blocked or additions:
        require_regressions(state, additions)
        state.setdefault("rejections", []).append(decision)
        state["rejected_tree"] = git("rev-parse", state["candidate"] + "^{tree}").decode().strip()
        record(state, "blocked" if blocked else "revise")
    else:
        record(state, "reviewed" if state["stage"] == "screened" else "approved")
    activity(state, "review", verdicts={task: row["verdict"] for task, row in rows.items()})


def operate(args: argparse.Namespace, marker: Path) -> Data:
    op = args.op
    if op == "start":
        require(Path.cwd().resolve() == ROOT, "Start from the lead checkout")
        require(not marker.exists(), "An active run owns this repository")
        spec = args.payload
        plan = preview(spec)
        require(not plan["blocker"], plan["blocker"] or "")
        require(args.id == plan["preview"], "Stale preview. Inspect the new plan.")
        state = dict(
            **spec, **plan, origin=plan["base"], accepted=[], attempt=1, run=secrets.token_hex(8)
        )
        budget.check_scope(spec)
        if "budget" in state:
            budget.begin(state, args.decision_ref)
        record(state, "starting")
        marker.write_text(str(ROOT))
        dispatch(state)
        return state
    state = load(SLOT)
    require(marker.is_file() and marker.read_text() == str(ROOT), "No active run in this checkout")
    if op in ("signal", "inbox"):
        return exchange(args, state)
    require(Path.cwd().resolve() == ROOT, "Run from the lead checkout")
    if op == "meter":
        require("meter" in state and args.id == state["run"], "Expected a budgeted run ID")
        budget.update(state, args)
        record(state, state["stage"])
        return state
    if op == "abort":
        require(args.id == state["run"], "Confirm the active run ID")
        record(state, "aborted")
        activity(state, "aborted")
        marker.unlink()
        return state
    require(
        revision(ROOT) == state["origin"],
        "Base or plan changed. Stop workers, abort and re-preview.",
    )
    stage = state["stage"]
    unchanged_target(state)
    if op == "replan":
        require(
            "budget" not in state and "budget" not in args.payload,
            "Bounded scope changed. Escalate before restarting.",
        )
        replan(args, state)
        return state
    require(stage != "stale", "Stale wave. Replan or abort.")
    require(stage != "blocked", "Review blocked. Escalate and abort before restarting.")
    require(stage != "revise" or op == "retry", "Review requires repair. Retry or abort.")
    if "budget" in state and op in ("focus", "verify", "brief", "retry"):
        # At the agent cap only the already reviewed gate may finish.
        budget.guard(state, retry=op == "retry")
    if op in ("collect", "retry"):
        require(args.id == state.get("wave"), "Stale wave")
        if op == "retry":
            provisional = stage in ("screened", "reviewed")
            require(
                provisional or stage in ("preparing", "editing", "review", "verified", "revise"),
                "No retryable wave",
            )
            require(state["attempt"] == 1, "Repair limit reached. Escalate.")
            before = case_flags(state)
            require_regressions(state, args.require_case)
            if provisional:
                require(case_flags(state) != before, "A focused pass needs a new case to reopen.")
            state["attempt"] += 1
            dispatch(state, "retry")
        else:
            require(stage == "editing", "No active edit assignments")
            require_regressions(state, args.require_case)
            check_dependencies(state, args.depends_on)
            collect(state)
        return state
    require(
        stage in ("review", "verified", "approved", "screened", "reviewed")
        and args.id == state["candidate"],
        "Expected current candidate",
    )
    path = folder(state) / "review"
    safe(str(path.relative_to(ROOT)))
    require(revision(path) == args.id, "Review checkout moved")
    if op in ("verify", "focus"):
        tiered = state.get("budget", {}).get("focus")
        if op == "verify" and args.overlap is not None:
            require(
                tiered and stage == "screened" and args.overlap == review_id(state),
                "Overlap requires the current focused review ID",
            )
            state["parallel_review"] = args.overlap
        if op == "focus":
            require(
                tiered and stage == "review",
                "Focus requires a new draft and configured budget.focus",
            )
        elif tiered:
            require(stage == "reviewed" or args.overlap, "Run focus and independent review first")
            require(screen_current(state, path), "Focus evidence changed. Stop and reconcile.")
            require(not args.require_case, "Set additional cases before focused review")
        # Rechecking a frozen candidate can loop even without a spending budget.
        require_regressions(state, args.require_case)
        if args.decision_ref is not None:
            identifier(args.decision_ref)
        tried = state.setdefault("full_tried", {})
        decisions = tried.setdefault(op, [])
        if decisions:
            require(
                args.decision_ref and args.decision_ref not in decisions,
                "Repeated execution paused. Diagnose before requesting an engineer decision.",
            )
        decisions.append(args.decision_ref)
        if stage != "reviewed":
            state.pop("decision", None)
        state.pop("evidence", None)
        state["pending"] = secrets.token_hex(16)
        record(state, "verifying")
    elif op in ("brief", "review"):
        require(
            stage in ("verified", "screened"), "Run the gate first on a candidate awaiting review"
        )
        if op == "brief":
            return review_brief(state, path)
        record_review(state, args.payload, args.reviewer, args.check_only)
    else:
        require(stage == "approved", "A passing independent review is required")
        require(state["decision"].get("review_id") == review_id(state), "Review expired")
        with file_lock(safe(str(path.relative_to(ROOT)) + "/.forge/local/gate.lock"), "Gate"):
            check_evidence(state, path)
            require(
                revision(path) == args.id and revision(ROOT) == state["origin"],
                "Review checkout or base moved during acceptance",
            )
            unchanged_target(state)
            return advance(state, marker, args.id)
    return state


def advance(state: Data, marker: Path, candidate: str) -> Data:
    completed = dict(packets=state["packets"])
    state["accepted"].append(
        dict(
            wave=state["wave"],
            revision=candidate,
            decision=state["decision"],
            evidence=state["evidence"],
        )
    )
    if len(state["accepted"]) == len(state["waves"]):
        record(state, "complete")
        if "budget" in state:
            budget.resolve(state)
        marker.unlink()
    else:
        state.pop("rejected_tree", None)
        state["base"] = candidate
        state["attempt"] = 1
        dispatch(state)
    activity(completed, "accepted")
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    order = sub.add_parser(
        "order", help="Analyze a proposed graph from stdin, without a checkout or execution"
    )
    inspect = sub.add_parser("preview", help="Read phase JSON from stdin without dispatch")
    for view in (order, inspect):
        view.add_argument(
            "--compare", action="store_true", help="Suggest a shorter equal-priority order"
        )
    status = sub.add_parser("status", help="Read last local checkpoint")
    details = status.add_mutually_exclusive_group()
    details.add_argument("--full", action="store_true", help="Include graph and current details")
    details.add_argument("--packet", metavar="TASK", help="Read one active assignment")
    for op, ident in (
        ("start", "preview"),
        ("signal", "wave"),
        ("inbox", "wave"),
        ("replan", "wave"),
        ("collect", "wave"),
        ("focus", "candidate"),
        ("meter", "run"),
        ("verify", "candidate"),
        ("brief", "candidate"),
        ("review", "candidate"),
        ("accept", "candidate"),
        ("retry", "wave"),
        ("abort", "run"),
    ):
        command = sub.add_parser(op)
        command.add_argument("id", metavar=ident.upper())
        if op not in ("signal", "inbox", "brief"):
            command.add_argument(
                "--full", action="store_true", help="Include scheduling diagnostics"
            )
        if op in ("signal", "inbox"):
            command.add_argument("task")
        if op == "inbox":
            command.add_argument(
                "--received",
                nargs=2,
                metavar=("ROUTE", "TOKEN"),
                help="Acknowledge a native notice from the recipient worktree (direct or relay)",
            )
        if op == "replan":
            command.add_argument("--preview", required=True)
        if op in ("collect", "retry", "abort", "replan"):
            command.add_argument("--stopped", action="store_true", required=True)
        if op in ("start", "verify", "focus"):
            command.add_argument(
                "--decision-ref", help="New engineer decision ID before re-opening a finding"
            )
        if op == "meter":
            for metric in budget.COUNTERS:
                command.add_argument("--" + metric, type=float if metric == "usd" else int)
            command.add_argument(
                "--reserve", help="Engineer decision ID releasing remaining reserve"
            )
        if op == "collect":
            command.add_argument(
                "--depends-on",
                nargs=2,
                metavar=("TASK", "PATH"),
                action="append",
                help="New dependency on a project path",
            )
        if op in ("verify", "focus", "retry", "collect"):
            command.add_argument(
                "--require-case",
                nargs=2,
                metavar=("TASK", "ID"),
                action="append",
                help="Retain a regression case for this task and subsequent waves",
            )
        if op in ("verify", "focus"):
            command.add_argument("--execute", action="store_true", required=True)
        if op == "verify":
            command.add_argument(
                "--overlap",
                metavar="REVIEW_ID",
                help="Run the full gate alongside a pending focused review",
            )
        if op == "review":
            command.add_argument("--reviewer", required=True, type=str.strip)
            command.add_argument(
                "--check-only",
                action="store_true",
                help="Validate review input without recording it",
            )
    args = parser.parse_args()
    if args.op != "order":
        require(
            STORE.name == ".forge" and not Path(__file__).absolute().parent.is_symlink(),
            "Use the installed .forge/orchestration.py",
        )
        require(
            not any(
                k in os.environ
                for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR")
            ),
            "Unset Git directory overrides first",
        )
    if args.op in ("order", "preview"):
        spec = read_input()
        graph = plan(spec) if args.op == "order" else preview(spec)
        if args.compare and not graph.get("blocker"):
            compare_order(spec, graph)
        emit(graph)
    elif args.op == "status":
        require(Path.cwd().resolve() == ROOT, "Run from the lead checkout")
        state = load(SLOT)
        if args.packet is not None:
            require(
                state["stage"] == "editing" and args.packet in state["packets"],
                "No active assignment",
            )
            require(revision(ROOT) == state["origin"], "Base or plan changed. Stop workers.")
            unchanged_target(state)
            if "budget" in state:
                budget.guard(state)
            packet = state["packets"][args.packet]
            if state.get("peer"):
                packet["inbox"] = inbox(state, args.packet)
            emit(dict(task=args.packet, wave=state["wave"], packet=packet))
        else:
            emit(summary(state, full=args.full, status=True))
    else:
        if args.op == "review":
            require(
                args.reviewer and args.reviewer.isprintable() and len(args.reviewer) <= 128,
                "Name the independent reviewer",
            )
        if args.op in ("start", "review", "signal", "replan"):
            args.payload = read_input()
        with exclusive() as marker:
            result = operate(args, marker)
        if args.op == "review" and args.check_only:
            emit(dict(valid=True, recorded=False))
            return
        if args.op in ("verify", "focus"):
            result = finish_gate(result, args.op == "focus")
        emit(result if args.op in ("inbox", "signal", "brief") else summary(result, full=args.full))
        if args.op == "review" and result["stage"] not in ("approved", "reviewed"):
            sys.exit(1 if result["stage"] == "revise" else 2)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Blocked: {error}")
