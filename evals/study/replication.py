"""Validate and compare the paired repair and setup study without invoking a model."""

import argparse
import csv
import json
from pathlib import Path
from statistics import median

from backlog import lab
from ratios import paired, weight
from repairs import FAULTS

ROOT = Path(__file__).parent / "replication"
CASES = (
    "stock",
    "access",
    "paths",
    "submit",
    "tariff",
    "lease",
    "labels",
    "dispatch",
    "mirror",
    "digest",
    "visits",
    "charge",
)


def schedule():
    for role, repeat in [("writer", 1), ("setup", 1), ("writer", 2), ("writer", 3)]:
        for phase in range(2):
            order = CASES if repeat % 2 and role == "writer" else reversed(CASES)
            for case in order:
                earlier = (CASES.index(case) + phase + repeat + int(role == "setup")) % 2
                group = (
                    "backlog" if case in lab.FAULTS else "tour" if case in lab.TOUR else "anchor"
                )
                yield dict(
                    case=case,
                    group=group,
                    repeat=str(repeat),
                    role=role,
                    arm="before" if earlier else "after",
                )


def read_trials():
    with (ROOT / "trials.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    for i, (row, expected) in enumerate(zip(rows, schedule(), strict=True), 1):
        if row["id"] != f"r{i:02d}" or any(row[k] != v for k, v in expected.items()):
            raise ValueError(f"Unexpected trial {i}")
        targets = {f[0] for f in (FAULTS | lab.FAULTS | lab.TOUR)[row["case"]]}
        caught = row["caught"].split()
        if caught != ["unscored"] and (
            not set(caught) <= targets or len(set(caught)) != len(caught)
        ):
            raise ValueError(f"Unknown detection in trial {i}")
        valid = all(row[k] == "1" for k in ("host", "scope", "technical"))
        if int(row["accepted"]) != valid or int(row["full"]) != (valid and set(caught) == targets):
            raise ValueError(f"Invalid score in trial {i}")
        for metric in ("uncached", "cached", "output"):
            if int(row[metric]) < 0:
                raise ValueError(f"Unknown usage in trial {i}")
        row.update(model="sol", effort="medium", revision=row["arm"])
    return rows


def replay(rows):
    """Only change the scores for the faulty reference and its follow-up probes."""
    by_id = {r["id"]: r for r in rows if r["case"] == "labels"}
    for file, role in [("prefix.csv", "writer"), ("prefix_gates.csv", "setup")]:
        with (ROOT / file).open(newline="") as f:
            results = list(csv.DictReader(f))
        expected = {k for k, r in by_id.items() if r["role"] == role}
        if {p["id"] for p in results} != expected or len(results) != len(expected):
            raise ValueError("Incomplete corrected replay")
        for item in results:
            row = by_id[item["id"]]
            if role == "writer":
                accepted = row["accepted"] == "1" and item["probe"] == "pass"
                row["caught"] = item["caught"] if item["control"] == "pass" else "unscored"
            else:
                accepted = (
                    item["clean"] == item["restored"] == "passed"
                    and row["scope"] == row["host"] == "1"
                )
                row["caught"] = " ".join(
                    k for k, _, _ in lab.TOUR["labels"] if item[k] == "command-failed"
                )
            row["accepted"] = int(accepted)
            row["full"] = int(
                accepted and set(row["caught"].split()) == {r[0] for r in lab.TOUR["labels"]}
            )


def diagnostics():
    """Compare the same submitted programs with both gate sets on the corrected controls."""
    rows = read_trials()
    replay(rows)
    writers = {r["id"]: r for r in rows if r["role"] == "writer"}
    with (ROOT / "cross.csv").open(newline="") as stream:
        cross = list(csv.DictReader(stream))
    pairs = {}
    for wa in ("before", "after"):
        for ga in ("before", "after"):
            subset = [r for r in cross if r["arm"] == ga and writers[r["writer"]]["arm"] == wa]
            group = dict(
                pairs=len(subset),
                caught_all=0,
                accepted_and_passed=0,
                accepted_and_rejected=0,
                missed=0,
                correctly_rejected=0,
            )
            for check in subset:
                w = writers[check["writer"]]
                if check["submitted"] not in ("passed", "command-failed") or check["clean"] != "1":
                    raise ValueError("Check gate and restored control")
                passed = check["submitted"] == "passed"
                group["caught_all"] += len(check["caught"].split()) == 3
                if int(w["accepted"]):
                    group["accepted_and_passed" if passed else "accepted_and_rejected"] += 1
                else:
                    group["missed" if passed else "correctly_rejected"] += 1
            pairs[f"{wa}_writer_{ga}_gate"] = group

    def mean(arm, role, measure):
        observations = [measure(r) for r in rows if r["arm"] == arm and r["role"] == role]
        return sum(observations) / len(observations)

    reuse = {}
    for repairs in [1, 3, 10, 11, 20]:
        change = {}
        for key, measure in (
            ("units", lambda r: weight(r, 1)),
            ("seconds", lambda r: float(r["seconds"])),
        ):
            previous, revised = (
                mean(arm, "setup", measure) + repairs * mean(arm, "writer", measure)
                for arm in ("before", "after")
            )
            change[key] = 100 * (revised / previous - 1)
        reuse[repairs] = change
    return dict(gate_replay=pairs, change_pct_one_setup_plus_n_repairs=reuse)


def report(mode="original"):
    rows = read_trials()
    if mode == "corrected":
        replay(rows)
    elif mode == "exclude":
        rows = [r for r in rows if r["case"] != "labels"]
    elif mode != "original":
        raise ValueError("Unexpected mode")
    result = {}
    for role in ("writer", "setup"):
        for group in ("all", "anchor", "backlog", "tour"):
            subset = [r for r in rows if role == r["role"] and group in ("all", r["group"])]
            block = {}
            for key in ("accepted", "full"):
                block[key] = paired(
                    [dict(r, passed=r[key]) for r in subset], "revision", "before", "after", 1
                )
            for arm in ("before", "after"):
                trials = [r for r in subset if arm == r["arm"]]
                seconds = [float(r["seconds"]) for r in trials]
                costs = [weight(r, 1) for r in trials]
                block[arm] = dict(
                    n=len(trials),
                    accepted=sum(int(r["accepted"]) for r in trials),
                    full=sum(int(r["full"]) for r in trials),
                    detections=sum(
                        len(r["caught"].split()) for r in trials if r["caught"] != "unscored"
                    ),
                    unscored=sum(r["caught"] == "unscored" for r in trials),
                    units=sum(costs),
                    median_units=median(costs),
                    max_units=max(costs),
                    seconds=round(sum(seconds), 3),
                    median_seconds=median(seconds),
                    max_seconds=max(seconds),
                )
            result[f"{role}_{group}"] = block
    if mode == "corrected":
        result["diagnostics"] = diagnostics()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("original", "corrected", "exclude"), default="original")
    print(json.dumps(report(parser.parse_args().mode), indent=2))
