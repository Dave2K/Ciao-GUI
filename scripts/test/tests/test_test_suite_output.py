from __future__ import annotations

import importlib.util
import io
import subprocess
import symtable
import sys
import threading
import time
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


class AndroidAvdPropagationTests(unittest.TestCase):
    def profile_project(self, *, avd_name: str | None, serial: str | None = None) -> dict:
        return {
            "execution": {
                "tools": {
                    "android": {
                        "app_test_runner": {
                            "profiles": {
                                "ui_e2e": {"avd_name": avd_name, "serial": serial}
                            }
                        }
                    }
                }
            }
        }

    def test_propagates_serial_for_configured_avd_when_other_avds_are_running(self) -> None:
        env = {}
        active = {
            "Medium_Phone_API_37.0": "emulator-5554",
            "Small_Tablet_API_37.0": "emulator-5556",
        }
        with patch.object(module, "running_avds", return_value=active):
            selected = module.propagate_android_serial(
                env, self.profile_project(avd_name="Medium_Phone_API_37.0"),
                "adb", "emulator",
            )
        self.assertEqual(selected, "emulator-5554")
        self.assertEqual(env["CIAO_GUI_ANDROID_SERIAL"], "emulator-5554")

    def test_uses_the_only_active_avd_when_profile_does_not_name_one(self) -> None:
        env = {}
        with patch.object(
            module, "running_avds",
            return_value={"Medium_Phone_API_37.0": "emulator-5554"},
        ):
            selected = module.propagate_android_serial(
                env, self.profile_project(avd_name=None), "adb", "emulator",
            )
        self.assertEqual(selected, "emulator-5554")
        self.assertEqual(env["CIAO_GUI_ANDROID_SERIAL"], "emulator-5554")

    def test_rejects_multiple_active_avds_without_explicit_profile_selection(self) -> None:
        with patch.object(
            module, "running_avds",
            return_value={
                "Medium_Phone_API_37.0": "emulator-5554",
                "Small_Tablet_API_37.0": "emulator-5556",
            },
        ):
            with self.assertRaisesRegex(module.AvdSelectionError, "Impostare avd_name o serial"):
                module.propagate_android_serial(
                    {}, self.profile_project(avd_name=None), "adb", "emulator",
                )

    def test_captures_configured_avd_initially_running(self) -> None:
        with patch.object(
            module, "running_avds",
            return_value={"Medium_Phone_API_37.0": "emulator-5554"},
        ):
            serial = module.capture_android_target_avd_state(
                self.profile_project(avd_name="Medium_Phone_API_37.0"),
                "adb", "emulator",
            )
        self.assertEqual(serial, "emulator-5554")

    def test_captures_configured_avd_initially_stopped(self) -> None:
        with patch.object(module, "running_avds", return_value={}):
            serial = module.capture_android_target_avd_state(
                self.profile_project(avd_name="Medium_Phone_API_37.0"),
                "adb", "emulator",
            )
        self.assertIsNone(serial)

    def test_captures_avd_state_from_named_android_suite_profile(self) -> None:
        project = self.profile_project(avd_name=None)
        project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["android_suite_prepare"] = {
            "avd_name": "Medium_Phone_API_37.0",
            "serial": None,
        }
        with patch.object(
            module, "running_avds",
            return_value={"Medium_Phone_API_37.0": "emulator-5554"},
        ):
            serial = module.capture_android_target_avd_state(
                project, "adb", "emulator", profile_name="android_suite_prepare",
            )
        self.assertEqual(serial, "emulator-5554")

    def test_aggregate_cleanup_stops_only_avd_started_by_suite(self) -> None:
        active = {"Medium_Phone_API_37.0": "emulator-5554"}
        devices_after_shutdown = subprocess.CompletedProcess(
            ["adb", "devices"], 0, "List of devices attached\n", "",
        )
        with patch.object(module, "running_avds", return_value=active), patch.object(
            module.subprocess, "run",
            side_effect=[
                subprocess.CompletedProcess(["adb", "-s", "emulator-5554", "emu", "kill"], 0, "", ""),
                devices_after_shutdown,
            ],
        ) as run:
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Medium_Phone_API_37.0",
                initial_serial=None, selected_serial="emulator-5554", timeout=1,
            )
        self.assertIn("arrestato", message)
        self.assertEqual(run.call_args_list[0].args[0], ["adb", "-s", "emulator-5554", "emu", "kill"])

    def test_aggregate_cleanup_preserves_preexisting_avd(self) -> None:
        with patch.object(
            module, "running_avds",
            return_value={"Medium_Phone_API_37.0": "emulator-5554"},
        ), patch.object(module.subprocess, "run") as run:
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Medium_Phone_API_37.0",
                initial_serial="emulator-5554", selected_serial="emulator-5554",
            )
        self.assertIn("mantenuto acceso", message)
        run.assert_not_called()

    def test_aggregate_cleanup_does_not_kill_an_avd_already_stopped(self) -> None:
        with patch.object(module, "running_avds", return_value={}), patch.object(
            module.subprocess, "run",
        ) as run:
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Medium_Phone_API_37.0",
                initial_serial=None, selected_serial="emulator-5554",
            )
        self.assertIn("già spento", message)
        run.assert_not_called()

    def test_aggregate_app_cleanup_stops_configured_package_on_selected_serial(self) -> None:
        env = {"ADB": "/sdk/platform-tools/adb", "CIAO_GUI_ANDROID_SERIAL": "emulator-5554"}
        project = {
            "execution": {
                "tools": {
                    "android": {
                        "app_test_runner": {
                            "profiles": {
                                "ui_e2e": {"app_package": "com.dave2k.ciaogui"}
                            }
                        }
                    }
                }
            }
        }
        expected = {"status": "PASS", "verified": True}
        with patch.object(module, "force_stop_and_verify", return_value=expected) as stop:
            result = module.cleanup_android_target_app(env, project)
        self.assertEqual(result, expected)
        stop.assert_called_once_with(
            "/sdk/platform-tools/adb", "emulator-5554",
            "com.dave2k.ciaogui", timeout=30,
        )

    def test_aggregate_app_cleanup_skips_when_no_device_serial_was_selected(self) -> None:
        self.assertIsNone(module.cleanup_android_target_app({}, {}))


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
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] \. TARGET android: android-ui-e2e\n$")

    def test_report_uses_message_when_verbalized(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("test in corso", verbalize=True)
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] test in corso\n$")

    def test_report_prints_end_timestamp_without_second_dot(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("fine test", marker=False)
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\]\n$")
        self.assertNotIn(".", output.getvalue())

    def test_diagnostic_excerpt_prefers_stderr(self) -> None:
        self.assertEqual(module.diagnostic_excerpt("stdout detail", "first error\nsecond error"), "first error | second error")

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

    def test_stream_is_forwarded_before_child_exits(self) -> None:
        class SignalingStream(io.StringIO):
            def __init__(self) -> None:
                super().__init__()
                self.written = threading.Event()

            def write(self, value: str) -> int:
                result = super().write(value)
                if "early output" in value:
                    self.written.set()
                return result

        sink = SignalingStream()
        command = [sys.executable, "-u", "-c", "import time; print('early output', flush=True); time.sleep(0.6)"]
        result: list = []
        worker = threading.Thread(
            target=lambda: result.append(
                module.run_streaming_process(command, cwd=ROOT, env={}, timeout=2)
            )
        )
        with patch.object(module.sys, "stdout", sink):
            worker.start()
            self.assertTrue(sink.written.wait(0.3), "child output was not forwarded while it was running")
            self.assertTrue(worker.is_alive(), "child had already exited before output was observed")
            worker.join(timeout=2)
        self.assertFalse(worker.is_alive())
        self.assertEqual(result[0].returncode, 0)

    def test_keyboard_interrupt_terminates_child(self) -> None:
        class FakeProcess:
            def __init__(self) -> None:
                self.stdout = io.StringIO("")
                self.stderr = io.StringIO("")
                self.pid = 43210
                self.returncode = None
                self.terminated = False

            def poll(self):
                return self.returncode

            def terminate(self) -> None:
                self.terminated = True
                self.returncode = -15

            def wait(self, timeout=None):
                return self.returncode

            def kill(self) -> None:
                self.returncode = -9

        process = FakeProcess()
        with patch.object(module.subprocess, "Popen", return_value=process), patch.object(
            module.os, "killpg"
        ) as killpg, patch.object(module.queue.Queue, "get", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                module.run_streaming_process(["fake"], cwd=ROOT, env={}, timeout=10)
        killpg.assert_called_once_with(process.pid, module.signal.SIGTERM)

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
