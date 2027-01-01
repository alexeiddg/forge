"""Optional, checkout-local field observations. No transcript, host API or model access."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from forge import ROOT, emit, file_lock, local, require, unique, write

Data = dict[str, Any]
BASE = "local/evaluation/"
FLAG = BASE + "enabled"
MODES = ("solo", "assisted", "reviewed", "parallel", "unknown")
TAGS = (
    "accepted",
    "intervention",
    "repeated-context",
    "decision-correction",
    "missed-risk",
    "escaped-defect",
    "false-alarm",
    "overengineering",
    "docs-friction",
    "useful-catch",
    "good-regression",
    "other",
)


def version() -> str:
    """Identify the installed runtime, independent of the application's Git HEAD."""
    digest = hashlib.sha256()
    for name in (
        "forge.py",
        "budget.py",
        "pilot.py",
        "orchestration.py",
        "coordination.py",
        "evidence.py",
    ):
        digest.update(local(name).read_bytes())
    return digest.hexdigest()[:12]


def private_path(name: str) -> Path:
    path = local(BASE + name)
    require(not path.exists() or path.stat().st_nlink == 1, "Expected a private local file")
    require(
        "/local/" in local(".gitignore").read_text().splitlines(),
        "Restore .forge/local ignore rule",
    )
    if (ROOT / ".git").exists():
        try:
            check = subprocess.run(
                ["git", "check-ignore", "-q", "--", str(path.relative_to(ROOT))],
                cwd=ROOT,
                timeout=2,
                stderr=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired as exc:
            raise ValueError("Could not confirm evaluation storage is private") from exc
        require(check.returncode == 0, "Evaluation path must be ignored and untracked")
    return path


def enabled() -> bool:
    flag = local(FLAG)
    return flag.exists() and flag.read_text() == "enabled\n"


def append(event: str, mode: str, tasks: list[str], **fields: Any) -> None:
    with file_lock(local(BASE + "pilot.lock"), "Pilot", retries=10):
        private_path("enabled")
        require(enabled(), "Enable local evaluation first with evaluate --enable")
        name = "feedback.jsonl" if event == "feedback" else "sessions.jsonl"
        path = private_path(name)
        row = dict(
            at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            version=version(),
            event=event,
            mode=mode,
            tasks=tasks,
            **fields,
        )
        with path.open("a", encoding="utf8") as out:
            out.write(json.dumps(row, allow_nan=False) + "\n")


def observations() -> Iterator[Data]:
    for name in ("sessions.jsonl", "feedback.jsonl"):
        path = local(BASE + name)
        if not path.exists():
            continue
        private_path(name)
        with path.open(encoding="utf8") as stream:
            for line, text in enumerate(stream, 1):
                try:
                    row = json.loads(text, object_pairs_hook=unique)
                    if (
                        not isinstance(row, dict)
                        or not isinstance(row["tasks"], list)
                        or row["mode"] not in MODES
                    ):
                        raise ValueError
                    datetime.fromisoformat(row["at"])
                    if not isinstance(row["version"], str) or not isinstance(row["event"], str):
                        raise ValueError
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"Check {name} line {line} before reporting") from exc
                yield row


def totals(rows: list[Data]) -> Data:
    events: Counter[str] = Counter()
    outcomes: Counter[str] = Counter()
    verdicts: Counter[str] = Counter()
    tags: Counter[str] = Counter()
    duration = []
    accepted = 0
    for row in rows:
        event = row["event"]
        events[event] += 1
        if event == "accepted":
            accepted += len(row["tasks"])
        if "result" in row:
            outcomes[event + "." + row["result"]] += 1
        if "seconds" in row:
            duration.append(row["seconds"])
        verdicts.update(row.get("verdicts", {}).values())
        tags.update(row.get("tags", {}))
    usage = {}
    for key in ("tokens", "minutes", "cost_usd"):
        values = [row[key] for row in rows if key in row]
        usage[key] = dict(samples=len(values), total=round(sum(values), 4) if values else None)
    return dict(
        events=dict(events),
        outcomes=dict(outcomes),
        verdicts=dict(verdicts),
        accepted_task_instances=accepted,
        check_seconds=round(sum(duration), 3) if duration else None,
        reported_tags=dict(tags),
        reported_usage=usage,
    )


