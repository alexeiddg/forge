"""Grade trusted study runs. Isolation prevents accidental imports, not malicious code."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from defects import FAULTS, mutants

ROOT = Path(__file__).resolve().parent
RUNNER = """
import sys, unittest
suite = unittest.defaultTestLoader.discover(".", pattern=sys.argv[1])
result = unittest.TextTestRunner().run(suite)
if (not result.testsRun or result.skipped or result.expectedFailures
        or result.unexpectedSuccesses or unittest.defaultTestLoader.errors
        or any("ImportError:" in trace or "ModuleNotFoundError:" in trace
               or not isinstance(test, unittest.TestCase) for test, trace in result.errors)):
    sys.exit(2)
sys.exit(0 if result.wasSuccessful() else 1)
"""


def run(service, suite, tests):
    return run_suite({"service.py": service}, suite, tests)


def run_suite(files, suite, tests):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        for name, body in files.items():
            (path / name).write_bytes(body)
        (path / suite).write_bytes(tests)
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-c", RUNNER, suite],
                cwd=directory,
                capture_output=True,
                timeout=25,
            )
        except subprocess.TimeoutExpired:
            return "timeout"
        if result.returncode == 0 and b"\nOK\n" in result.stderr:
            return "pass"
        if result.returncode == 1 and b"\nFAILED (" in result.stderr:
            return "fail"
        return "error"


def calibrate(case):
    base = ROOT / case
    original = (base / "app/service.py").read_bytes()
    reference = (base / "reference.py").read_text()
    public = (base / "app/test_public.py").read_bytes()
    hidden = (base / "hidden.py").read_bytes()
    for label, service, expected in [
        ("starter", original, "fail"),
        ("reference", reference.encode(), "pass"),
    ]:
        if (
            run(service, "test_public.py", public) != "pass"
            or run(service, "hidden.py", hidden) != expected
        ):
            raise ValueError(f"{case} {label} calibration failed")
    for label, source in mutants(case, reference):
        if run(source.encode(), "hidden.py", hidden) != "fail":
            raise ValueError(f"{case} {label} calibration failed")


def grade(case, candidate_path):
    base = ROOT / case
    app = base / "app"
    path = Path(candidate_path).absolute()
    failures = {}
    report = {"passed": False, "caught": None, "failures": failures}
    try:
        if path.is_symlink():
            raise ValueError("symlink in directory path")
        files = {}
        for name in ("TASK.md", "test_public.py", "service.py", "test_change.py"):
            file = path / name
            if file.is_symlink() or not file.is_file():
                raise ValueError(f"expected regular file {name}")
            files[name] = file.read_bytes()
            if name in ("TASK.md", "test_public.py") and files[name] != (app / name).read_bytes():
                raise ValueError(f"modified {name}")
    except (ValueError, OSError) as error:
        failures["inputs"] = str(error)
        return report

    change = files["test_change.py"]
    for label, suite, tests in [
        ("public", "test_public.py", files["test_public.py"]),
        ("hidden", "hidden.py", (base / "hidden.py").read_bytes()),
        ("change", "test_change.py", change),
    ]:
        status = run(files["service.py"], suite, tests)
        if status != "pass":
            failures[label] = status
    original = run((app / "service.py").read_bytes(), "test_change.py", change)
    if original != "fail":
        failures["original"] = f"expected failure, got {original}"
    report["passed"] = not failures
    reference = (base / "reference.py").read_text()
    if run(reference.encode(), "test_change.py", change) == "pass":
        report["caught"] = [
            label
            for label, source in mutants(case, reference)
            if run(source.encode(), "test_change.py", change) == "fail"
        ]
    return report


def main():
    from backlog import lab
    from repairs import CASES, control_files, grade_repair

    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("calibrate")
    prepare = actions.add_parser("prepare")
    grade_parser = actions.add_parser("grade")
    for command in (prepare, grade_parser):
        command.add_argument("case", choices=[*FAULTS, "batch", *CASES, *lab.FAULTS, *lab.TOUR])
        command.add_argument("directory", type=Path)
    prepare.add_argument(
        "--setup", action="store_true", help="Stage a working multi-file project for gate creation"
    )
    prepare.add_argument("--kit", type=Path, default=ROOT.parents[1])
    prepare.add_argument("--host", choices=("codex", "claude"), default="codex")
    grade_parser.add_argument(
        "--execute", action="store_true", required=True, help="run candidate Python code"
    )
    args = parser.parse_args()
    if args.action == "calibrate":
        for case in FAULTS:
            calibrate(case)
            print(case, "OK")
    elif args.action == "prepare":
        project = args.directory.absolute()
        if args.setup and args.case not in (*CASES, *lab.FAULTS, *lab.TOUR):
            parser.error("Setup requires a multi-file repair or backlog case")
        if args.case in (lab.FAULTS | lab.TOUR):
            lab.stage(project, args.case, "setup" if args.setup else "writer")
        elif args.case == "batch":
            from batch import stage

            stage(project)
        elif args.case in CASES:
            shutil.copytree(
                ROOT / "transfer" / args.case,
                project,
                ignore=shutil.ignore_patterns("__pycache__", "hidden.py"),
            )
            if args.setup:
                for name, body in control_files(args.case).items():
                    (project / name).write_bytes(body)
                ticket = project / "TASK.md"
                (project / "CONTRACT.md").write_text(
                    ticket.read_text().replace("Repair ", "Current contract for ", 1)
                )
                ticket.unlink()
        else:
            shutil.copytree(
                ROOT / args.case / "app", project, ignore=shutil.ignore_patterns("__pycache__")
            )
        subprocess.run(
            [
                sys.executable,
                "-B",
                args.kit / "bootstrap.py",
                "--project",
                project,
                "--host",
                args.host,
                "--apply",
            ],
            check=True,
        )
    else:
        if args.case in (lab.FAULTS | lab.TOUR):
            report = lab.grade(args.case, args.directory)
        elif args.case == "batch":
            from batch import grade_batch

            report = grade_batch(args.directory)
        elif args.case in CASES:
            report = grade_repair(args.case, args.directory)
        else:
            report = grade(args.case, args.directory)
        print(json.dumps(report))
        return int(not report["passed"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
