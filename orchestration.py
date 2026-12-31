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
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

sys.dont_write_bytecode = True
from forge import ROOT, STORE, emit, load, profile, require, safe, task_context, unique, write  # noqa: E402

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


def contains(parent: str, child: str) -> bool:
    return child == parent or child.startswith(parent + "/")


def conflict(a: Data, b: Data) -> bool:
    return bool(set(a["locks"]) & set(b["locks"])) or any(
        contains(x.casefold(), y.casefold()) or contains(y.casefold(), x.casefold())
        for x in a["write"]
        for y in b["write"]
    )


def schedule(tasks: Data, slots: int) -> list[list[str]]:
    done: set[str] = set()
    waves = []
    while len(done) < len(tasks):
        batch: list[str] = []
        for name, task in tasks.items():
            if name in done or not done.issuperset(task["after"]):
                continue
            if not any(conflict(task, tasks[other]) for other in batch):
                batch.append(name)
                if len(batch) == slots:
                    break
        require(batch, "Cycle in remaining tasks: " + ", ".join(sorted(tasks.keys() - done)))
        done.update(batch)
        waves.append(batch)
    return waves


def read_input() -> Data:
    value = json.load(sys.stdin, object_pairs_hook=unique)
    require(isinstance(value, dict) and value, "Expected a JSON object on stdin")
    return dict(value)


