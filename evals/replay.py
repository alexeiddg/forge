"""Score blinded, engineer-adjudicated historical review pairs from local CSV on stdin."""

import csv
import json
import sys


def score(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != ["pair", "kind", "baseline", "reviewed"]:
        raise ValueError("Expected pair,kind,baseline,reviewed")
    reports = {
        arm: dict(
            caught=0, missed=0, false_alarms=0, clear=0, blocked_defects=0, blocked_controls=0
        )
        for arm in ("baseline", "reviewed")
    }
    seen = set()
    for line, row in enumerate(rows, 2):
        if len(row) != 4:
            raise ValueError(f"Expected four fields on row {line}")
        pair, kind, *results = row
        if (
            not pair.strip()
            or pair != pair.strip()
            or kind not in ("defect", "healthy")
            or (pair, kind) in seen
            or set(results) - {"finding", "clear", "blocked"}
        ):
            raise ValueError(f"Duplicate or invalid observation on row {line}")
        seen.add((pair, kind))
        for arm, result in zip(reports.values(), results, strict=True):
            if result == "blocked":
                key = "blocked_defects" if kind == "defect" else "blocked_controls"
            elif kind == "defect":
                key = "caught" if result == "finding" else "missed"
            else:
                key = "false_alarms" if result == "finding" else "clear"
            arm[key] += 1
    pairs = len({pair for pair, _ in seen})
    if not pairs or len(seen) != 2 * pairs:
        raise ValueError("Supply one defect and one healthy control per pair")
    return dict(pairs=pairs, **reports)


if __name__ == "__main__":
    try:
        print(json.dumps(score(sys.stdin), indent=2))
    except (ValueError, csv.Error) as exc:
        sys.exit(f"Invalid evaluation: {exc}")
