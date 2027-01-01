"""Reprice the published writer sample in relative token units, without model calls."""

import argparse
import csv
import io
import json
from itertools import product
from pathlib import Path

from compare import compare

BASE = "3792c5a"
CANDIDATE = "3b788df"


def weight(row, premium):
    if row["model"] not in ("sol", "astra"):
        raise ValueError("Unknown model")
    units = 20 * int(row["uncached"]) + int(row["cached"]) + 100 * int(row["output"])
    return units * (premium if row["model"] == "astra" else 1)


def paired(rows, column, before, after, premium):
    data = io.StringIO()
    writer = csv.writer(data)
    writer.writerow(["case", "repeat", "arm", "passed", "cost", "seconds"])
    for row in rows:
        key = row[column]
        if key not in (before, after):
            continue
        arm = "before" if key == before else "after"
        cost = weight(row, premium)
        group = "/".join(
            [row["case"]] + [row[col] for col in ["revision", "model", "effort"] if col != column]
        )
        writer.writerow([group, row["repeat"], arm, row["passed"], cost, row["seconds"]])
    data.seek(0)
    return compare(data)["overall"]


def coordination(premium):
    with Path(__file__).with_name("coordination.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    by_id = {r["id"]: r for r in rows}
    expected = {
        f"{prefix}{i:02d}"
        for prefix, numbers in (
            ("d", range(1, 5)),
            ("w", range(1, 5)),
            ("h", range(11, 19)),
            ("s", range(1, 3)),
        )
        for i in numbers
    }
    if set(by_id) != expected or len(rows) != len(expected):
        raise ValueError("Incomplete coordination sample")
    leads = [
        dict(r, passed=int(r["technical_pass"] == "1" and r["scope"] == "no_known_breach"))
        for r in rows
        if r["case"] == "lead"
    ]

    def contrast(before, after):
        def change(metric):
            return (
                sum(metric(by_id[k]) for k in after) / sum(metric(by_id[k]) for k in before) - 1
            ) * 100

        return {
            "cost_per_attempt": change(lambda r: weight(r, premium)),
            "seconds_per_attempt": change(lambda r: float(r["seconds"])),
        }

    economical = ["d01", "w01", "d04", "w04"]
    mixed = ["d02", "w02", "d03", "w03"]
    solo = ["s01", "s02"]
    return {
        "lead_discovery": paired(leads, "revision", BASE, CANDIDATE, premium),
        "economical_team_vs_mixed_pct": contrast(mixed, economical),
        "solo_vs_economical_team_pct": contrast(economical, solo),
        "solo_vs_mixed_pct": contrast(mixed, solo),
    }


def holdout(premium):
    with Path(__file__).with_name("batch.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    expected = set(product(("1", "2"), ("sol", "astra"), (BASE, CANDIDATE)))
    expected.update(product(("3", "4", "5"), ("sol",), (BASE, CANDIDATE)))
    if (
        len(rows) != len(expected)
        or {(r["repeat"], r["model"], r["revision"]) for r in rows} != expected
    ):
        raise ValueError("Incomplete batch sample")
    first = [r for r in rows if r["repeat"] in ("1", "2")]
    repeat = [r for r in rows if r["repeat"] in ("3", "4", "5")]
    return {
        "batch_replication": paired(repeat, "revision", BASE, CANDIDATE, premium),
        "batch_discovery": paired(first, "revision", BASE, CANDIDATE, premium),
        "batch_sol": paired(first, "model", "astra", "sol", premium),
    }


def transfer(premium):
    with Path(__file__).with_name("fresh.csv").open(newline="") as f:
        rows = [dict(r, effort="medium") for r in csv.DictReader(f)]
    expected = set(
        product(
            ("delivery", "stock", "override", "tariff"),
            ("1", "2"),
            ((BASE, "sol"), (CANDIDATE, "sol"), (CANDIDATE, "astra")),
        )
    )
    observed = {(r["case"], r["repeat"], (r["revision"], r["model"])) for r in rows}
    if observed != expected or len(rows) != len(expected):
        raise ValueError("Incomplete transfer sample")
    return {
        "fresh_discovery": paired(
            [r for r in rows if r["model"] == "sol"], "revision", BASE, CANDIDATE, premium
        ),
        "fresh_sol": paired(
            [r for r in rows if r["revision"] == CANDIDATE], "model", "astra", "sol", premium
        ),
    }


def regression_strength(premium):
    from repairs import FAULTS as faults

    with Path(__file__).with_name("strength.csv").open(newline="") as f:
        rows = [dict(r, effort="medium", revision=r["arm"], model="sol") for r in csv.DictReader(f)]
    expected = set(
        product(("digest", "stock", "tariff"), ("1", "2", "3", "4"), ("before", "after"))
    )
    if {(r["case"], r["repeat"], r["arm"]) for r in rows} != expected or len(rows) != len(expected):
        raise ValueError("Incomplete regression study")
    result = {"strength_behavior": paired(rows, "revision", "before", "after", premium)}
    for row in rows:
        targets = {fault[0] for fault in faults[row["case"]]}
        caught = row["caught"].split()
        if not set(caught) <= targets or len(set(caught)) != len(caught):
            raise ValueError("Invalid or unscored fault set")
        row["passed"] = int(row["passed"] == "1" and set(caught) == targets)
    result["strength_full"] = paired(rows, "revision", "before", "after", premium)
    return result


def backlog_study(premium):
    from backlog.lab import FAULTS as tickets
    from repairs import FAULTS as anchors

    groups = {"anchor": ("stock", "tariff", "digest"), "backlog": tuple(tickets)}
    expected = set()
    for group, cases in groups.items():
        rounds = ("1", "2", "3") if group == "backlog" else ("1", "2")
        expected.update(product([group], cases, rounds, ["writer"], ["before", "after"]))
        expected.update(product([group], cases, ("1", "2"), ["setup"], ["after"]))
    with (Path(__file__).parent / "backlog/trials.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    slots = {(r["group"], r["case"], r["repeat"], r["role"], r["arm"]) for r in rows}
    if slots != expected or len(rows) != len(expected) or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Incomplete backlog study")
    for row in rows:
        targets = {item[0] for item in (anchors | tickets)[row["case"]]}
        caught = row["caught"].split()
        valid = all(row[key] == "1" for key in ("host", "scope", "technical"))
        if caught != ["unscored"] and (
            not set(caught) <= targets or len(set(caught)) != len(caught)
        ):
            raise ValueError("Invalid backlog detections")
        if int(row["accepted"]) != valid or int(row["full"]) != (valid and set(caught) == targets):
            raise ValueError("Inconsistent backlog result")
    result = {}
    for group in [*groups, "combined"]:
        writers = [
            dict(r, effort="medium", revision=r["arm"], model="sol")
            for r in rows
            if r["role"] == "writer" and group in ("combined", r["group"])
        ]
        for measure in ("accepted", "full"):
            result[f"{group}_{measure}"] = paired(
                [dict(r, passed=r[measure]) for r in writers],
                "revision",
                "before",
                "after",
                premium,
            )
    return result


def report(premium):
    with (Path(__file__).with_name("writers.csv")).open(newline="") as f:
        rows = list(csv.DictReader(f))
    expected = set(
        product(
            ("ledger", "relay"),
            ("1", "2"),
            ("sol", "astra"),
            (BASE, CANDIDATE, "refined"),
            ("medium",),
        )
    )
    expected.update(product(("ledger", "relay"), ("1", "2"), ("astra",), (CANDIDATE,), ("xhigh",)))
    actual = {(r["case"], r["repeat"], r["model"], r["revision"], r["effort"]) for r in rows}
    if actual != expected or len(rows) != len(expected):
        raise ValueError("Writer sample differs from planned trials")
    fixed = [r for r in rows if r["effort"] == "medium" and r["revision"] in (BASE, CANDIDATE)]
    discovery = [r for r in rows if r["revision"] == CANDIDATE and r["model"] == "astra"]
    followup = [
        r for r in rows if r["effort"] == "medium" and r["revision"] in (CANDIDATE, "refined")
    ]
    return {
        **coordination(premium),
        **holdout(premium),
        **transfer(premium),
        **regression_strength(premium),
        **backlog_study(premium),
        "discovery": paired(fixed, "revision", BASE, CANDIDATE, premium),
        "sol": paired(fixed, "model", "astra", "sol", premium),
        "xhigh": paired(discovery, "effort", "medium", "xhigh", premium),
        "wording": paired(followup, "revision", CANDIDATE, "refined", premium),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--premium", type=int, choices=(1, 2, 4), default=4)
    print(json.dumps(report(p.parse_args().premium), indent=2))
