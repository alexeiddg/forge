import tempfile
import unittest
from pathlib import Path

from batch import grade_batch, stage


class Batch(unittest.TestCase):
    def test_unmodified_example_is_not_a_solution(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp) / "exercise"
            stage(project)
            self.assertFalse((project / "hidden.py").exists())
            with self.assertRaises(FileExistsError):
                stage(project)
            (project / "test_change.py").write_text("import unittest\n")
            result = grade_batch(project)
            self.assertFalse(result["passed"])
            self.assertEqual(
                result["suites"],
                dict(existing="pass", hidden="fail", starter="error", submission="error"),
            )