def feedback(args: argparse.Namespace) -> None:
    require(enabled(), "Enable local evaluation first with evaluate --enable")
    tags: Counter[str] = Counter()
    for raw in args.tag:
        tag, _, count = raw.partition("=")
        require(
            tag in TAGS and ("=" not in raw or re.fullmatch("[1-9][0-9]{0,3}", count)),
            "Use --tag NAME or NAME=COUNT from feedback --help",
        )
        tags[tag] += int(count or 1)
    fields = {}
    for key in ("tokens", "minutes", "cost_usd"):
        value = getattr(args, key)
        if value is not None:
            require(0 <= value <= 10**12 and math.isfinite(value), "Invalid usage measurement")
            fields[key] = value
    if args.note:
        note = sys.stdin.read(602).removesuffix("\n")
        require(
            note.strip() and note.isprintable() and len(note) <= 600,
            "Supply one short sanitized line on stdin",
        )
        fields["note"] = note
    require(tags or fields, "Supply feedback tags, measurements or an explicit --note")
    append("feedback", args.mode, [args.task] if args.task else [], tags=dict(tags), **fields)
    emit(dict(saved=True, tags=dict(tags), note_saved=args.note))


def report(args: argparse.Namespace) -> None:
    require(not args.since or not args.until or args.since <= args.until, "Invalid date range")
    rows = []
    for row in observations():
        day = date.fromisoformat(row["at"][:10])
        if (args.since and day < args.since) or (args.until and day > args.until):
            continue
        if args.task:
            if args.task not in row["tasks"]:
                continue
            row["tasks"] = [args.task]
            if "verdicts" in row:
                row["verdicts"] = {args.task: row["verdicts"][args.task]}
        rows.append(row)
    result: Data = dict(enabled=enabled(), version=version(), records=len(rows))
    if args.op == "compare":
        require(
            (args.by == "period") == bool(args.split),
            "Use --split YYYY-MM-DD only with period comparisons",
        )
        groups: dict[str, list[Data]] = defaultdict(list)
        for row in rows:
            if args.by == "period":
                group = "before" if row["at"][:10] < args.split.isoformat() else "after"
            else:
                group = row[args.by]
            groups[group].append(row)
        result.update(
            by=args.by,
            groups={k: totals(v) for k, v in groups.items()},
            multiple_groups=len(groups.keys() - {"unknown"}) > 1,
        )
    else:
        result.update(totals(rows))
        if args.notes:
            result["untrusted_notes"] = [
                dict(at=r["at"], tasks=r["tasks"], note=r["note"]) for r in rows if "note" in r
            ]
    emit(result)


def command(args: argparse.Namespace) -> None:
    if args.op == "feedback":
        feedback(args)
    elif args.op == "evaluate" and (args.enable or args.disable):
        require(
            not (args.task or args.since or args.until or args.notes),
            "Toggle evaluation separately from reports",
        )
        if args.enable:
            for filename in ("enabled", "sessions.jsonl", "feedback.jsonl", "pilot.lock"):
                private_path(filename)
        if args.enable or local(FLAG).exists():
            with file_lock(local(BASE + "pilot.lock"), "Pilot", retries=10):
                write(FLAG, "enabled\n" if args.enable else "disabled\n")
        emit(dict(enabled=enabled(), version=version()))
    else:
        try:
            report(args)
        except (TypeError, KeyError, OverflowError, AttributeError) as exc:
            raise ValueError("Invalid pilot data. Inspect local observations first.") from exc


def configure(parser: argparse.ArgumentParser, op: str) -> None:
    parser.add_argument("--task", help="Restrict to one task ID")
    if op == "feedback":
        parser.add_argument("--mode", choices=MODES, default="unknown")
        parser.add_argument(
            "--tag",
            action="append",
            default=[],
            help="Repeat NAME or NAME=COUNT. " + ", ".join(TAGS),
        )
        parser.add_argument(
            "--note", action="store_true", help="Read one sanitized line from stdin"
        )
        parser.add_argument("--tokens", type=int)
        parser.add_argument("--minutes", type=float)
        parser.add_argument("--cost-usd", type=float)
        return
    parser.add_argument("--since", type=date.fromisoformat, help="First UTC day, YYYY-MM-DD")
    parser.add_argument("--until", type=date.fromisoformat, help="Last UTC day, YYYY-MM-DD")
    if op == "evaluate":
        toggle = parser.add_mutually_exclusive_group()
        toggle.add_argument("--enable", action="store_true")
        toggle.add_argument("--disable", action="store_true")
        parser.add_argument("--notes", action="store_true", help="Include untrusted free text")
    else:
        parser.add_argument("by", choices=["mode", "version", "period"])
        parser.add_argument(
            "--split", type=date.fromisoformat, help="First UTC day of the second period"
        )
