from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch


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


class FakeTerminal:
    def __init__(self, *, interactive: bool, value: str = "x") -> None:
        self.interactive = interactive
        self.value = value
        self.output = ""
        self.read_count = 0

    def isatty(self) -> bool:
        return self.interactive

    def fileno(self) -> int:
        return 57

    def read(self, size: int = -1) -> str:
        self.read_count += 1
        return self.value[:size]

    def write(self, value: str) -> int:
        self.output += value
        return len(value)

    def flush(self) -> None:
        pass


class CheckPullPauseTests(unittest.TestCase):
    def test_interactive_pause_waits_one_key_restores_terminal_and_clears(self) -> None:
        try:
            import termios
        except ImportError:
            self.skipTest("termios non disponibile su questo host")

        stdin = FakeTerminal(interactive=True)
        stdout = FakeTerminal(interactive=True)
        with (
            patch.object(CHK_PULL.sys, "stdin", stdin),
            patch.object(CHK_PULL.sys, "stdout", stdout),
            patch("termios.tcgetattr", return_value=["terminal-settings"]),
            patch("termios.tcsetattr") as restore,
            patch("tty.setcbreak") as set_cbreak,
            patch.object(CHK_PULL.subprocess, "run") as clear,
        ):
            CHK_PULL.pause_for_key_and_clear()

        set_cbreak.assert_called_once_with(57)
        self.assertEqual(stdin.read_count, 1)
        restore.assert_called_once_with(
            57, termios.TCSADRAIN, ["terminal-settings"]
        )
        self.assertIn("Premi un tasto per continuare...", stdout.output)
        clear.assert_called_once_with(["clear"], check=False)

    def test_non_interactive_pause_does_not_wait_or_clear(self) -> None:
        stdin = FakeTerminal(interactive=False)
        stdout = FakeTerminal(interactive=False)
        with (
            patch.object(CHK_PULL.sys, "stdin", stdin),
            patch.object(CHK_PULL.sys, "stdout", stdout),
            patch.object(CHK_PULL.subprocess, "run") as clear,
        ):
            CHK_PULL.pause_for_key_and_clear()

        self.assertEqual(stdin.read_count, 0)
        self.assertEqual(stdout.output, "")
        clear.assert_not_called()


if __name__ == "__main__":
    unittest.main()
