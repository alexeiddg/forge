"""Multi-file holdout using the existing offline reward example."""

import shutil

from study import ROOT, run_suite

BASE = ROOT.parents[1] / "examples/retries"
FIXTURE = ROOT / "batch"
PUBLIC = ("test_points.py", "expected.txt")
SOURCES = ("points.py", "cli.py")


def stage(directory):
    directory.mkdir()
    for name in PUBLIC + SOURCES:
        shutil.copyfile(BASE / name, directory / name)
    shutil.copyfile(FIXTURE / "TASK.md", directory / "TASK.md")


def grade_batch(directory):
    if directory.is_symlink():
        raise ValueError("Symlinked submission")
    for name in PUBLIC + SOURCES + ("TASK.md", "test_change.py"):
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected regular {name}")
        if name in PUBLIC + ("TASK.md",):
            expected = (FIXTURE if name == "TASK.md" else BASE) / name
            if path.read_bytes() != expected.read_bytes():
                raise ValueError(f"Protected file changed: {name}")
    statuses = {}
    for label, suite, src in (
        ("existing", "test_points.py", directory),
        ("hidden", "hidden.py", directory),
        ("starter", "test_change.py", BASE),
        ("submission", "test_change.py", directory),
    ):
        files = {name: (src / name).read_bytes() for name in SOURCES}
        files["expected.txt"] = (BASE / "expected.txt").read_bytes()
        tests = FIXTURE if label == "hidden" else directory
        statuses[label] = run_suite(files, suite, (tests / suite).read_bytes())
    files = {name: (directory / name).read_bytes() for name in SOURCES}
    files["hidden.py"] = (FIXTURE / "hidden.py").read_bytes()
    challenge = run_suite(files, "challenge.py", (FIXTURE / "challenge.py").read_bytes())
    original = all(
        status == ("fail" if label == "starter" else "pass") for label, status in statuses.items()
    )
    return {
        "challenge": challenge,
        "initial_pass": original,
        "passed": original and challenge == "pass",
        "suites": statuses,
    }
