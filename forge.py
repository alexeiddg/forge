"""Forge project checks, workflow settings and resumable task notes."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Iterator

STORE = Path(__file__).resolve().parent
ROOT = STORE.parent
MODES = ("sdd", "formal")


def require(ok: object, reason: str) -> None:
    if not ok:
        raise ValueError(reason)


def safe(name: str) -> Path:
    relative = Path(name)
    require(
        name and not relative.is_absolute() and ".." not in relative.parts,
        "Expected a relative project path",
    )
    path = ROOT
    for part in relative.parts:
        path /= part
        require(not path.is_symlink(), f"Review symlink first: {path}")
    return path


def local(name: str) -> Path:
    path = safe(".forge/" + name)
    require(not path.exists() or path.is_file(), f"Expected regular file: {name}")
    return path


@contextmanager
def file_lock(path: Path, owner: str, retries: int = 0) -> Iterator[None]:
    """Cooperate across CLI processes. Closing the file releases even on interruption."""
    require(not path.is_symlink(), "Expected local lock file")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as lock:
        for attempt in range(retries + 1):
            try:
                if sys.platform == "win32":
                    import msvcrt

                    lock.seek(0)
                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (BlockingIOError, PermissionError):
                if attempt == retries:
                    raise ValueError(
                        f"{owner} busy. Retry this command before continuing."
                    ) from None
                time.sleep(0.05)
        yield


def write(name: str, text: str) -> None:
    path = local(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf8", dir=path.parent, delete=False) as file:
        file.write(text)
    os.replace(file.name, path)


def unique(items: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(items)
    require(len(result) == len(items), "Duplicate JSON key")
    return result


def load(name: str) -> dict[str, Any]:
    data = json.loads(local(name).read_text(encoding="utf8"), object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError(f"Expected object in {name}")
    return data


def profile() -> dict[str, Any]:
    data = load("project.json")
    require(
        data.get("version") == 1
        and "plan" in data
        and (data["plan"] is None or isinstance(data["plan"], str))
        and all(type(data.get(key)) is bool for key in MODES),
        "Invalid project.json",
    )
    return data


def key(name: str) -> str:
    require(re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", name), f"Invalid identifier {name!r}")
    return name


class Outcome(str, Enum):
    OK = "command-passed"
    FAILED = "command-failed"
    BLOCKED = "blocked"
    TIMEOUT = "timeout"


@dataclass(frozen=True)
class Check:
    name: str
    kind: str
    cwd: str
    argv: tuple[str, ...]
    expect: str
    timeout: int

    @classmethod
    def parse(cls, name: str, row: Any) -> "Check":
        fields = {"kind", "cwd", "argv", "expect", "timeout"}
        require(
            isinstance(row, dict) and set(row) == fields,
            f"{name} needs exactly {sorted(fields)}",
        )
        require(
            row["kind"] in ("static", "behavior", "runtime", "formal", "eval"),
            f"Invalid kind for {name}",
        )
        require(isinstance(row["cwd"], str), "Invalid cwd")
        safe(row["cwd"])
        args = row["argv"]
        require(
            isinstance(args, list)
            and args
            and all(isinstance(a, str) and "\x00" not in a for a in args)
            and args[0].strip(),
            f"Invalid argv for {name}",
        )
        require(
            isinstance(row["expect"], str) and row["expect"].strip(),
            "Missing expectation",
        )
        require(
            type(row["timeout"]) is int and 1 <= row["timeout"] <= 3600,
            "Timeout must be 1–3600 seconds",
        )
        return cls(
            key(name),
            row["kind"],
            row["cwd"],
            tuple(args),
            row["expect"],
            row["timeout"],
        )

    def preview(self) -> dict[str, Any]:
        return dict(vars(self))

    def run(self, report: Path | None = None) -> tuple[Outcome, int]:
        try:
            with subprocess.Popen(
                [a.replace("{report}", str(report)) for a in self.argv] if report else self.argv,
                cwd=safe(self.cwd),
                stdin=subprocess.DEVNULL,
                env={**os.environ, "FORGE_REPORT": str(report)} if report else None,
                start_new_session=os.name == "posix",
            ) as proc:
                try:
                    rc = proc.wait(timeout=self.timeout)
                except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
                    try:
                        if os.name == "posix":
                            os.killpg(proc.pid, signal.SIGKILL)
                        else:
                            proc.kill()
                    except ProcessLookupError:
                        pass
                    proc.wait()
                    if isinstance(exc, KeyboardInterrupt):
                        raise
                    return Outcome.TIMEOUT, 124
                return (Outcome.OK if rc == 0 else Outcome.FAILED), rc
        except OSError as exc:
            print(exc, file=sys.stderr)
            return Outcome.BLOCKED, 2


def registry() -> dict[str, Check]:
    data = load("checks.json") if local("checks.json").exists() else {}
    return {name: Check.parse(name, row) for name, row in data.items()}


def revision() -> dict[str, str]:
    def git(*parts: str) -> bytes:
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *parts],
            cwd=ROOT,
            stderr=subprocess.DEVNULL,
            timeout=8,
        )

    try:
        head = git("rev-parse", "--verify", "HEAD").decode().strip()
        branch = git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
        dirty = git("status", "--porcelain=v1", "-z", "--untracked-files=normal")
        return dict(head=head, branch=branch, tree="dirty" if dirty else "clean")
    except (OSError, subprocess.SubprocessError):
        return dict(head="unknown", branch="unknown", tree="unknown")


def read_plan(name: str) -> tuple[str, bytes]:
    path = safe(name)
    require(path.is_file(), "Write the plan first. Expected a regular file in the project.")
    require(
        path.relative_to(ROOT).parts[0].lower() not in (".git", ".forge"),
        "Keep the plan outside Git metadata and the Forge store.",
    )
    content = path.read_bytes()
    require(content.decode("utf-8").strip(), "The plan is empty.")
    return path.relative_to(ROOT).as_posix(), content


def plan_stamp(data: dict[str, Any]) -> dict[str, str] | None:
    name = data["plan"]
    if name is None:
        return None
    try:
        path, content = read_plan(name)
        return dict(path=path, sha256=hashlib.sha256(content).hexdigest())
    except (OSError, ValueError):
        return dict(path=name)  # Never treat two unavailable plans as a match.


def quality_requirements() -> str:
    guide = local("verify.md")
    if not guide.exists():
        return ""
    with guide.open(encoding="utf8") as stream:
        for line in stream:
            if line.rstrip() == "## Quality requirements":
                break
        lines = []
        for line in stream:
            if line.startswith(("# ", "## ")):
                break
            lines.append(line)
    return "".join(lines).strip()


def quality(*, full: bool = False) -> dict[str, Any]:
    """Read project expectations without executing the driver or loading its reports."""
    sys.dont_write_bytecode = True
    import evidence

    result: dict[str, Any] = {"runbook": ".forge/verify.md", "configured": False}
    brief = quality_requirements()
    if brief:
        result["requirements"] = brief[:800]
        if len(brief) > 800:
            result["read_runbook"] = True
    if not local("gate.json").exists():
        return result
    spec = load("gate.json")
    risks = evidence.cases(spec.get("required"))
    decisions = evidence.names(spec["decisions"], "decision paths") if "decisions" in spec else []
    result.update(configured=True, policy=".forge/gate.json")
    if full:
        result.update(required=spec["required"], decisions=decisions)
    else:
        titles = list(risks) if isinstance(spec["required"], dict) else []
        shown: list[str] = []
        for title in titles[:8]:
            if len(title) + sum(map(len, shown)) > 1200:
                break
            shown.append(title)
        result.update(risks=shown, omitted=len(titles) - len(shown))
    return result


def task_context(data: dict[str, Any], task: str) -> dict[str, Any]:
    """Read one uniquely labelled heading, list item or table row."""
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", task), "Expected a task ID")
    require(data["plan"], "Link a plan first")
    path, raw = read_plan(data["plan"])
    lines = raw.decode().splitlines()
    headings: list[tuple[int, int, str]] = []
    items: list[tuple[int, int, str]] = []
    task_prefix = re.compile(
        r"(?:\[[ xX]\]\s+)?(?:\*\*|__|`)?" + re.escape(task) + r"(?:\*\*|__|`)?(?=[:.\s|]|$)"
    )
    fence = ""
    for index, line in enumerate(lines):
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{" + str(len(fence)) + r",}\s*", line):
                fence = ""
        elif marker := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = marker[1]
        elif title := re.match(r" {0,3}(#{1,6})[ \t]+(\S.*)", line):
            headings.append((index, len(title[1]), title[2]))
        elif item := re.match(r"^( *)(?:[-+*]|\d+[.)])[ \t]+(\S.*)", line):
            items.append((index, len(item[1]), item[2]))
        elif row := re.match(r"^ {0,3}\|\s*([^|]+)\|", line):
            items.append((index, -1, row[1].strip()))
    require(not fence, "Check unclosed code fence in plan")
    matches: list[tuple[int, int, int | None]] = [
        (i, level, None) for i, level, text in headings if task_prefix.match(text)
    ]
    matches.extend((i, 7, indent) for i, indent, text in items if task_prefix.match(text))
    require(len(matches) == 1, "Expected one unique task label. Inspect the plan directly.")
    start, depth, indentation = matches[0]
    end = next((i for i, level, _ in headings if i > start and level <= depth), len(lines))
    if indentation is not None:
        if indentation < 0:
            end = start + 1
        else:
            for i in range(start + 1, end):
                if lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) <= indentation:
                    end = i
                    break
    parents: dict[int, str] = {}
    for i, level, label in headings:
        if i > start:
            break
        parents = {k: v for k, v in parents.items() if k < level}
        if i < start:
            parents[level] = label
    section = "\n".join(lines[start:end]).strip()
    require(
        len(section) + sum(map(len, parents.values())) <= 6000,
        "Task exceeds 6000 characters. Choose a smaller heading or inspect the plan directly",
    )
    return dict(
        plan=path,
        sha256=hashlib.sha256(raw).hexdigest(),
        line=start + 1,
        parents=list(parents.values()),
        section=section,
        quality=quality(),
        reminder="Check shared decisions, dependencies and current code separately.",
    )


def resume(slot: str, data: dict[str, Any]) -> int:
    checkpoint = local(slot)
    plan = plan_stamp(data)
    report = dict(current=revision(), plan=plan, checkpoint=checkpoint.exists(), quality=quality())
    if plan is not None and "sha256" not in plan:
        emit(
            dict(
                **report,
                plan_state="unavailable",
                reminder="Review the linked plan path and restore or relink it before resuming.",
            )
        )
        return 2
    if not report["checkpoint"]:
        emit(
            dict(
                **report,
                plan_state="no-checkpoint",
                reminder="No local checkpoint. Recover the milestone, invariant and evidence "
                "from the shared plan and diff. Confirm the assignment.",
            )
        )
        return 0 if plan else 2

    note = checkpoint.read_text(encoding="utf8")
    header = note.split("\n", 3)
    require(len(header) > 2 and header[2].startswith("Checkout "), "Invalid checkpoint header")
    saved = json.loads(header[2].removeprefix("Checkout "))
    require(isinstance(saved, dict) and "plan" in saved, "Invalid checkpoint header")
    if saved["plan"] != plan:
        state = "changed"
    else:
        state = "unchanged" if plan else "unlinked"
    if state == "changed":
        print(f"Plan {state}. Recheck the milestone and evidence before using this checkpoint.")
    print(note)
    emit(
        dict(
            **report,
            plan_state=state,
            reminder="Compare revision, dirty inputs and evidence before continuing.",
        )
    )
    return 0


def emit(data: Any) -> None:
    print(json.dumps(data, ensure_ascii=False, sort_keys=True), flush=True)


def observe(event: str, mode: str, tasks: list[str], **fields: Any) -> None:
    """The local pilot must never change a verification or review outcome."""
    try:
        if not (STORE / "local/evaluation/enabled").exists():
            return
        sys.dont_write_bytecode = True
        import pilot

        if pilot.enabled():
            pilot.append(event, mode, tasks, **fields)
    except (ImportError, OSError, ValueError, subprocess.SubprocessError):
        print("Pilot observation unavailable. Check local evaluation settings.", file=sys.stderr)


def measure(args: argparse.Namespace, result: str, seconds: float) -> None:
    observe(
        args.op,
        "assisted" if args.assisted else "solo",
        [args.task] if args.task else [],
        result=result,
        seconds=round(seconds, 3),
    )


def run_checks(args: argparse.Namespace, data: dict[str, Any]) -> int:
    checks = registry()
    require(len(set(args.names)) == len(args.names), "Duplicate check")
    for name in args.names:
        require(name in checks, f"Unregistered check {name}")
        require(
            not any("{report}" in arg for arg in checks[name].argv),
            "This command needs a fresh report path. Use gate instead.",
        )
        require(
            checks[name].kind != "formal" or data["formal"] or args.formal,
            "Formal mode is off. Use --formal for an explicitly selected task.",
        )
    selected = [checks[name] for name in args.names]
    for item in selected:
        emit(item.preview())
    if not args.execute:
        print("Preview only. Review the commands and project code before --execute.")
        return 0
    worst = 0
    for item in selected:
        before = revision()
        stamp = plan_stamp(data) if args.record else None
        start = time.monotonic()
        outcome, rc = item.run()
        digest = hashlib.sha256(json.dumps(item.preview(), sort_keys=True).encode()).hexdigest()
        record: dict[str, Any] = dict(
            check=item.name,
            kind=item.kind,
            result=outcome.value,
            exit=rc,
            seconds=round(time.monotonic() - start, 3),
            started_at=int(time.time() - (time.monotonic() - start)),
            command_sha256=digest,
            source=before,
            after=revision(),
        )
        if args.record:
            record["plan"] = stamp
        emit(record)
        measure(args, outcome.value, record["seconds"])
        if args.record:
            write(
                "local/checks/" + item.name + ".json",
                json.dumps(record, indent=2) + "\n",
            )
        if outcome != Outcome.OK:
            worst = max(worst, 1 if outcome == Outcome.FAILED else 2)
    return worst


def startup_check(
    spec: dict[str, Any], checks: dict[str, Check], name: str, combined: bool
) -> Check | None:
    startup = None
    if combined or "startup" in spec:
        key_name = spec.get("startup")
        require(
            isinstance(key_name, str)
            and key_name in checks
            and key_name not in (name, spec.get("check")),
            "Combined verification requires a distinct registered startup check in gate.json",
        )
        startup = checks[str(key_name)]
        require(
            startup.kind in ("static", "runtime", "behavior")
            and not any("{report}" in arg for arg in startup.argv),
            "Startup needs a standalone static, runtime or behavior command",
        )
    return startup


def gate(args: argparse.Namespace, data: dict[str, Any]) -> int:
    sys.dont_write_bytecode = True
    import evidence

    start = time.monotonic()
    focus = args.focus
    slot = "local/focus.json" if focus else "local/gate.json"
    if focus:
        require(
            args.execute and args.require_case,
            "Focused checks need execution and specific case IDs",
        )
    if args.execute:
        # An interrupted or blocked retry must not leave yesterday's success visible.
        execution_id = secrets.token_hex(16)
        write(slot, json.dumps(dict(result="incomplete", execution_id=execution_id)))
    spec = load("gate.json")
    fields = {"check", "required", "inputs"}
    require(
        fields <= set(spec) <= fields | {"format", "decisions", "startup"}, "Invalid gate fields"
    )
    fmt = spec.get("format", "json")
    require(fmt in ("json", "junit"), "Expected json or junit")
    risks = evidence.cases(spec["required"])
    extra = evidence.names(args.require_case, "extra case IDs") if args.require_case else []
    required = sorted({case for group in risks.values() for case in group}.union(extra))
    inputs = evidence.names(spec["inputs"], "input paths")
    decisions = evidence.names(spec["decisions"], "decision paths") if "decisions" in spec else []
    checks = registry()
    name = spec["check"]
    require(isinstance(name, str) and name in checks, "Unknown gate check")
    if focus:
        require(focus in checks and focus != name, "Register a distinct focused check")
        name = focus
        risks = {"focus": extra}
        required = sorted(extra)
    startup = startup_check(spec, checks, name, args.combined)
    check = checks[name]
    require(check.kind != "formal" or data["formal"], "Formal mode is off")
    managed = [
        ".forge/" + n
        for n in ("forge.py", "evidence.py", "gate.json", "checks.json", "project.json")
    ]
    before = evidence.fingerprint(inputs + managed, safe)

    def decision_stamp() -> str:
        sources = evidence.fingerprint(decisions, safe)
        return hashlib.sha256((sources + quality_requirements()).encode()).hexdigest()

    intent = decision_stamp()
    plan = plan_stamp(data)
    if args.inspect_report:
        results = evidence.report(safe(args.inspect_report), fmt, unique)
        absent = sorted(set(required) - results.keys())
        failed = [k for k, v in results.items() if v != "passed"]
        emit(
            dict(
                preflight_only=True,
                missing=absent,
                nonpassing=failed[:20],
                observed_count=len(results),
                sample=sorted(results)[:12],
            )
        )
        return int(bool(absent or failed))
    if args.status:
        last = load(slot) if local(slot).exists() else {"result": "unrun"}
        current = last.get("sha256") == before
        aligned = last.get("decisions") == intent
        state = "changed" if last.get("plan") != plan else "unchanged"
        if plan is not None and "sha256" not in plan:
            state = "unavailable"
        reconsider = not aligned or state != "unchanged" or bool(last.get("review_intent"))
        passed = (
            current
            and bool(last.get("execution_id"))
            and last.get("result") == "passed"
            and last.get("cases") == required
            and (startup is None or last.get("startup") == startup.name)
        )
        emit(
            dict(
                last=last,
                inputs_match=current,
                decisions_match=aligned,
                plan_state=state,
                execution_current=passed,
                review_intent=reconsider,
            )
        )
        if args.strict and reconsider:
            return 1
        return 0 if passed and aligned and state != "unavailable" else 1
    require(plan is None or "sha256" in plan, "Linked plan unavailable")
    emit(
        dict(
            command=check.preview(),
            startup=startup.preview() if startup else None,
            required=spec["required"] if not focus else {"focus_only": extra},
            additional=extra,
            inputs=inputs,
            decisions=decisions,
            format=fmt,
        )
    )
    if not args.execute:
        print("Preview only. --execute runs the driver and replaces local gate metadata.")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / ("cases.xml" if fmt == "junit" else "cases.json")
        phase = os.environ.pop("FORGE_PHASE_ATTEMPT", None)
        if startup:
            outcome, rc = startup.run()
            if outcome != Outcome.OK:
                failure = dict(
                    result=outcome.value,
                    failed_step="startup",
                    check=startup.name,
                    exit=rc,
                    execution_id=execution_id,
                )
                write(slot, json.dumps(failure) + "\n")
                emit(failure)
                if not phase:
                    measure(args, outcome.value, time.monotonic() - start)
                return 1 if outcome == Outcome.FAILED else 2
            require(
                evidence.fingerprint(inputs + managed, safe) == before,
                "Startup changed gate inputs. Check its side effects.",
            )
        outcome, rc = check.run(report)
        record: dict[str, Any] = dict(
            execution_id=execution_id,
            result=outcome.value,
            exit=rc,
            sha256=before,
            decisions=intent,
            plan=plan,
            time=int(time.time()),
        )
        if startup:
            record["startup"] = startup.name
        if focus:
            record["focus_only"] = focus
        if phase and re.fullmatch("[0-9a-f]{32}", phase):
            record["phase_attempt"] = phase
        if outcome == Outcome.OK:
            results = evidence.report(report, fmt, unique)
            missing = [case for case in required if results.get(case) != "passed"]
            failed = [case for case in results if results[case] != "passed"]
            if missing or failed:
                gaps = [
                    risk
                    for risk, ids in risks.items()
                    if any(results.get(k) != "passed" for k in ids)
                ]
                if not focus and isinstance(spec["required"], dict):
                    record["missing_outcomes"] = {
                        risk: [
                            role
                            for role, ids in spec["required"][risk].items()
                            if any(results.get(k) != "passed" for k in ids)
                        ]
                        for risk in gaps
                        if isinstance(spec["required"][risk], dict)
                    }
                record.update(
                    result="insufficient",
                    unmatched=missing,
                    nonpassing=failed[:20],
                    nonpassing_count=len(failed),
                    unverified_risks=gaps,
                )
            else:
                record.update(result="passed", cases=required, observed_count=len(results))
        if evidence.fingerprint(inputs + managed, safe) != before:
            record["result"] = "inputs-changed"
        elif decision_stamp() != intent:
            record["result"] = "decisions-changed"
        if plan_stamp(profile()) != plan:
            record["review_intent"] = True
        write(slot, json.dumps(record) + "\n")
        emit(record)
        if not phase:
            measure(args, ("focus-" if focus else "") + record["result"], time.monotonic() - start)
        if outcome in (Outcome.TIMEOUT, Outcome.BLOCKED):
            return 2
        return int(record["result"] != "passed")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="op", required=True)
    sub.add_parser("status", help="Show defaults, revision and check names")
    sub.add_parser(
        "doctor",
        help="Validate recipes and report missing tools without running checks",
    )
    add = sub.add_parser(
        "register", help="Store one reviewed command without running it. Put -- before the command."
    )
    add.add_argument("name")
    add.add_argument("--kind", required=True)
    add.add_argument("--expect", required=True)
    add.add_argument("--cwd", default=".")
    add.add_argument("--timeout", type=int, default=120)
    add.add_argument("--replace", action="store_true")
    add.add_argument("argv", nargs="+")
    sub.add_parser(
        "quality",
        help="Show project risks, required cases and decision paths without running checks",
    )
    context = sub.add_parser("context", help="Read one bounded task section from the linked plan")
    context.add_argument("task")
    plan = sub.add_parser("plan", help="Link a master plan already written in the project")
    plan.add_argument("path", help="Project-relative path to the plan")
    plan.add_argument("--replace", action="store_true", help="Switch away from the current plan")
    mode = sub.add_parser("mode")
    mode.add_argument("option", choices=MODES)
    mode.add_argument("value", choices=["on", "off"])
    run = sub.add_parser(
        "run", help="Preview named checks. Execution and result storage are explicit."
    )
    run.add_argument("names", nargs="+")
    run.add_argument("--execute", action="store_true")
    run.add_argument("--formal", action="store_true", help="Task-scoped opt-in")
    run.add_argument("--record", action="store_true", help="Keep latest metadata per check locally")
    strict = sub.add_parser("gate", help="Preview required cases and declared inputs")
    strict.add_argument(
        "--require-case",
        action="append",
        help="Also require this observed case ID. Repeat for more.",
    )
    strict.add_argument(
        "--strict", action="store_true", help="Fail status on unresolved intent drift"
    )
    strict.add_argument(
        "--focus", help="Run a named subset driver. Never grants full gate evidence."
    )
    strict.add_argument(
        "--combined", action="store_true", help="Require a configured startup check"
    )
    choice = strict.add_mutually_exclusive_group()
    choice.add_argument(
        "--inspect-report",
        metavar="PATH",
        help="Check case IDs in an existing local report without recording evidence",
    )
    choice.add_argument(
        "--execute", action="store_true", help="Run and replace local gate evidence"
    )
    choice.add_argument(
        "--status", action="store_true", help="Compare last result with current inputs"
    )
    for check_parser in (strict, run):
        check_parser.add_argument("--task", help="Optional task ID for local evaluation")
        check_parser.add_argument(
            "--assisted", action="store_true", help="Label a check with read-only assistance"
        )
    pilots = ("evaluate", "feedback", "compare")
    for op in pilots:
        action = sub.add_parser(op, help="Optional local field evaluation")
        if sys.argv[1:2] == [op]:
            sys.dont_write_bytecode = True
            import pilot

            pilot.configure(action, op)
    view = sub.add_parser("map", help="Inventory project paths or check a named system map")
    view.add_argument("name", nargs="?")
    view.add_argument("--render", action="store_true", help="Write a reviewed local HTML snapshot")
    for op in ["save", "resume"]:
        action = sub.add_parser(op)
        action.add_argument("--stream", default="latest")
        if op == "save":
            for field in ["task", "result", "next"]:
                action.add_argument("--" + field, required=True)
    args = p.parse_args()
    require(
        STORE.name == ".forge" and not Path(__file__).absolute().parent.is_symlink(),
        "Run the installed .forge/forge.py from the application.",
    )
    data = profile()
    if args.op in (*pilots, "run", "gate") and args.task is not None:
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.task), "Use a short task ID")
    if args.op in pilots:
        pilot.command(args)
        return 0
    if args.op == "quality":
        emit(quality(full=True))
        return 0
    if args.op == "context":
        emit(task_context(data, args.task))
        return 0
    if args.op == "gate":
        require(not args.strict or args.status, "Use --strict with --status")
        if args.execute:
            with file_lock(local("local/gate.lock"), "Gate"):
                return gate(args, data)
        return gate(args, data)
    if args.op == "map":
        sys.dont_write_bytecode = True
        import system_map as maps

        if args.name is None:
            require(not args.render, "Choose a map to render")
            folder = safe(".forge/local/maps")
            names = sorted(
                f.stem for f in folder.glob("*.json") if not f.is_symlink() and f.is_file()
            )
            emit(
                dict(
                    **maps.inventory(ROOT),
                    local_maps=names[:40],
                    omitted_maps=max(0, len(names) - 40),
                )
            )
            return 0
        base = "local/maps/" + key(args.name)
        spec = load(base + ".json")
        recipes = {name: check.preview() for name, check in registry().items()}
        snapshot = maps.resolve_map(spec, safe, recipes)
        template = local("map.html").read_text(encoding="utf8")
        output = base + ".html"
        if args.render:
            snapshot["revision"] = revision()
            write(output, maps.render(template, snapshot))
            emit(dict(snapshot=".forge/" + output, revision=snapshot["revision"]))
            return 0
        changes = maps.compare(template, local(output).read_text(encoding="utf8"), snapshot)
        emit(
            dict(
                state="stale" if changes else "references-match",
                changed=changes,
                rendered_at=snapshot["revision"],
                current=revision(),
            )
        )
        return int(bool(changes))
    if args.op == "register":
        checks = registry()
        row = dict(
            kind=args.kind, expect=args.expect, cwd=args.cwd, timeout=args.timeout, argv=args.argv
        )
        check = Check.parse(args.name, row)
        require(
            args.replace or args.name not in checks or checks[args.name] == check,
            "Existing check differs. Review and use --replace only for intentional changes.",
        )
        saved = load("checks.json") if local("checks.json").exists() else {}
        saved[args.name] = row
        write("checks.json", json.dumps(saved, indent=2) + "\n")
        emit(check.preview())
    elif args.op == "plan":
        relative, _ = read_plan(args.path)
        if data["plan"] != relative:
            require(
                data["plan"] is None or args.replace,
                "A plan is already linked. Review it before switching with --replace.",
            )
            data["plan"] = relative
            write("project.json", json.dumps(data, indent=2) + "\n")
        emit(profile())
    elif args.op == "mode":
        data[args.option] = args.value == "on"
        write("project.json", json.dumps(data, indent=2) + "\n")
        emit(profile())
    elif args.op == "status":
        emit(dict(project=data, source=revision(), checks=list(registry())))
    elif args.op == "doctor":
        checks = registry()
        issues = []
        if not checks:
            issues.append(
                "No registered checks. Review verify.md and register one repeatable command."
            )
        for check in checks.values():
            path = safe(check.cwd)
            command = check.argv[0]
            target = str(path / command) if os.path.dirname(command) else command
            if not path.is_dir() or not shutil.which(target):
                issues.append(f"{check.name}: unavailable working directory or executable")
        emit(dict(issues=issues, registered=len(checks), executed=False))
        return 2 if issues else 0
    elif args.op == "run":
        return run_checks(args, data)
    else:
        slot = "local/" + key(args.stream) + ".md"
        if args.op == "save":
            for field in [args.task, args.result, args.next]:
                require(
                    field.strip()
                    and len(field) <= 1000
                    and "\n" not in field
                    and "\r" not in field,
                    "Use a short single line per field",
                )
            stamp = plan_stamp(data)
            require(
                stamp is None or "sha256" in stamp,
                "Review the unavailable linked plan before saving.",
            )
            checkout = dict(**revision(), plan=stamp)
            write(
                slot,
                f"# {args.task}\n\nCheckout {json.dumps(checkout)}\n\nResult — {args.result}\n\nNext — {args.next}\n",
            )
        else:
            return resume(slot, data)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError) as error:
        print(f"Blocked: {error}", file=sys.stderr)
        sys.exit(2)
