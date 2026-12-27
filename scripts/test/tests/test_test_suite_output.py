from __future__ import annotations

import importlib.util
import io
import subprocess
import symtable
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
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
        symbols = symtable.symtable(source, "test-suite.py", "exec")
        main_symbols = next(child for child in symbols.get_children() if child.get_name() == "main")
        self.assertTrue(main_symbols.lookup("report").is_global())

    def test_report_includes_name_and_one_dot_when_not_verbalized(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("TARGET android: android-ui-e2e")
        self.assertRegex(output.getvalue(), r"^\\[\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}\\] \\. TARGET android: android-ui-e2e\\n$")

    def test_report_uses_message_when_verbalized(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("test in corso", verbalize=True)
        self.assertRegex(output.getvalue(), r"^\\[\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}\\] test in corso\\n$")

    def test_report_prints_end_timestamp_without_second_dot(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("fine test", marker=False)
        self.assertRegex(output.getvalue(), r"^\\[\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}\\]\\n$")
        self.assertNotIn(".", output.getvalue())

    def test_diagnostic_excerpt_prefers_stderr(self) -> None:
        self.assertEqual(module.diagnostic_excerpt("stdout detail", "first error\\nsecond error"), "first error | second error")

    def test_diagnostic_excerpt_falls_back_to_stdout(self) -> None:
        self.assertEqual(module.diagnostic_excerpt("failure detail", ""), "failure detail")

    def test_success_line_is_essential(self) -> None:
        self.assertEqual(module.result_line("Rust tests", "PASS"), "[PASS] Rust tests")

    def test_failure_line_includes_reason(self) -> None:
        self.assertEqual(module.result_line("Rust tests", "FAIL", "assertion failed"), "[FAIL] Rust tests - assertion failed")

    def run_python_child(self, code: str, timeout: float = 300) -> tuple[list[dict], str, str]:
        output, errors, results = io.StringIO(), io.StringIO(), []
        module.TARGET_STEP_TIMEOUT = timeout
        command = [sys.executable, "-u", "-c", code]
        with patch.object(module.shutil, "which", return_value=sys.executable), redirect_stdout(output), redirect_stderr(errors):
            module.run_command("Python child", command, {}, results)
        return results, output.getvalue(), errors.getvalue()

    def test_run_command_streams_stdout_and_stderr_and_preserves_logs(self) -> None:
        results, output, errors = self.run_python_child(
            "import sys; print('stdout live'); print('stderr live', file=sys.stderr)"
        )
        self.assertEqual(results[0]["status"], "PASS")
        self.assertIn("stdout live", output)
        self.assertIn("stderr live", errors)
        self.assertIn("stdout live", module.LOG_CHUNKS[0])
        self.assertIn("stderr live", module.LOG_CHUNKS[0])
        self.assertIn("[PASS] Python child", output)

    def test_run_command_timeout_preserves_and_displays_partial_output(self) -> None:
        results, output, _ = self.run_python_child(
            "import time; print('partial output', flush=True); time.sleep(2)", timeout=0.15
        )
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertIn("TIMEOUT step dopo 0.15s", results[0]["reason"])
        self.assertIn("partial output", output)
        self.assertIn("partial output", module.LOG_CHUNKS[0])

    def test_run_command_classifies_nonzero_exit(self) -> None:
        results, output, errors = self.run_python_child(
            "import sys; print('assertion failed', file=sys.stderr); sys.exit(7)"
        )
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertEqual(results[0]["reason"], "assertion failed")
        self.assertIn("[FAIL] Python child - assertion failed", output)
        self.assertIn("assertion failed", errors)

    def test_python_unit_test_suites_exist_and_exclude_runtime_settings_test(self) -> None:
        suites = module.python_unit_test_suites()
        directories = [path.relative_to(module.ROOT).as_posix() for path, _ in suites]
        self.assertEqual(len(directories), len(set(directories)))
        self.assertTrue(all(path.is_dir() for path, _ in suites))
        self.assertEqual(len(suites), 11)
        runner_pattern = next(pattern for path, pattern in suites if path.name == "app-test-runner")
        self.assertEqual(runner_pattern, "test_app_test_runner.py")


if __name__ == "__main__":
    unittest.main()
