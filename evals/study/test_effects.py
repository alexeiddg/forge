"""Exercise the installed gate with both a shallow and a risk-specific project suite."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from repairs import control_files, variants
from study import ROOT

KIT = ROOT.parents[1]
TESTS = {
    "digest": ["grants", "identity", "winner"],
    "stock": ["replay", "bad_state", "silent_and_loud", "parallel"],
    "tariff": ["validation", "precision", "fold", "union"],
}
DRIVER = """
import json, os, sys, unittest
from pathlib import Path
from gate_driver import Observed
tests = unittest.defaultTestLoader.loadTestsFromNames(sys.argv[1:])
result = unittest.TextTestRunner(resultclass=Observed).run(tests)
if not result.wasSuccessful() or result.expectedFailures:
    sys.exit(1)
Path(os.environ["FORGE_REPORT"]).write_text(json.dumps(result.cases))
"""


def install(case, project, host="codex"):
    base = ROOT / "transfer" / case
    for name in ("test_public.py", "hidden.py"):
        shutil.copyfile(base / name, project / name)
    shutil.copyfile(KIT / "examples/retries/gate_driver.py", project / "gate_driver.py")
    (project / "checks.py").write_text(DRIVER)
    subprocess.run(
        [
            sys.executable,
            "-B",
            KIT / "bootstrap.py",
            "--project",
            project,
            "--apply",
            "--host",
            host,
        ],
        check=True,
        capture_output=True,
    )


def configure(case, project, protected):
    names = ["test_public"]
    required = [
        "test_public.Public.test_single" if case == "digest" else "test_public.Test.test_one"
    ]
    if protected:
        names.append("hidden")
        required.extend("hidden.Contract.test_" + name for name in TESTS[case])
    check = dict(
        kind="behavior",
        cwd=".",
        argv=[sys.executable, "-B", "checks.py", *names],
        expect="Observe project cases",
        timeout=25,
    )
    (project / ".forge/checks.json").write_text(json.dumps(dict(required=check)))
    (project / ".forge/gate.json").write_text(
        json.dumps(dict(check="required", required=required, inputs=["*.py"]))
    )


def gate(project, *args):
    return subprocess.run(
        [sys.executable, "-B", ".forge/forge.py", "gate", *args],
        cwd=project,
        text=True,
        capture_output=True,
        timeout=40,
    )


class Effects(unittest.TestCase):
    host = "codex"

    def check(self, project, files, expected):
        for file, data in files.items():
            (project / file).write_bytes(data)
        result = gate(project, "--execute")
        record = json.loads((project / ".forge/local/gate.json").read_text())
        self.assertEqual(record["result"], expected, result.stderr + result.stdout)
        self.assertEqual(result.returncode == 0, expected == "passed")
        return result

    def test_required_checks(self):
        for case in TESTS:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as name:
                project = Path(name)
                install(case, project, self.host)
                fixed = control_files(case)

                configure(case, project, False)
                for key, mutant in variants(case, fixed):
                    with self.subTest(shallow=key):
                        self.check(project, mutant, "passed")
                configure(case, project, True)
                self.check(project, fixed, "passed")
                self.assertEqual(gate(project, "--status", "--strict").returncode, 0)
                for key, mutant in variants(case, fixed):
                    with self.subTest(protected=key):
                        result = self.check(project, mutant, "command-failed")
                        expected = {
                            "collapse": ("ERROR: test_identity", "ValueError: conflict"),
                            "utc_fold": (
                                "ERROR: test_fold",
                                "ValueError: Expected a positive duration",
                            ),
                        }.get(key, ("FAIL: test_", "AssertionError:"))
                        for detail in expected:
                            self.assertIn(detail, result.stderr)
                path = project / "hidden.py"
                path.write_text(
                    path.read_text().replace("def test_" + TESTS[case][0], "def removed_case")
                )
                self.check(project, fixed, "insufficient")
