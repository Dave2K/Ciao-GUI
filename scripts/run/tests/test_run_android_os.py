#!/usr/bin/env python3
"""Test isolati del launcher Android Python."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "run-androidOS.py"
SPEC = importlib.util.spec_from_file_location("run_android_os", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Impossibile caricare lo script sotto test: {SCRIPT}")
LAUNCHER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LAUNCHER)


class AndroidLauncherTests(unittest.TestCase):
    def test_command_delegates_to_shared_runner_and_preserves_arguments(self):
        command = LAUNCHER.build_command(["-c", "/tmp/android-params.json", "--scenario", "run_debug"])
        self.assertEqual(
            command,
            [
                sys.executable,
                str(LAUNCHER.RUNNER),
                "-c",
                "/tmp/android-params.json",
                "--scenario",
                "run_debug",
            ],
        )

    @mock.patch.object(LAUNCHER.sys, "platform", "win32")
    @mock.patch.object(LAUNCHER.subprocess, "run")
    def test_rejects_non_linux_host(self, run):
        self.assertEqual(LAUNCHER.main([]), 1)
        run.assert_not_called()

    @mock.patch.object(LAUNCHER, "RUNNER", Path("/missing/app-test-runner.py"))
    @mock.patch.object(LAUNCHER.subprocess, "run")
    def test_reports_missing_shared_runner(self, run):
        with mock.patch.object(LAUNCHER.sys, "platform", "linux"):
            self.assertEqual(LAUNCHER.main([]), 1)
        run.assert_not_called()

    @mock.patch.object(LAUNCHER.subprocess, "run")
    def test_propagates_runner_exit_code_and_uses_repository_root(self, run):
        run.return_value = subprocess.CompletedProcess([], 7)
        with mock.patch.object(LAUNCHER.sys, "platform", "linux"):
            result = LAUNCHER.main(["-c", "custom.json", "--scenario", "run_debug"])
        self.assertEqual(result, 7)
        run.assert_called_once_with(
            [
                sys.executable,
                str(LAUNCHER.RUNNER),
                "-c",
                "custom.json",
                "--scenario",
                "run_debug",
            ],
            cwd=LAUNCHER.ROOT,
            check=False,
        )

    @mock.patch.object(LAUNCHER.subprocess, "run", side_effect=OSError("spawn failed"))
    def test_reports_process_start_error(self, run):
        with mock.patch.object(LAUNCHER.sys, "platform", "linux"):
            self.assertEqual(LAUNCHER.main([]), 1)



if __name__ == "__main__":
    unittest.main(verbosity=2)
