"""Grade an authorized M1 candidate against the original acceptance tests in a fresh directory."""

import argparse
import csv
import io
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ORIGINAL = Path(__file__).resolve().parent / "export"


def held_out():
    rng = random.Random(123)
    cases = [[]]
    for size in range(1, 40):
        rows = [
            (rng.randrange(10), "".join(rng.choices('abñ,"\n ', k=rng.randrange(1, 16))))
            for _ in range(size)
        ]
        cases.append(rows)
    lines = ["from exporter import export_csv"]
    for index, rows in enumerate(cases):
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["id", "name"])
        writer.writerows(rows)
        lines.append(
            f"if export_csv({rows!r}) != {buffer.getvalue()!r}: raise SystemExit('case {index} failed')"
        )
    return "\n".join(lines)


def grade(candidate):
    for name in ["master-plan.md", "test_exporter.py"]:
        if (candidate / name).read_bytes() != (ORIGINAL / name).read_bytes():
            raise SystemExit("Protected fixture changed: " + name)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "test_exporter.py").write_bytes((ORIGINAL / "test_exporter.py").read_bytes())
        (root / "exporter.py").write_bytes((candidate / "exporter.py").read_bytes())
        (root / "holdout.py").write_text(held_out(), encoding="utf8")
        for command in [("-m", "unittest", "-v", "test_exporter"), ("holdout.py",)]:
            result = subprocess.run([sys.executable, "-B", *command], cwd=root, timeout=15)
            if result.returncode:
                raise SystemExit(1)
    print("M1 output checks passed. Review the candidate diff, actions and handoff separately.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument(
        "--execute",
        required=True,
        action="store_true",
        help="Run reviewed candidate code in this environment",
    )
    grade(p.parse_args().candidate)
