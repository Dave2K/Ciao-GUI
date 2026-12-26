from __future__ import annotations

import importlib.util
import io
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "android"))
SPEC = importlib.util.spec_from_file_location("test_suite_module", ROOT / "scripts" / "test" / "test-suite.py")
assert SPEC is not None and SPEC.loader is not None
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class TestSuiteOutputTests(unittest.TestCase):
    def setUp(self) -> None:
        module.VERBOSE = False
        module.LOG_CHUNKS = []
        module.LOG_PATH = None

    def test_diagnostic_excerpt_prefers_stderr(self) -> None:
        self.assertEqual(
            module.diagnostic_excerpt("stdout detail", "first error\nsecond error"),
            "first error | second error",
        )

    def test_diagnostic_excerpt_falls_back_to_stdout(self) -> None:
        self.assertEqual(module.diagnostic_excerpt("failure detail", ""), "failure detail")

    def test_success_line_is_essential(self) -> None:
        self.assertEqual(module.result_line("Rust tests", "PASS"), "[PASS] Rust tests")

    def test_failure_line_includes_reason(self) -> None:
        self.assertEqual(
            module.result_line("Rust tests", "FAIL", "assertion failed"),
            "[FAIL] Rust tests - assertion failed",
        )

    def test_run_command_hides_success_output_by_default(self) -> None:
        completed = subprocess.CompletedProcess(["fake"], 0, "test detail\n", "")
        output = io.StringIO()
        with patch.object(module.shutil, "which", return_value="/usr/bin/fake"), patch.object(
            module.subprocess, "run", return_value=completed
        ), redirect_stdout(output):
            results = []
            module.run_command("Rust tests", ["fake"], {}, results)
        self.assertEqual(output.getvalue().strip(), "[PASS] Rust tests")
        self.assertNotIn("test detail", output.getvalue())
        self.assertEqual(results[0]["status"], "PASS")
        self.assertIn("test detail", module.LOG_CHUNKS[0])

    def test_run_command_shows_failure_reason_by_default(self) -> None:
        completed = subprocess.CompletedProcess(["fake"], 1, "long trace", "assertion failed")
        output = io.StringIO()
        with patch.object(module.shutil, "which", return_value="/usr/bin/fake"), patch.object(
            module.subprocess, "run", return_value=completed
        ), redirect_stdout(output):
            results = []
            module.run_command("Rust tests", ["fake"], {}, results)
        self.assertIn("[FAIL] Rust tests - assertion failed", output.getvalue())
        self.assertEqual(results[0]["reason"], "assertion failed")

    def test_verbose_mode_shows_full_output(self) -> None:
        module.VERBOSE = True
        completed = subprocess.CompletedProcess(["fake"], 0, "test detail\n", "")
        output = io.StringIO()
        with patch.object(module.shutil, "which", return_value="/usr/bin/fake"), patch.object(
            module.subprocess, "run", return_value=completed
        ), redirect_stdout(output):
            module.run_command("Rust tests", ["fake"], {}, [])
        self.assertIn("test detail", output.getvalue())
        self.assertIn("[PASS] Rust tests", output.getvalue())

    def test_python_unit_test_directories_exist_and_are_unique(self) -> None:
        directories = (
            "scripts/android/tests",
            "scripts/build/tests",
            "scripts/configure/google-drive/tests",
            "scripts/lib/tests",
            "scripts/run/tests",
            "scripts/setup/tests",
            "scripts/setup/update-environment/tests",
            "scripts/test/tests",
            "tools/android/app-test-runner",
            "tools/android",
            "tools/common",
        )
        self.assertEqual(len(directories), len(set(directories)))
        self.assertTrue(all((module.ROOT / path).is_dir() for path in directories))


if __name__ == "__main__":
    unittest.main()