def preview(spec: Data) -> Data:
    require(set(spec) == {"cap", "tasks"}, "Provide cap and tasks")
    cap, tasks = spec["cap"], spec["tasks"]
    require(type(cap) is int and 2 <= cap <= 4, "Cap 2–4 includes the lead")
    require(isinstance(tasks, dict) and tasks, "Missing tasks")
    project = profile()
    seen: set[str] = set()
    for name, task in tasks.items():
        require(name.lower() not in seen, "Task IDs must be distinct ignoring case")
        seen.add(name.lower())
        task_context(project, name)
        require(
            isinstance(task, dict)
            and {"write"} <= task.keys() <= {"write", "after", "locks", "cases"},
            "Expected write, optional after, locks and cases",
        )
        for key in ("after", "locks", "write", "cases"):
            items = task.setdefault(key, [])
            require(
                isinstance(items, list)
                and all(isinstance(v, str) and v.strip() for v in items)
                and len(set(items)) == len(items),
                f"Invalid {key} for {name}",
            )
        require(set(task["after"]) <= tasks.keys(), f"Unknown dependency for {name}")
        require(task["write"], "Assign a bounded write scope")
        for path in task["write"]:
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
                Path(path).parts[0].casefold() not in PROTECTED
                and not contains(path.casefold(), Path(project["plan"]).as_posix().casefold()),
                f"Protected path: {path}",
            )
    waves = schedule(tasks, cap - 1)
    blocker = None
    try:
        head = revision(ROOT)
        git("var", "GIT_AUTHOR_IDENT")
        git("var", "GIT_COMMITTER_IDENT")
        managed = (
            "project.json",
            "orchestration.py",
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
    except (OSError, ValueError) as error:
        head = ""
        blocker = str(error)
    digest = hashlib.sha256(json.dumps([head, spec]).encode()).hexdigest()
    return dict(
        base=head,
        preview=digest if not blocker else None,
        blocker=blocker,
        waves=waves,
        serialized=[
            [a, b]
            for i, a in enumerate(tasks)
            for b in list(tasks)[i + 1 :]
            if conflict(tasks[a], tasks[b])
        ],
    )


@contextmanager
def exclusive() -> Iterator[Path]:
    """Coordinate cooperating leads, including those in other linked worktrees."""
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir").decode().strip())
    with (common / "forge.lock").open("a+b") as lock:
        if sys.platform == "win32":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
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


def dispatch(state: Data) -> None:
    state["wave"] = secrets.token_hex(8)
    state["packets"] = {}
    for key in ("candidate", "evidence"):
        state.pop(key, None)
    record(state, "preparing")
    for name in state["waves"][len(state["accepted"])]:
        path = folder(state) / ("edit-" + name)
        checkout(path, state["base"])
        state["packets"][name] = dict(
            **state["tasks"][name],
            path=str(path),
            base=state["base"],
            context=task_context(profile(), name),
            wave=state["wave"],
        )
    record(state, "editing")


def snapshot(path: Path, base: str, scope: list[str], temp: Path) -> bytes:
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


def collect(state: Data) -> None:
    base = state["base"]
    with tempfile.TemporaryDirectory() as tmp:
        index = str(Path(tmp) / "combined")
        git("read-tree", base, index=index)
        for name, p in state["packets"].items():
            entries = snapshot(folder(state) / ("edit-" + name), base, p["write"], Path(tmp))
            git("update-index", "-z", "--index-info", index=index, stdin=entries)
        tree = git("write-tree", index=index).decode().strip()
    title = "Forge candidate " + state["wave"] + " " + ", ".join(state["packets"])
    sha = git("commit-tree", tree, "-p", base, "-m", title).decode().strip()
    checkout(folder(state) / "review", sha)
    state["candidate"] = sha
    record(state, "review")


def verify(state: Data, path: Path) -> None:
    state.pop("evidence", None)
    record(state, "review")
    # A later wave must preserve evidence required by every accepted predecessor.
    included = state["waves"][: len(state["accepted"]) + 1]
    cases = sorted(
        {case for batch in included for name in batch for case in state["tasks"][name]["cases"]}
    )
    rc = subprocess.run(
        [
            sys.executable,
            "-B",
            ".forge/forge.py",
            "gate",
            "--execute",
            *["--require-case=" + case for case in cases],
        ],
        cwd=path,
        stdout=sys.stderr,
    ).returncode
    require(rc == 0, "Combined gate failed. Inspect the evidence before retrying.")
    require(revision(path) == state["candidate"], "Gate changed candidate")
    result = json.loads((path / ".forge/local/gate.json").read_text())
    require(result["result"] == "passed" and not result.get("review_intent"), "Incomplete evidence")
    state["evidence"] = result
    record(state, "verified")


def summary(state: Data) -> Data:
    result = {k: v for k, v in state.items() if k not in ("tasks", "packets")}
    result["accepted"] = [a["revision"] for a in state["accepted"]]
    if state["stage"] == "editing":
        result["packets"] = state["packets"]
    elif "candidate" in state:
        result["review"] = str(folder(state) / "review")
        result["tasks"] = list(state["packets"])
    return result


def operate(args: argparse.Namespace, marker: Path) -> Data:
    op = args.op
    if op == "start":
        require(not marker.exists(), "An active run owns this repository")
        spec = read_input()
        plan = preview(spec)
        require(not plan["blocker"], plan["blocker"] or "")
        require(args.id == plan["preview"], "Stale preview. Inspect the new plan.")
        state = dict(
            **spec, **plan, origin=plan["base"], accepted=[], attempt=1, run=secrets.token_hex(8)
        )
        record(state, "starting")
        marker.write_text(str(ROOT))
        dispatch(state)
        return state
    state = load(SLOT)
    require(marker.is_file() and marker.read_text() == str(ROOT), "No active run in this checkout")
    if op == "abort":
        require(args.id == state["run"], "Confirm the active run ID")
        record(state, "aborted")
        marker.unlink()
        return state
    require(
        revision(ROOT) == state["origin"],
        "Base or plan changed. Stop workers, abort and re-preview.",
    )
    stage = state["stage"]
    if op in ("collect", "retry"):
        require(args.id == state.get("wave"), "Stale wave")
        if op == "retry":
            require(stage in ("preparing", "editing", "review", "verified"), "No retryable wave")
            require(state["attempt"] == 1, "Repair limit reached. Escalate.")
            state["attempt"] += 1
            dispatch(state)
        else:
            require(stage == "editing", "No active edit assignments")
            collect(state)
        return state
    require(
        stage in ("review", "verified") and args.id == state["candidate"],
        "Expected current candidate",
    )
    path = folder(state) / "review"
    safe(str(path.relative_to(ROOT)))
    require(revision(path) == args.id, "Review checkout moved")
    if op == "verify":
        verify(state, path)
    else:
        require(stage == "verified", "Run the gate first")
        findings = read_input()
        require(
            findings.keys() == state["packets"].keys()
            and all(isinstance(f, str) and 0 < len(f.strip()) <= 600 for f in findings.values()),
            "Supply a concise independent finding per task",
        )
        state["accepted"].append(
            dict(
                wave=state["wave"],
                revision=args.id,
                reviewer=args.reviewer,
                findings=findings,
                evidence=state["evidence"],
            )
        )
        if len(state["accepted"]) == len(state["waves"]):
            record(state, "complete")
            marker.unlink()
        else:
            state["base"] = args.id
            state["attempt"] = 1
            dispatch(state)
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="op", required=True)
    sub.add_parser("preview", help="Read phase JSON from stdin without dispatch")
    sub.add_parser("status", help="Read last local checkpoint")
    for op, ident in (
        ("start", "preview"),
        ("collect", "wave"),
        ("verify", "candidate"),
        ("accept", "candidate"),
        ("retry", "wave"),
        ("abort", "run"),
    ):
        command = sub.add_parser(op)
        command.add_argument("id", metavar=ident.upper())
        if op in ("collect", "retry", "abort"):
            command.add_argument("--stopped", action="store_true", required=True)
        if op == "verify":
            command.add_argument("--execute", action="store_true", required=True)
        if op == "accept":
            command.add_argument("--reviewer", required=True, type=str.strip)
    args = parser.parse_args()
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
    if args.op == "preview":
        emit(preview(read_input()))
    elif args.op == "status":
        emit(summary(load(SLOT)))
    else:
        if args.op == "accept":
            require(args.reviewer, "Name the independent reviewer")
        with exclusive() as marker:
            emit(summary(operate(args, marker)))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"Blocked: {error}")
