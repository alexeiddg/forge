"""Sample project-owned adapter. Publish observed outcomes independently of required IDs."""

import ast
import json
import os
import unittest
from pathlib import Path


def boundaries(source):
    allowed = {"dataclasses", "re", "sqlite3"}
    dependencies = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom):
            dependencies.add("." * node.level + (node.module or ""))
        elif isinstance(node, ast.Import):
            dependencies.update(alias.name for alias in node.names)
    return dependencies - allowed


class Observed(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cases = {}

    def observe(self, test, status):
        name = test.id()
        self.cases[name] = "duplicate" if name in self.cases else status

    def addSuccess(self, test):
        super().addSuccess(test)
        self.observe(test, "passed")

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.observe(test, "skipped")


def main():
    if "FORGE_REPORT" not in os.environ:
        raise SystemExit("Use .forge/forge.py gate --execute to collect required results")
    report = Path(os.environ["FORGE_REPORT"])
    violations = boundaries(Path("points.py").read_text())
    if violations:
        print("Keep the ledger independent of callers. Review imports", sorted(violations))
        return 1
    suite = unittest.defaultTestLoader.loadTestsFromName("test_points")
    result = unittest.TextTestRunner(resultclass=Observed, verbosity=2).run(suite)
    if not result.wasSuccessful() or result.expectedFailures:
        return 1
    result.cases["ledger-imports"] = "passed"
    report.write_text(json.dumps(result.cases), encoding="utf8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
