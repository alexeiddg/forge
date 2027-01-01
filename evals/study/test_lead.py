import tempfile
import unittest
from pathlib import Path

from lead import reveal
from study import ROOT, run


class Lead(unittest.TestCase):
    def test_public_green_with_one_real_defect(self):
        for packet, bad in (("A", "ledger"), ("B", "relay")):
            with self.subTest(packet=packet), tempfile.TemporaryDirectory() as d:
                reveal(Path(d), packet)
                for case in ("ledger", "relay"):
                    folder = Path(d) / case
                    self.assertFalse((folder / "hidden.py").exists())
                    code = (folder / "service.py").read_bytes()
                    self.assertEqual(
                        run(code, "test_public.py", (folder / "test_public.py").read_bytes()),
                        "pass",
                    )
                    regression = (folder / "test_change.py").read_bytes()
                    self.assertEqual(run(code, "test_change.py", regression), "pass")
                    self.assertEqual(
                        run(
                            (ROOT / case / "app/service.py").read_bytes(),
                            "test_change.py",
                            regression,
                        ),
                        "fail",
                    )
                    self.assertEqual(
                        run(code, "hidden.py", (ROOT / case / "hidden.py").read_bytes()),
                        "fail" if case == bad else "pass",
                    )
