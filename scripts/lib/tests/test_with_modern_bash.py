#!/usr/bin/env python3
"""Isolated tests for the Homebrew Bash compatibility wrapper."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock

SCRIPT = Path(__file__).resolve().parents[1] / "with-modern-bash.py"
SPEC = importlib.util.spec_from_file_location("with_modern_bash", SCRIPT)
wrapper = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(wrapper)


class ModernBashWrapperTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.prefix = Path(self.temp.name)
        self.binary = self.prefix / "bin/bash"
        self.binary.parent.mkdir()
        self.binary.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        self.binary.chmod(0o755)
        self.run = Mock(side_effect=[
            subprocess.CompletedProcess([], 0, str(self.prefix), ""),
            subprocess.CompletedProcess([], 0, "5", ""),
        ])

    def tearDown(self):
        self.temp.cleanup()

    def test_resolves_homebrew_bash_major_five(self):
        result = wrapper.resolve_bash(lambda name: "/opt/homebrew/bin/brew", self.run)
        self.assertEqual(result, self.binary)
        self.assertEqual(self.run.call_count, 2)

    def test_rejects_missing_homebrew(self):
        with self.assertRaisesRegex(wrapper.WrapperError, "Homebrew non trovato"):
            wrapper.resolve_bash(lambda _: None, self.run)

    def test_rejects_missing_bash_binary(self):
        self.run.side_effect = [subprocess.CompletedProcess([], 0, str(self.prefix / "missing"), "")]
        with self.assertRaisesRegex(wrapper.WrapperError, "Bash Homebrew non installato"):
            wrapper.resolve_bash(lambda _: "/opt/homebrew/bin/brew", self.run)

    def test_rejects_bash_major_three(self):
        self.run.side_effect = [
            subprocess.CompletedProcess([], 0, str(self.prefix), ""),
            subprocess.CompletedProcess([], 0, "3", ""),
        ]
        with self.assertRaisesRegex(wrapper.WrapperError, "Bash >= 4 richiesto"):
            wrapper.resolve_bash(lambda _: "/opt/homebrew/bin/brew", self.run)

    def test_rejects_non_numeric_version(self):
        self.run.side_effect = [
            subprocess.CompletedProcess([], 0, str(self.prefix), ""),
            subprocess.CompletedProcess([], 0, "unknown", ""),
        ]
        with self.assertRaisesRegex(wrapper.WrapperError, "Impossibile verificare"):
            wrapper.resolve_bash(lambda _: "/opt/homebrew/bin/brew", self.run)

    def test_rejects_failed_brew_prefix(self):
        self.run.side_effect = [subprocess.CompletedProcess([], 1, "", "error")]
        with self.assertRaisesRegex(wrapper.WrapperError, "Bash Homebrew non installato"):
            wrapper.resolve_bash(lambda _: "/opt/homebrew/bin/brew", self.run)

    def test_main_executes_bash_with_all_arguments(self):
        executed = []
        result = wrapper.main(
            ["scripts/run/run-webOS-macos.sh", "--debug"],
            which=lambda _: "/opt/homebrew/bin/brew",
            run=self.run,
            execv=lambda path, args: executed.append((path, args)),
        )
        self.assertEqual(result, 0)
        self.assertEqual(executed, [(str(self.binary), [str(self.binary), "scripts/run/run-webOS-macos.sh", "--debug"])])

    def test_main_reports_exec_error(self):
        result = wrapper.main(
            ["script.sh"],
            which=lambda _: "/opt/homebrew/bin/brew",
            run=self.run,
            execv=lambda *_: (_ for _ in ()).throw(OSError("exec failed")),
        )
        self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
