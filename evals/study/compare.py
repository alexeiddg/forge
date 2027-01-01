"""Compare paired trials from stdin. Use one cost unit throughout.
Rates are fractions. Positive changes mean increases. Null means undefined.
Quality blocks comparisons if either arm has no successes or a passing trial fails
after the change. Trials count pairs. Wins are after-only successes.
"""

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from fractions import Fraction


def measurement(value):
    if not re.fullmatch(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", value):
        raise ValueError("invalid measurement")
    if abs(int(value.lower().partition("e")[2] or "0")) > 10000:
        raise ValueError("measurement exponent out of range")
    return Fraction(value)


def change(before, after):
    if not before or after is None:
        return None
    try:
        return float(100 * (after / before - 1))
    except OverflowError:
        raise ValueError("percentage outside JSON number range") from None


def summarize(pairs):
    trials = len(pairs)
    successes = {}
    totals = {}
    for arm in ("before", "after"):
        successes[arm] = sum(pair[arm][0] for pair in pairs)
        totals[arm] = [sum(pair[arm][i] for pair in pairs) for i in (1, 2)]

    changes = {}
    for index, metric in enumerate(("cost", "seconds")):
        before, after = totals["before"][index], totals["after"][index]
        changes[f"{metric}_per_attempt"] = change(before, after)
        changes[f"{metric}_per_accepted"] = (
            change(before / successes["before"], after / successes["after"])
            if all(successes.values())
            else None
        )

    both = sum(pair["before"][0] * pair["after"][0] for pair in pairs)
    losses = successes["before"] - both
    return {
        "trials": trials,
        "acceptance": {arm: count / trials for arm, count in successes.items()},
        "wins": successes["after"] - both,
        "losses": losses,
        "both_pass": both,
        "both_fail": trials - sum(successes.values()) + both,
        "change_pct": changes,
        "quality_blocked": min(successes.values()) == 0 or losses > 0,
    }


def validate_labels(case, repeat, line):
    if not case or not repeat or case.strip() != case or repeat.strip() != repeat:
        raise ValueError(f"invalid label at line {line}")


def planned_slots(stream):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["case", "repeat"]:
        raise ValueError("invalid plan header")
    slots = set()
    for case, repeat in reader:
        validate_labels(case, repeat, reader.line_num)
        if (case, repeat) in slots:
            raise ValueError(f"duplicate plan slot at line {reader.line_num}")
        slots.add((case, repeat))
    if not slots:
        raise ValueError("empty plan")
    return slots


def compare(stream, expected=None):
    reader = csv.reader(stream, strict=True)
    if next(reader, None) != ["case", "repeat", "arm", "passed", "cost", "seconds"]:
        raise ValueError("invalid header")
    groups = defaultdict(dict)
    for case, repeat, arm, passed, cost, seconds in reader:
        validate_labels(case, repeat, reader.line_num)
        if arm not in ("before", "after") or passed not in ("0", "1"):
            raise ValueError(f"invalid record at line {reader.line_num}")
        pair = groups[case].setdefault(repeat, {})
        if arm in pair:
            raise ValueError(f"duplicate at line {reader.line_num}")
        pair[arm] = int(passed), measurement(cost), measurement(seconds)

    pairs = [pair for group in groups.values() for pair in group.values()]
    if not pairs or any(len(pair) != 2 for pair in pairs):
        raise ValueError("expected complete pairs")
    if expected is not None:
        actual = {(case, repeat) for case, group in groups.items() for repeat in group}
        if actual != planned_slots(expected):
            raise ValueError("trial slots do not match plan")
    cases = {name: summarize(group.values()) for name, group in groups.items()}
    overall = summarize(pairs)
    overall["quality_blocked"] = any(case["quality_blocked"] for case in cases.values())
    overall["all_pass_case_rate"] = {
        arm: sum(case["acceptance"][arm] == 1 for case in cases.values()) / len(cases)
        for arm in ("before", "after")
    }
    return {"cases": cases, "overall": overall}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--plan", help="CSV file listing planned case,repeat pairs")
    args = parser.parse_args()
    try:
        if args.plan is None:
            report = compare(sys.stdin)
        else:
            with open(args.plan, encoding="utf-8", newline="") as plan:
                report = compare(sys.stdin, expected=plan)
        print(json.dumps(report, allow_nan=False, sort_keys=True))
    except (ValueError, csv.Error, OSError) as error:
        sys.exit(f"Invalid trial data: {error}")
