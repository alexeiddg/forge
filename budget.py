"""Opt-in limits for one reviewable wave. Host counters are reported, never inferred."""

from __future__ import annotations

import argparse
import json
import math
import time
from typing import Any

from coordination import overlaps
from forge import key, load, local, registry, require, safe, write

Data = dict[str, Any]
STOPS = "local/tripwires.json"
COUNTERS = ("agents", "tokens", "usd")


def validate(spec: Data, waves: list[list[str]]) -> None:
    limits = spec["budget"]
    required = {"finding", "bar", "minutes", "agents"}
    require(
        isinstance(limits, dict)
        and required
        <= limits.keys()
        <= required | {"tokens", "usd", "focus", "target", "tripwire", "review_base"},
        "Budget needs finding, bar, minutes and agents",
    )
    require(
        len(waves) == 1 and len(waves[0]) <= 3,
        "Budget covers one wave with at most three tasks. Split the backlog.",
    )
    key(limits["finding"])
    bar = limits["bar"]
    require(
        isinstance(bar, str) and bar.isprintable() and bar.strip() and len(bar) <= 300,
        "State a bounded, observable review bar",
    )
    require(type(limits.get("tripwire", False)) is bool, "Expected boolean tripwire")
    for name in (*COUNTERS, "minutes"):
        if name in limits:
            amount = limits[name]
            require(
                type(amount) in ((int, float) if name == "usd" else (int,))
                and 0 < amount <= 10**12,
                f"Invalid limit for {name}",
            )
    for task in spec["tasks"].values():
        require(
            all(not safe(p).is_dir() for p in task["write"]),
            "Bounded work needs file ownership, not directories",
        )
    if "focus" in limits:
        check = key(limits["focus"])
        require(
            check in registry() and check != load("gate.json").get("check"),
            "Register a distinct focus check",
        )
        require(
            all(task["cases"] for task in spec["tasks"].values()),
            "Each focused task needs observed case IDs",
        )


def stops() -> Data:
    return load(STOPS) if local(STOPS).exists() else {}


def stop(state: Data, rows: Data) -> None:
    """Remember only rejected owners. A task or budget rename must not reopen them."""
    paused = stops()
    finding = state["budget"]["finding"]
    paths = set(paused.get(finding, []))
    for task, row in rows.items():
        if row["verdict"] != "PASS":
            paths.update(state["tasks"][task]["write"])
    paused[finding] = sorted(paths)
    write(STOPS, json.dumps(paused))


def check_scope(spec: Data) -> None:
    for finding, paths in stops().items():
        if any(overlaps(t["write"], paths) for t in spec["tasks"].values()):
            require(
                spec.get("budget", {}).get("finding") == finding,
                f"Stopped tripwire {finding}. Reopen the original finding with a new engineer decision.",
            )


def resolve(state: Data) -> None:
    paused = stops()
    finding = state["budget"]["finding"]
    if finding in paused and state["meter"]["decision"]:
        covered = [p for t in state["tasks"].values() for p in t["write"]]
        paused[finding] = [p for p in paused[finding] if not overlaps([p], covered)]
        if not paused[finding]:
            del paused[finding]
        write(STOPS, json.dumps(paused))


def begin(state: Data, decision: str | None) -> None:
    limits = state["budget"]
    path = "local/findings/" + limits["finding"] + ".json"
    old = load(path) if local(path).exists() else {}
    decisions = old.get("decisions", [])
    if old or limits["finding"] in stops():
        require(
            decision and decision not in decisions,
            "Finding already attempted. Stop for an engineer decision before restarting.",
        )
    if decision is not None:
        decisions.append(key(decision))
    write(path, json.dumps(dict(run=state["run"], decisions=decisions)))
    state["meter"] = dict(started=time.time(), used={}, decision=decision)


def progress(state: Data, *, retry: bool = False) -> Data:
    meter = state["meter"]
    limits = state["budget"]
    used = dict(meter["used"], minutes=round(max(0, time.time() - meter["started"]) / 60, 2))
    cap = {k: limits[k] for k in (*COUNTERS, "minutes") if k in limits}
    threshold = 1 if meter.get("reserve") else 0.7
    pause = [k for k in cap if used.get(k, 0) >= cap[k] * threshold]
    # Finishing the mandatory local gate after review launches no further agents.
    if (
        not retry
        and state["stage"] == "reviewed"
        and "agents" in pause
        and used["agents"] <= cap["agents"]
    ):
        pause.remove("agents")
    return dict(
        used=used,
        limits=cap,
        unknown=sorted((cap.keys() - used.keys()) | set(meter.get("refresh", []))),
        pause=pause,
        threshold=threshold,
    )


def update(state: Data, args: argparse.Namespace) -> None:
    meter = state["meter"]
    used = meter["used"]
    for name in COUNTERS:
        amount = getattr(args, name)
        if amount is not None:
            require(
                name in state["budget"]
                and used.get(name, 0) <= amount <= 10**12
                and math.isfinite(amount),
                f"Report cumulative, nondecreasing {name} against a declared limit",
            )
            used[name] = amount
            if name in meter.get("refresh", []):
                meter["refresh"].remove(name)
    if args.reserve:
        require(
            progress(state)["pause"] and not meter.get("reserve"),
            "Reserve only available at first pause",
        )
        meter["reserve"] = key(args.reserve)


def checkpoint(state: Data) -> None:
    """A paid edit or review makes the previous host readings stale."""
    if "budget" in state:
        state["meter"]["refresh"] = [k for k in COUNTERS if k in state["budget"]]


def guard(state: Data, *, retry: bool = False) -> None:
    report = progress(state, retry=retry)
    require(not report["pause"], "Budget pause. Inspect status and escalate before more work.")
    require(not report["unknown"], "Report host counters with meter before spending more")
