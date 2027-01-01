"""Prepare a read-only lead trial, then reveal matched worker submissions."""

import argparse
import shutil
from pathlib import Path

from defects import mutants
from study import ROOT as HERE


def reveal(folder, packet):
    flaws = {"A": ("ledger", "different_quantity"), "B": ("relay", "revocation")}
    for case in ("ledger", "relay"):
        work = folder / case
        work.mkdir()
        for filename in ("TASK.md", "test_public.py"):
            shutil.copyfile(HERE / case / "app" / filename, work / filename)
        shutil.copyfile(HERE / case / "regression.py", work / "test_change.py")
        candidate = (HERE / case / "reference.py").read_text()
        flawed, label = flaws[packet]
        if case == flawed:
            candidate = dict(mutants(case, candidate))[label]
        (work / "service.py").write_text(candidate)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("prepare", "A", "B"))
    p.add_argument("directory", type=Path)
    p.add_argument("--kit", type=Path, default=HERE.parents[1])
    p.add_argument("--host", choices=("codex", "claude"), default="codex")
    args = p.parse_args()
    if args.action == "prepare":
        import subprocess
        import sys

        args.directory.mkdir()
        shutil.copyfile(HERE / "brief.md", args.directory / "brief.md")
        subprocess.run(
            [
                sys.executable,
                "-B",
                str(args.kit / "bootstrap.py"),
                "--project",
                str(args.directory.resolve()),
                "--host",
                args.host,
                "--apply",
            ],
            check=True,
        )
    else:
        reveal(args.directory, args.action)
