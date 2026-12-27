from __future__ import annotations

import importlib.util
import io
import subprocess
import symtable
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
        module.COMMAND_TIMEOUT = 900
        module.TARGET_STEP_TIMEOUT = 300


    def test_main_does_not_shadow_report_function(self) -> None:
        source = (ROOT / "scripts" / "test" / "test-suite.py").read_text(encoding="utf-8")
        module_symbols = symtable.symtable(source, "test-suite.py", "exec")
        main_symbols = next(child for child in module_symbols.get_children() if child.get_name() == "main")
        self.assertTrue(main_symbols.lookup("report").is_global())

    def test_report_uses_one_dot_when_not_verbalized(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("test in corso", verbalize=False)
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] \. $")

    def test_report_uses_message_when_verbalized(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("test in corso", verbalize=True)
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] test in corso\n$")

    def test_report_prints_end_timestamp_without_second_dot(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("fine test", verbalize=False, marker=False)
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\]\n$")
        self.assertNotIn(".", output.getvalue())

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

    def test_run_command_reports_timeout_as_failure(self) -> None:
        output = io.StringIO()
        with patch.object(module.shutil, "which", return_value="/usr/bin/fake"), patch.object(
            module.subprocess, "run", side_effect=subprocess.TimeoutExpired(["fake"], 12, output="partial output")
        ), redirect_stdout(output):
            results = []
            module.TARGET_STEP_TIMEOUT = 12
            module.run_command("Slow test", ["fake"], {}, results)
        self.assertIn("[FAIL] Slow test - TIMEOUT step dopo 12s", output.getvalue())
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertEqual(results[0]["reason"], "TIMEOUT step dopo 12s")
        self.assertIn("partial output", module.LOG_CHUNKS[0])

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

    def test_python_unit_test_suites_exist_and_exclude_runtime_settings_test(self) -> None:
        suites = module.python_unit_test_suites()
        relative_directories = [path.relative_to(module.ROOT).as_posix() for path, _ in suites]
        self.assertEqual(len(relative_directories), len(set(relative_directories)))
        self.assertTrue(all(path.is_dir() for path, _ in suites))
        self.assertEqual(len(suites), 11)
        android_runner = next(pattern for path, pattern in suites if path.name == "app-test-runner")
        self.assertEqual(android_runner, "test_app_test_runner.py")


if __name__ == "__main__":
    unittest.main()
