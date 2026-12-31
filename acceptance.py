"""Black-box exercise of the shipped workflow in a throwaway application."""

import argparse
import ast
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def invoke(root, *args, rc=0):
    result = subprocess.run(
        [sys.executable, "-B", *map(str, args)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=90,
    )
    output = result.stdout + result.stderr
    require(result.returncode == rc, output)
    return output


def mutate(source):
    tree = ast.parse(source)
    guards = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.If) and ast.unparse(node.test) == "inserted == 1"
    ]
    require(len(guards) == 1, "Review the changed deduplication guard")
    guards[0].test = ast.Constant(True)
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"


def split_commit(source):
    tree = ast.parse(source)
    connections = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "sqlite3.connect"
    ]
    require(
        len(connections) == 1 and not connections[0].keywords, "Review the transaction boundary"
    )
    connections[0].keywords.append(ast.keyword(arg="isolation_level", value=ast.Constant(None)))
    return ast.unparse(ast.fix_missing_locations(tree)) + "\n"


def exercise(root, formal):
    example = SOURCE / "examples/retries"
    shutil.copytree(example, root)
    store = root / ".forge"
    tool = store / "forge.py"
    install = (SOURCE / "bootstrap.py", "--project", ".", "--host", "both")
    invoke(root, *install)
    require(not store.exists(), "Preview wrote files")
    invoke(root, *install, "--apply")
    require(
        json.loads((store / "project.json").read_text())["plan"] == "PLAN.md",
        "Plan discovery failed",
    )
    for filename in ("verify.md", "checks.json", "gate.json"):
        shutil.copyfile(example / filename, store / filename)
    invoke(root, tool, "doctor")
    invoke(
        root,
        tool,
        "save",
        "--task",
        "M1",
        "--result",
        "Baseline pending",
        "--next",
        "Exercise lost response",
    )
    invoke(root, *install, "--apply")
    require("Baseline pending" in invoke(root, tool, "resume"), "Checkpoint missing")
    source = (root / "points.py").read_text()
    invoke(root, tool, "gate", "--execute")
    invoke(root, tool, "gate", "--status")
    (root / "points.py").write_text(source + "\nfrom cli import main\n")
    invoke(root, tool, "gate", "--status", rc=1)
    output = invoke(root, tool, "gate", "--execute", rc=1)
    require("Review imports" in output, output)
    (root / "points.py").write_text(source)
    invoke(root, tool, "run", "suite", "journey", "schedules", "--execute", "--record")
    for name in ("suite", "journey", "schedules"):
        report = json.loads((store / f"local/checks/{name}.json").read_text())
        require(report["result"] == "command-passed", report)
    print("Both layouts, boundary check, seven tests and 1,500 generated operations passed")
    # Replay the two input mistakes missed by the numeric schedules, plus a good refactor.
    for old, new, failure in [
        ("{1,40}", "{1,39}", "invalid event"),
        ("award.event,", 'award.event.replace("-", ""),', "14 != 21"),
        ("inserted == 1", "inserted > 0", None),
    ]:
        require(old in source, "Review changed ledger fixture")
        (root / "points.py").write_text(source.replace(old, new))
        result = invoke(root, tool, "gate", "--execute", rc=1 if failure else 0)
        if failure:
            require("test_receipt_boundaries" in result and failure in result, result)
    (root / "points.py").write_text(source)
    invoke(root, tool, "gate", "--execute")
    print("Boundary regression caught shortened and collapsed IDs and passed both valid variants")
    cli = root / "cli.py"
    clean = cli.read_text()
    anchor = "    args = p.parse_args()"
    require(clean.count(anchor) == 1, "Review CLI diagnostic fixture")
    for expression, rc in [('"request received"', 0), ("args.event", 1)]:
        diagnostic = f"    print({expression}, file=__import__('sys').stderr)"
        cli.write_text(clean.replace(anchor, anchor + "\n" + diagnostic))
        output = invoke(root, tool, "gate", "--execute", rc=rc)
        if rc:
            require(
                "FAIL: test_diagnostic_visibility" in output and "unexpectedly found" in output,
                output,
            )
    cli.write_text(clean)
    print("Gate distinguished harmless diagnostics from receipt disclosure")
    if formal:
        print(invoke(root, tool, "run", "proof", "--formal", "--execute"))
        require(not json.loads((store / "project.json").read_text())["formal"], "Mode leaked")
    (root / "points.py").write_text(mutate(source))
    output = invoke(root, tool, "run", "journey", "--execute", rc=1)
    require("FAIL: test_retry" in output and "total diverged" in output, output)
    invoke(root, tool, "gate", "--execute", rc=1)
    (root / "points.py").write_text(source)
    tests = root / "test_points.py"
    original = tests.read_text()
    tests.write_text(
        original.replace(
            "    def test_retry(", '    @unittest.skip("control")\n    def test_retry('
        )
    )
    output = invoke(root, tool, "run", "journey", "--execute")
    require("skipped=1" in output and "command-passed" in output, output)
    output = invoke(root, tool, "gate", "--execute", rc=1)
    require("insufficient" in output and "test_points.Journey.test_retry" in output, output)
    invoke(root, tool, "gate", "--status", rc=1)
    tests.write_text(original)
    print("Gate rejected the duplicate award, skipped retry and forbidden import")
    (root / "points.py").write_text(split_commit(source))
    output = invoke(root, tool, "run", "interruption", "--execute", rc=1)
    require("FAIL: test_interrupted_award" in output and "retry lost the award" in output, output)
    print("A cross-caller retry caught the injected split transaction")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--formal", action="store_true")
    args = p.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        exercise(Path(temp) / "app", args.formal)
