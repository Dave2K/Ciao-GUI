from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[2] / "chk-pull.py"
SPEC = importlib.util.spec_from_file_location("ciao_gui_chk_pull", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
CHK_PULL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHK_PULL)


class CheckPullDefaultBranchTests(unittest.TestCase):
    def test_default_branch_is_main(self) -> None:
        self.assertEqual(CHK_PULL.parse_args([]).branch, "main")

    def test_explicit_branch_overrides_default(self) -> None:
        self.assertEqual(CHK_PULL.parse_args(["--branch", "da-sistemare"]).branch, "da-sistemare")


if __name__ == "__main__":
    unittest.main()
