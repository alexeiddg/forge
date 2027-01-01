"""Check fresh multi-file repairs against protected copies of each suite."""

from study import ROOT, run_suite

FAULTS = {
    "digest": [
        (
            "cross_pair",
            "domain.py",
            "event[:2] in grants",
            "all(any(g[i] == event[i] for g in grants) for i in range(2))",
        ),
        (
            "collapse",
            "service.py",
            "key = row[:3]",
            "key = next((k for k in latest if k[::2] == row[:3:2]), row[:3])",
        ),
        (
            "withdrawal",
            "service.py",
            "if not permitted(row, grants):",
            "if row[4] is None or not permitted(row, grants):",
        ),
    ],
    "stock": [
        ("ignore_write", "service.py", "rowcount != 1", "rowcount < 0"),
        ("capacity", "service.py", " or occupied + qty > 100", ""),
        (
            "payload",
            "service.py",
            "receipt != (source, destination, qty)",
            "receipt[:2] != (source, destination)",
        ),
    ],
    "delivery": [
        ("actor", "domain.py", '("tenant", "actor")', '("tenant",)'),
        ("ownership", "domain.py", 'and row.get("tenant") == tenant', ""),
        ("literal_ack", "service.py", "result is True", "bool(result)"),
    ],
    "tariff": [
        ("utc_fold", "domain.py", "value.astimezone(UTC)", "value.replace(tzinfo=UTC)"),
        (
            "float",
            "domain.py",
            "whole + bool(remainder)",
            "__import__('math').ceil(duration.total_seconds()/60)",
        ),
        ("nested", "service.py", "max(end, right)", "right"),
    ],
    "override": [
        ("alias", "service.py", "defaults.copy()", "defaults"),
        ("replace", "service.py", "self.profiles = profiles", "self.profiles.update(profiles)"),
        ("duplicate", "service.py", ", object_pairs_hook=_unique_fields", ""),
    ],
}

CASES = ("delivery", "override", "stock", "tariff", "digest")


def grade_repair(case, directory):
    base = ROOT / "transfer" / case
    for name in ("domain.py", "service.py", "test_public.py", "test_change.py", "TASK.md"):
        path = directory / name
        if directory.is_symlink() or path.is_symlink() or not path.is_file():
            raise ValueError(f"Expected regular {name}")
        if (
            name in ("TASK.md", "test_public.py")
            and path.read_bytes() != (base / name).read_bytes()
        ):
            raise ValueError(f"Protected file changed: {name}")
    suites = {}
    for label, source, tests, suite in (
        ("existing", directory, base, "test_public.py"),
        ("hidden", directory, base, "hidden.py"),
        ("starter", base, directory, "test_change.py"),
        ("submission", directory, directory, "test_change.py"),
    ):
        files = {name: (source / name).read_bytes() for name in ("service.py", "domain.py")}
        suites[label] = run_suite(files, suite, (tests / suite).read_bytes())
    return {
        "suites": suites,
        "caught": sensitivity(case, (directory / "test_change.py").read_bytes()),
        "passed": suites == dict(existing="pass", hidden="pass", starter="fail", submission="pass"),
    }


def control_files(case):
    files = {}
    for name in ("domain.py", "service.py"):
        path = ROOT / "controls" / case / name
        if not path.is_file():
            path = ROOT / "transfer" / case / name
        files[name] = path.read_bytes()
    return files


def variants(case, files):
    for key, filename, old, new in FAULTS[case]:
        if files[filename].count(old.encode()) != 1:
            raise ValueError(f"Stale mutation {case} {key}")
        yield key, {**files, filename: files[filename].replace(old.encode(), new.encode())}


def sensitivity(case, suite):
    files = control_files(case)
    if run_suite(files, "test_change.py", suite) != "pass":
        return None
    caught = []
    for key, mutated in variants(case, files):
        status = run_suite(mutated, "test_change.py", suite)
        if status == "fail":
            caught.append(key)
        elif status != "pass":
            return None
    return caught
