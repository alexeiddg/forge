"""Reproduce the three-arm comparison from aggregate session records. No model calls."""

import csv
import json
from pathlib import Path
from statistics import median

from backlog import lab
from ratios import paired, weight
from repairs import FAULTS

ROOT = Path(__file__).parent / "comparison"
ARMS = ("old", "updated", "hybrid")
CASES = ("reserve", "labels", "materials", "stock", "feed", "mirror", "windows", "tariff")


def schedule():
    for block, (role, rep) in enumerate(
        [("writer", 1), ("setup", 1), ("writer", 2), ("writer", 3)]
    ):
        for offset in range(3):
            for i, case in enumerate(CASES if block % 2 == 0 else reversed(CASES)):
                arm = ARMS[(i + offset + (0, 1, 1, 2)[block]) % 3]
                yield case, role, str(rep), arm


def read(name):
    with (ROOT / f"{name}.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def validate(rows):
    for i, (row, planned) in enumerate(zip(rows, schedule(), strict=True), 1):
        case = row["case"]
        if (
            row["id"] != f"r{i:02d}"
            or tuple(row[k] for k in ("case", "role", "repeat", "arm")) != planned
        ):
            raise ValueError(f"Bad assignment at row {i}")
        expected = {fault[0] for fault in (FAULTS | lab.TICKETS)[case]}
        observed = row["caught"].split()
        if observed != ["unscored"] and (
            not set(observed) <= expected or len(set(observed)) != len(observed)
        ):
            raise ValueError("Unknown or repeated detection")
        accepted = all(row[k] == "1" for k in ("host", "scope", "technical"))
        if int(row["accepted"]) != accepted or int(row["full"]) != (
            accepted and set(observed) == expected
        ):
            raise ValueError("Invalid technical score")
        if not float(row["seconds"]) > 0 or any(
            int(row[k]) < 0 for k in ("uncached", "cached", "output")
        ):
            raise ValueError("Invalid usage or duration")
        row.update(model="sol", effort="medium", revision=row["arm"])


def totals(rows):
    durations = [float(r["seconds"]) for r in rows]
    return dict(
        n=len(rows),
        accepted=sum(int(r["accepted"]) for r in rows),
        full=sum(int(r["full"]) for r in rows),
        caught=sum(len(r["caught"].split()) for r in rows if r["caught"] != "unscored"),
        unscored=sum(r["caught"] == "unscored" for r in rows),
        units=sum(weight(r, 1) for r in rows),
        seconds=round(sum(durations), 3),
        median_seconds=median(durations),
        max_seconds=max(durations),
    )


def change(a, b):
    return 100 * (b / a - 1) if a else None


def efficiency(before, after):
    result = {}
    for key in ("units", "seconds"):
        prior = before[key]
        current = after[key]
        result[key] = change(prior, current)
        for bar in ("accepted", "full"):
            result[f"{key}_per_{bar}"] = (
                change(prior / before[bar], current / after[bar])
                if before[bar] and after[bar]
                else None
            )
    return result


def compare(rows, base):
    comparison = {}
    for role in ("writer", "setup"):
        group = [r for r in rows if r["arm"] in (base, "hybrid") and r["role"] == role]
        comparison[role] = {}
        for key in ("accepted", "full"):
            comparison[role][key] = paired(
                [dict(r, passed=r[key]) for r in group], "revision", base, "hybrid", 1
            )

    # All trials use identical per-case counts, including the eight setups.
    def summary(arm, omit=None):
        return totals([r for r in rows if r["arm"] == arm and r["case"] != omit])

    result = efficiency(summary(base), summary("hybrid"))
    comparison["combined_change_pct"] = {k: result[k] for k in ("units", "seconds")}
    ranges = [efficiency(summary(base, c), summary("hybrid", c)) for c in CASES]
    comparison["omit_one_task_range_pct"] = {
        k: [min(v[k] for v in ranges), max(v[k] for v in ranges)] for k in ("units", "seconds")
    }
    return comparison


def diagnostics(rows):
    lookup = {r["id"]: r for r in rows}
    probes = read("probes")
    extra = read("extra")
    cross = read("cross")

    def gate_summary(arm):
        installs = [r for r in probes if r["arm"] == arm]
        checks = [r for r in cross if r["arm"] == arm]
        available = [r for r in checks if r["clean"] == "1"]
        return dict(
            probes={
                k: sum(int(r[k]) for r in installs)
                for k in ("discovered", "configured", "blocked", "early")
            },
            pairs=len(checks),
            valid_controls=len(available),
            all_targets=sum(len(r["caught"].split()) == 3 for r in available),
            accepted_rejected=sum(
                lookup[r["writer"]]["accepted"] == "1" and r["submitted"] != "passed"
                for r in checks
            ),
            rejected_passed=sum(
                lookup[r["writer"]]["accepted"] == "0" and r["submitted"] == "passed"
                for r in checks
            ),
            extra={
                role: sum(
                    int(r["caught"])
                    for r in extra
                    if lookup[r["id"]]["arm"] == arm and lookup[r["id"]]["role"] == role
                )
                for role in ("writer", "setup")
            },
        )

    return {arm: gate_summary(arm) for arm in ARMS}


def report():
    rows = read("trials")
    validate(rows)
    return dict(
        roles={
            role: {
                arm: totals([r for r in rows if r["arm"] == arm and r["role"] == role])
                for arm in ARMS
            }
            for role in ("writer", "setup")
        },
        tasks={
            c: {
                a: totals(
                    [r for r in rows if r["arm"] == a and r["role"] == "writer" and r["case"] == c]
                )
                for a in ARMS
            }
            for c in CASES
        },
        vs={arm: compare(rows, arm) for arm in ARMS[:-1]},
        checks=diagnostics(rows),
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
