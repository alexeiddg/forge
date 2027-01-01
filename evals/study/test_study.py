import shutil
import tempfile
import unittest
from pathlib import Path

from study import ROOT, grade, run


class Study(unittest.TestCase):
    def test_invalid_suite(self):
        for tests in (
            b"",
            b"import nonexistent_fixture",
            b"""import unittest
class Test(unittest.TestCase):
    @unittest.skip("disabled")
    def test_skip(self): pass
""",
        ):
            self.assertEqual(run(b"", "test_change.py", tests), "error")

    def test_submission(self):
        with tempfile.TemporaryDirectory() as directory:
            case = ROOT / "relay"
            path = shutil.copytree(case / "app", Path(directory) / "trial")
            self.assertIn("inputs", grade("relay", path)["failures"])
            shutil.copyfile(case / "reference.py", path / "service.py")
            change = path / "test_change.py"
            change.symlink_to(case / "hidden.py")
            self.assertIn("inputs", grade("relay", path)["failures"])
            change.unlink()
            shutil.copyfile(case / "hidden.py", change)
            result = grade("relay", path)
            self.assertTrue(result["passed"], result)
            self.assertEqual(len(result["caught"]), 4)
            shutil.copyfile(case / "app/test_public.py", change)
            self.assertIn("original", grade("relay", path)["failures"])
            (path / "TASK.md").write_text("")
            self.assertIn("inputs", grade("relay", path)["failures"])
