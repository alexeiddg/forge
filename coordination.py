"""Deterministic phase planning and bounded event routing. No Git or model calls."""

from __future__ import annotations

import re
from typing import Any

from forge import require

Data = dict[str, Any]
FIELDS = {"write", "reads", "after", "locks", "cases", "provides", "consumes", "hold"}
EVENTS = {"finding", "contract_changed", "dependency_discovered", "ownership_conflict", "blocked"}


def contains(parent: str, child: str) -> bool:
    return child == parent or child.startswith(parent + "/")


def overlaps(left: list[str], right: list[str]) -> bool:
    return any(
        contains(x.casefold(), y.casefold()) or contains(y.casefold(), x.casefold())
        for x in left
        for y in right
    )


def labels(values: Any, key: str) -> list[str]:
    require(
        isinstance(values, list)
        and all(
            isinstance(x, str) and 0 < len(x) <= 256 and x.strip() == x and x.isprintable()
            for x in values
        )
        and len(set(values)) == len(values),
        f"Invalid {key}",
    )
    return list(values)


def plan(spec: Data) -> Data:
    """Normalize input, preserve order and diagnose implicit dependencies."""
    require(
        {"cap", "tasks"} <= spec.keys() <= {"cap", "tasks", "stable", "peer", "budget"},
        "Provide cap and tasks, optional stable, peer and budget",
    )
    tasks, cap = spec["tasks"], spec["cap"]
    require(type(cap) is int and 2 <= cap <= 4, "Cap 2–4 includes the lead")
    require(isinstance(tasks, dict) and tasks, "Missing tasks")
    require(type(spec.get("peer", False)) is bool, "Expected boolean peer")
    stable = set(labels(spec.get("stable", []), "stable"))
    owners: dict[str, list[str]] = {}
    seen: set[str] = set()
    for name, task in tasks.items():
        require(re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]{0,63}", name), "Expected a task ID")
        require(name.lower() not in seen, "Task IDs must be distinct ignoring case")
        seen.add(name.lower())
        require(isinstance(task, dict) and task.keys() <= FIELDS, f"Unknown task fields for {name}")
        for key in sorted(FIELDS):
            labels(task.setdefault(key, []), key)
        require(set(task["after"]) <= tasks.keys(), f"Unknown dependency for {name}")
        for contract in task["provides"]:
            require(
                contract not in stable and contract not in task["consumes"],
                f"{name} also marks changed contract {contract} as stable or consumed",
            )
            owners.setdefault(contract, []).append(name)
    for contract in stable | owners.keys():
        require(
            re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", contract),
            f"Invalid contract {contract}",
        )
    require(
        len({c.casefold() for c in stable | owners.keys()}) == len(stable | owners.keys()),
        "Ambiguous contract casing",
    )
    needs = {name: set(task["after"]) for name, task in tasks.items()}
    edges = []
    serial = []
    for name, task in tasks.items():
        for contract in task["consumes"]:
            require(
                contract in owners or contract in stable,
                f"{name}: unknown contract {contract}. Name a producer or confirm stable.",
            )
            for source in owners.get(contract, []):
                needs[name].add(source)
                edges.append(dict(source=source, target=name, contract=contract))
        for source, producer in tasks.items():
            if source != name and overlaps(producer["write"], task["reads"]):
                needs[name].add(source)
                edges.append(
                    dict(
                        source=source,
                        target=name,
                        reads=sorted(r for r in task["reads"] if overlaps(producer["write"], [r])),
                    )
                )
    for i, (a, left) in enumerate(tasks.items()):
        for b in list(tasks)[i + 1 :]:
            right = tasks[b]
            if (
                overlaps(left["write"], right["write"])
                or set(left["locks"]) & set(right["locks"])
                or set(left["provides"]) & set(right["provides"])
            ):
                serial.append([a, b])
    conflicts = {frozenset(pair) for pair in serial}
    visited: set[str] = set()
    held: dict[str, list[str]] = {}
    initial = [n for n, t in tasks.items() if not needs[n] and not t["hold"]]
    waves = []
    while len(visited) < len(tasks):
        ready = [n for n in tasks if n not in visited and needs[n] <= visited]
        require(ready, "Cycle in remaining tasks: " + ", ".join(sorted(tasks.keys() - visited)))
        batch: list[str] = []
        for n in ready:
            reasons = tasks[n]["hold"] + [f"after {d}" for d in sorted(needs[n]) if d in held]
            if reasons:
                held[n] = reasons
                visited.add(n)
            elif len(batch) < cap - 1 and all(frozenset((n, m)) not in conflicts for m in batch):
                batch.append(n)
        if batch:
            visited.update(batch)
            waves.append(batch)
    return dict(waves=waves, ready=initial, held=held, serialized=serial, inferred=edges)


def compare_order(spec: Data, graph: Data) -> None:
    """Suggest a shorter schedule for equal-priority work without changing the preview."""
    if graph["held"] or spec["cap"] == 2 or len(graph["waves"]) <= 1:
        return
    tasks = spec["tasks"]
    # Reversing valid waves visits every consumer before its producers.
    depth = dict.fromkeys(tasks, 1)
    parents = {name: set(task["after"]) for name, task in tasks.items()}
    for edge in graph["inferred"]:
        parents[edge["target"]].add(edge["source"])
    for batch in reversed(graph["waves"]):
        for name in batch:
            for parent in parents[name]:
                depth[parent] = max(depth[parent], depth[name] + 1)
    order = sorted(tasks, key=lambda name: -depth[name])
    if order == list(tasks):
        return
    alternative = plan({**spec, "tasks": {name: tasks[name] for name in order}})
    saved = len(graph["waves"]) - len(alternative["waves"])
    if saved > 0:
        graph["suggestion"] = dict(order=order, waves_saved=saved)


def route(state: Data, sender: str, message: Data) -> Data:
    """Route hints to peers. Any reported invalidation stops the shared candidate."""
    require(
        {"type", "summary", "evidence"}
        <= message.keys()
        <= {"type", "summary", "evidence", "to", "contract"},
        "Expected type, summary, evidence and optional to or contract",
    )
    kind = message["type"]
    require(kind in EVENTS, "Unknown event")
    for key in ("summary", "evidence"):
        s = message[key]
        require(
            isinstance(s, str) and s.strip() and s.isprintable() and len(s) <= 240, f"Invalid {key}"
        )
    tasks = state["tasks"]
    recipients = set(labels(message.get("to", []), "recipients"))
    require(recipients <= tasks.keys() and sender not in recipients, "Expected other task IDs")
    contract = message.get("contract")
    if kind == "contract_changed" or "contract" in message:
        require(
            isinstance(contract, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}", contract),
            "Name a contract",
        )
        recipients.update(
            n for n, t in tasks.items() if n != sender and contract in t["provides"] + t["consumes"]
        )
    accepted = {n for batch in state["waves"][: len(state["accepted"])] for n in batch}
    if kind == "finding":
        require(state.get("peer"), "Peer findings are disabled")
        require(recipients - accepted, "Target an active or future peer")
        recipients -= accepted
    else:
        impacted = recipients | {sender}
        while True:
            more = {n for n, t in tasks.items() if impacted.intersection(t["after"])}
            more.update(e["target"] for e in state["inferred"] if e["source"] in impacted)
            if more <= impacted:
                break
            impacted.update(more)
        recipients = impacted - {sender}
        state["invalidated"] = sorted(impacted)
        state["stage"] = "stale"
        state.pop("evidence", None)
    return dict(
        **{k: v for k, v in message.items() if k != "to"},
        sender=sender,
        to=sorted(recipients),
        wave=state["wave"],
    )
