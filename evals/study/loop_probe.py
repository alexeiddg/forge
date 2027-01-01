"""Count real gate executions under bounded, repeated requests. No model calls."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


def exercise(fixture, budgeted, passing):
    fixture.setUp()
    try:
        if budgeted:
            spec = fixture.limited()
            spec["budget"].pop("focus")
            state = fixture.launch(spec)
            sha = fixture.single_edit(state, 2 if passing else 6)
            fixture.phase("meter", state["run"], "--agents", "0")
        else:
            state = fixture.start()
            sha = fixture.edit(state, 2 if passing else 3, 2 if passing else 3)
        report = fixture.store / "local/runs" / state["wave"] / "review/.forge/local/gate.json"
        ids = set()
        paused = 0
        for _ in range(10):
            check = subprocess.run(
                [sys.executable, "-B", ".forge/orchestration.py", "verify", sha, "--execute"],
                cwd=fixture.root,
                capture_output=True,
                text=True,
                timeout=25,
            )
            token = json.loads(report.read_text())["execution_id"]
            if "Repeated execution paused" in check.stderr:
                fixture.assertIn(token, ids)
                fixture.assertNotEqual(check.returncode, 0)
                paused += 1
                continue
            fixture.assertNotIn(token, ids)
            fixture.assertEqual(check.returncode == 0, passing)
            if not passing:
                fixture.assertIn("gate failed", check.stderr)
            ids.add(token)
        fixture.assertEqual(fixture.phase("status")["stage"], "verified" if passing else "review")
        return dict(
            budgeted=budgeted, passing=passing, requests=10, executions=len(ids), paused=paused
        )
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path, help="Trusted Forge source checkout")
    args = parser.parse_args()
    sys.path.insert(0, str(args.kit.resolve(strict=True)))
    from test_orchestration import Phase

    print(json.dumps([exercise(Phase(), b, p) for b in (False, True) for p in (False, True)]))
