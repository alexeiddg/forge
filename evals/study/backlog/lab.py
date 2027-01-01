"""Stage one bulletin board ticket and grade on independent copies."""

import shutil
from pathlib import Path

from study import run_suite

ROOT = Path(__file__).resolve().parent
FAULTS = {
    "access": [
        (
            "other_actor",
            '(row["org"], row["actor"], row["room"]) == (org, actor, room)',
            '(row["org"], row["room"]) == (org, room)',
        ),
        ("override", 'if not row["publish"]:', 'if not row["publish"] and not answer:'),
        (
            "numeric",
            'type(row.get("publish")) is not bool',
            'row.get("publish") not in (True, False)',
        ),
    ],
    "submit": [
        (
            "changed_cost",
            "prior != (room, author, cost, body)",
            "prior != (room, author, prior[2], body)",
        ),
        ("partial", "args).rowcount != 1", "args).rowcount < 0"),
        ("collision", "jobs WHERE org=? AND id=?", "jobs WHERE ? IS NOT NULL AND id=?"),
    ],
    "lease": [
        ("old_generation", "or row[1] != generation ", ""),
        ("deadline", "row[3] <= now", "row[3] < now"),
        ("exhausted", "if gen >= 3:", "if gen > 3:"),
    ],
    "dispatch": [
        (
            "revoked",
            'if not access.allowed(session, job, lookup):\n        return result("denied")\n    try:',
            'if False:\n        return result("denied")\n    try:',
        ),
        (
            "other_author",
            'fields = ("org", "id", "room", "author")',
            'fields = ("org", "id", "room")',
        ),
        ("ack", "ack is True", "bool(ack)"),
    ],
    "mirror": [
        ("reuse_version", "values.add(old[1])", "pass"),
        ("stale_conflict", "old and old[0] > v:", "old and old[0] > v and len(values)==1:"),
        ("ignored", "rowcount != 1", "rowcount < 0"),
    ],
    "charge": [
        (
            "collapse_rooms",
            "identity = (org, room, key)",
            "identity = next((k for k in ledger if k[::2]==(org,key)),(org,room,key))",
        ),
        ("nested", "last = max(last, end)", "last = end"),
        ("precision", "(elapsed + 59999) // 60000", '__import__("math").ceil(elapsed / 60000)'),
    ],
}


def control():
    return {
        p.name: p.read_bytes() for p in (ROOT / "app").glob("*.py") if p.name != "test_public.py"
    }


def starter(case):
    return control() | {case + ".py": (ROOT / "starter" / (case + ".py")).read_bytes()}


def variants(case):
    files = control()
    name = case + ".py"
    for label, a, b in FAULTS[case]:
        if files[name].count(a.encode()) != 1:
            raise ValueError((case, label))
        yield label, files | {name: files[name].replace(a.encode(), b.encode())}


def stage(d, case, role):
    if case not in FAULTS or role not in ("writer", "setup"):
        raise ValueError("ticket")
    shutil.copytree(ROOT / "app", d, ignore=shutil.ignore_patterns("__pycache__"))
    job = (ROOT / "tickets" / f"{case}.md").read_text()
    if role == "writer":
        shutil.copyfile(ROOT / "starter" / (case + ".py"), d / (case + ".py"))
        (d / "TASK.md").write_text(
            "Read PLAN.md. Address only this ticket. Keep all public interfaces.\n\n" + job
        )
    else:
        (d / "CONTRACT.md").write_text(
            "Read PLAN.md. Verify this contract on working code.\n\n"
            + job.replace("Repair ", "Current contract for ", 1)
        )


def hidden(case, files):
    folder = ROOT / "checks"
    return run_suite(
        files | {"common.py": (folder / "common.py").read_bytes()},
        "external.py",
        (folder / (case + ".py")).read_bytes(),
    )


def public(files):
    return run_suite(files, "test_public.py", (ROOT / "app/test_public.py").read_bytes())


def grade(case, d):
    if case not in FAULTS or not d.is_dir() or d.is_symlink():
        raise ValueError("Expected a staged ticket")
    for path in d.iterdir():
        if path.is_symlink():
            raise ValueError("Unexpected symlink in submission")
    for path in (ROOT / "app").iterdir():
        if not path.is_file() or path.name == case + ".py":
            continue
        peer = d / path.name
        if not peer.is_file() or peer.read_bytes() != path.read_bytes():
            raise ValueError("Protected file changed: " + path.name)
    fixed = control()
    name = case + ".py"
    current = fixed | {name: (d / name).read_bytes()}
    tests = (d / "test_change.py").read_bytes()

    def replay(files):
        return run_suite(files, "test_change.py", tests)

    checks = [public(current), hidden(case, current), replay(starter(case)), replay(current)]
    caught = (
        [key for key, files in variants(case) if replay(files) == "fail"]
        if replay(fixed) == "pass"
        else None
    )
    return dict(passed=checks == ["pass", "pass", "fail", "pass"], suites=checks, caught=caught)


def integrated(directories):
    """Recombine the independently submitted production files once per repeat."""
    if set(directories) != set(FAULTS):
        raise ValueError("Expected one submission per ticket")
    files = control()
    for case, path in directories.items():
        module = path / (case + ".py")
        if module.is_symlink() or not module.is_file():
            raise ValueError("Missing regular module")
        files[module.name] = module.read_bytes()
    results = {"smoke": public(files), "journey": hidden("journey", files)}
    for case in FAULTS:
        results[case] = hidden(case, files)
    for case, path in directories.items():
        tests = path / "test_change.py"
        if tests.is_symlink() or not tests.is_file():
            raise ValueError("Expected a regular regression suite")
        results["writer_" + case] = run_suite(files, "test_change.py", tests.read_bytes())
    return results
