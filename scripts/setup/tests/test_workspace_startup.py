from __future__ import annotations
import importlib.util
import io
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "workspace-startup.py"
SPEC = importlib.util.spec_from_file_location("workspace_startup", MODULE_PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)

class WorkspaceStartupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve() / "Ciao-GUI"
        (self.root / "scripts/setup").mkdir(parents=True)
        for filename in module.STEPS:
            (self.root / "scripts/setup" / filename).touch()

    def tearDown(self):
        self.temp.cleanup()

    def test_runs_both_scripts_in_order(self):
        results = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 0)]
        with patch.object(module.subprocess, "run", side_effect=results) as runner:
            self.assertEqual(module.run_steps(self.root), 0)
        self.assertEqual(runner.call_count, 2)
        calls = [call.args[0] for call in runner.call_args_list]
        self.assertEqual([Path(call[1]).name for call in calls], list(module.STEPS))
        for call in runner.call_args_list:
            self.assertEqual(call.kwargs["cwd"], self.root)
            self.assertFalse(call.kwargs["check"])

    def test_stops_after_first_script_fails(self):
        with redirect_stderr(io.StringIO()):
            with patch.object(module.subprocess, "run", return_value=subprocess.CompletedProcess([], 7)) as runner:
                self.assertEqual(module.run_steps(self.root), 7)
        runner.assert_called_once()

    def test_propagates_second_script_failure(self):
        results = [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 9)]
        with redirect_stderr(io.StringIO()):
            with patch.object(module.subprocess, "run", side_effect=results):
                self.assertEqual(module.run_steps(self.root), 9)

    def test_normalizes_signal_exit_code(self):
        with redirect_stderr(io.StringIO()):
            with patch.object(module.subprocess, "run", return_value=subprocess.CompletedProcess([], -15)):
                self.assertEqual(module.run_steps(self.root), 143)

    def test_handles_script_start_error(self):
        with redirect_stderr(io.StringIO()):
            with patch.object(module.subprocess, "run", side_effect=OSError("not executable")):
                self.assertEqual(module.run_steps(self.root), 1)

    def test_repository_root_is_derived_from_script(self):
        self.assertEqual(module.repository_root(self.root / "scripts/setup/workspace-startup.py"), self.root)

    def test_waits_on_interactive_terminal(self):
        class InteractiveInput:
            @staticmethod
            def isatty(): return True
        with patch.object(module.sys, "stdin", InteractiveInput()):
            with patch("builtins.input") as prompt: module.wait_for_close()
        prompt.assert_called_once_with("Premi INVIO per chiudere...")

    def test_vscode_shows_prompt_without_waiting(self):
        class InteractiveInput:
            @staticmethod
            def isatty(): return True
        with patch.object(module.sys, "stdin", InteractiveInput()):
            with patch("builtins.input") as prompt, patch("builtins.print") as output:
                module.wait_for_close(vscode=True)
        prompt.assert_not_called()
        output.assert_called_once_with("Premi INVIO per chiudere...", flush=True)

    def test_vscode_shows_prompt_even_without_tty(self):
        class NonInteractiveInput:
            @staticmethod
            def isatty(): return False
        with patch.object(module.sys, "stdin", NonInteractiveInput()):
            with patch("builtins.input") as prompt, patch("builtins.print") as output:
                module.wait_for_close(vscode=True)
        prompt.assert_not_called()
        output.assert_called_once_with("Premi INVIO per chiudere...", flush=True)

    def test_skips_wait_on_non_interactive_input(self):
        class NonInteractiveInput:
            @staticmethod
            def isatty(): return False
        with patch.object(module.sys, "stdin", NonInteractiveInput()):
            with patch("builtins.input") as prompt: module.wait_for_close()
        prompt.assert_not_called()

    def test_eof_does_not_break_shutdown(self):
        class InteractiveInput:
            @staticmethod
            def isatty(): return True
        with patch.object(module.sys, "stdin", InteractiveInput()):
            with patch("builtins.input", side_effect=EOFError): module.wait_for_close()

if __name__ == "__main__":
    unittest.main()
