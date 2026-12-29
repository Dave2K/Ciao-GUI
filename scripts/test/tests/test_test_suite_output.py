from __future__ import annotations

import importlib.util
import json
import io
import subprocess
import symtable
import sys
import threading
import time
import unittest
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "android"))
SPEC = importlib.util.spec_from_file_location("test_suite_module", ROOT / "scripts" / "test" / "test-suite.py")
assert SPEC is not None and SPEC.loader is not None
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class AndroidAvdPropagationTests(unittest.TestCase):
    def test_android_final_cleanup_profiles_use_ten_second_wait_and_thirty_second_timeout(self) -> None:
        project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
        profiles = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]
        for name in ("ui_e2e", "android_suite_settings"):
            with self.subTest(profile=name):
                self.assertEqual(profiles[name]["wait_time"], 10)
                self.assertEqual(profiles[name]["cleanup_timeout"], 30)

    def fake_adb_process(self, stdout: str, returncode: int = 0):
        process = Mock()
        process.returncode = returncode
        process.communicate.return_value = (stdout, None)
        process.poll.return_value = returncode
        return process

    def test_propagates_the_avd_selected_for_this_run(self) -> None:
        env = {}
        active = {
            "Phone": "emulator-5554",
            "Tablet": "emulator-5556",
        }
        with patch.object(module, "running_avds", return_value=active):
            selected = module.propagate_android_serial(
                env, "adb", "emulator", "Tablet",
            )
        self.assertEqual(selected, "emulator-5556")
        self.assertEqual(env["CIAO_GUI_ANDROID_SERIAL"], "emulator-5556")

    def test_propagation_fails_if_selected_avd_is_not_running(self) -> None:
        with patch.object(module, "running_avds", return_value={"Phone": "emulator-5554"}):
            with self.assertRaisesRegex(module.AvdSelectionError, "Tablet"):
                module.propagate_android_serial({}, "adb", "emulator", "Tablet")

    def test_captures_selected_avd_initially_running(self) -> None:
        with patch.object(module, "running_avds", return_value={"Tablet": "emulator-5556"}):
            serial = module.capture_android_target_avd_state(
                "adb", "emulator", avd_name="Tablet",
            )
        self.assertEqual(serial, "emulator-5556")

    def test_captures_selected_avd_initially_stopped(self) -> None:
        with patch.object(module, "running_avds", return_value={}):
            serial = module.capture_android_target_avd_state(
                "adb", "emulator", avd_name="Tablet",
            )
        self.assertIsNone(serial)

    def test_aggregate_cleanup_stops_only_avd_started_by_suite(self) -> None:
        active = {"Pixel_Phone": "emulator-5554"}
        devices_after_shutdown = "List of devices attached\n"
        with patch.object(module, "running_avds", return_value=active), patch.object(
            module.subprocess, "Popen",
            side_effect=[
                self.fake_adb_process(""),
                self.fake_adb_process(devices_after_shutdown),
            ],
        ) as run:
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Pixel_Phone",
                initial_serial=None, selected_serial="emulator-5554",
                timeout=1, warning_after=5, adb_timeout=15,
            )
        self.assertIn("arrestato", message)
        self.assertEqual(run.call_args_list[0].args[0], ["adb", "-s", "emulator-5554", "emu", "kill"])

    def test_aggregate_cleanup_warns_and_continues_until_avd_disconnects(self) -> None:
        module.VERBOSE = True
        active = {"Pixel_Phone": "emulator-5554"}
        devices_present = "List of devices attached\nemulator-5554\tdevice\n"
        devices_absent = "List of devices attached\n"
        clock = [0.0]
        output = io.StringIO()

        with (
            patch.object(module, "running_avds", return_value=active),
            patch.object(module.subprocess, "Popen", side_effect=[
                self.fake_adb_process(""),
                self.fake_adb_process(devices_present),
                self.fake_adb_process(devices_present),
                self.fake_adb_process(devices_absent),
            ]),
            patch.object(module.time, "monotonic", side_effect=lambda: clock[0]),
            patch.object(
                module.time, "sleep",
                side_effect=lambda seconds: clock.__setitem__(0, clock[0] + seconds),
            ),
            redirect_stdout(output),
        ):
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Pixel_Phone",
                initial_serial=None, selected_serial="emulator-5554",
                timeout=2, warning_after=0.2, adb_timeout=15,
            )

        self.assertIn("arrestato", message)
        self.assertIn("WARNING [Android/test-suite]", output.getvalue())
        self.assertIn("emulator-5554", output.getvalue())
        self.assertIn("wait_time=0.2s", output.getvalue())
        self.assertIn("[PASS] Ripristino stato iniziale AVD:", output.getvalue())
        self.assertIn("arrestato e disconnesso da ADB", output.getvalue())

    def test_aggregate_cleanup_hard_timeout_reports_last_adb_state(self) -> None:
        active = {"Pixel_Phone": "emulator-5554"}
        devices_present = "List of devices attached\nemulator-5554\tdevice\n"
        clock = [0.0]

        with (
            patch.object(module, "running_avds", return_value=active),
            patch.object(module.subprocess, "Popen", side_effect=[
                self.fake_adb_process(""),
                self.fake_adb_process(devices_present),
            ]),
            patch.object(module.time, "monotonic", side_effect=lambda: clock[0]),
            patch.object(
                module.time, "sleep",
                side_effect=lambda seconds: clock.__setitem__(0, clock[0] + seconds),
            ),
            self.assertRaisesRegex(module.AvdSelectionError, "TIMEOUT.*ancora presente"),
        ):
            module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Pixel_Phone",
                initial_serial=None, selected_serial="emulator-5554",
                timeout=0.4, warning_after=2, adb_timeout=15,
            )

    def test_aggregate_cleanup_preserves_preexisting_avd(self) -> None:
        with patch.object(
            module, "running_avds",
            return_value={"Pixel_Phone": "emulator-5554"},
        ), patch.object(module.subprocess, "Popen") as run:
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Pixel_Phone",
                initial_serial="emulator-5554", selected_serial="emulator-5554",
                timeout=120, warning_after=5, adb_timeout=15,
            )
        self.assertIn("mantenuto acceso", message)
        run.assert_not_called()

    def test_aggregate_cleanup_does_not_kill_an_avd_already_stopped(self) -> None:
        with patch.object(module, "running_avds", return_value={}), patch.object(
            module.subprocess, "Popen",
        ) as run:
            message = module.finalize_android_target_avd(
                "adb", "emulator", avd_name="Pixel_Phone",
                initial_serial=None, selected_serial="emulator-5554",
                timeout=120, warning_after=5, adb_timeout=15,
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
                                "ui_e2e": {"app_package": "com.dave2k.ciaogui", "cleanup_timeout": 75, "wait_time": 5, "adb_timeout": 15}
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
            "com.dave2k.ciaogui", timeout=75, warning_after=5, adb_timeout=15,
        )

    def test_aggregate_app_cleanup_skips_when_no_device_serial_was_selected(self) -> None:
        self.assertIsNone(module.cleanup_android_target_app({}, {}))


class TestSuiteOutputTests(unittest.TestCase):
    def setUp(self) -> None:
        module.VERBOSE = False
        module.LOG_CHUNKS = []
        module.LOG_PATH = None
        module.COMMAND_TIMEOUT = 60
        module.TARGET_STEP_TIMEOUT = 30

    def test_suite_timeouts_are_loaded_from_selected_project_document(self) -> None:
        project = {
            "execution": {
                "tools": {
                    "test_suite": {
                        "command_timeout": 240,
                        "target_step_timeout": 75,
                    }
                }
            }
        }
        self.assertEqual(module.load_test_suite_timeouts(project), (240, 75))

    def test_suite_timeouts_reject_non_integer_or_non_positive_values(self) -> None:
        for value in (True, 1.5, 0, -1, "60"):
            with self.subTest(value=value):
                project = {
                    "execution": {
                        "tools": {
                            "test_suite": {
                                "command_timeout": value,
                                "target_step_timeout": 30,
                            }
                        }
                    }
                }
                with self.assertRaisesRegex(module.ProjectConfigError, "command_timeout"):
                    module.load_test_suite_timeouts(project)

    def test_suite_timeouts_reject_malformed_parent_sections(self) -> None:
        for project in ({}, {"execution": {"tools": None}}):
            with self.subTest(project=project):
                with self.assertRaises(module.ProjectConfigError):
                    module.load_test_suite_timeouts(project)

    def test_suite_timeouts_reject_missing_and_unknown_keys(self) -> None:
        with self.assertRaisesRegex(module.ProjectConfigError, "target_step_timeout"):
            module.load_test_suite_timeouts({
                "execution": {"tools": {"test_suite": {"command_timeout": 60}}}
            })
        with self.assertRaisesRegex(module.ProjectConfigError, "unexpected"):
            module.load_test_suite_timeouts({
                "execution": {"tools": {"test_suite": {
                    "command_timeout": 60,
                    "target_step_timeout": 30,
                    "unexpected": 1,
                }}}
            })

    def test_android_gradle_path_selects_latest_installed_release(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            install = root / "build/android/cache/tools/gradle"
            for version in ("9.8.2", "9.9.4"):
                binary = install / f"gradle-{version}" / "bin/gradle"
                binary.parent.mkdir(parents=True, exist_ok=True)
                binary.write_text("", encoding="utf-8")
            project = {
                "execution": {
                    "environment": {
                        "platform": {
                            "linux": {
                                "targets": {
                                    "android": {
                                        "modules": {
                                            "gradle": {"install_directory": "build/android/cache/tools/gradle"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            self.assertEqual(
                module.android_gradle_executable(project, root),
                install / "gradle-9.9.4/bin/gradle",
            )

    def test_android_gradle_path_rejects_escape_and_missing_install_directory(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "linux": {
                            "targets": {
                                "android": {
                                    "modules": {
                                        "gradle": {"install_directory": "../outside"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(module.ProjectConfigError, "rimanere nella repository"):
            module.android_gradle_executable(project, Path("/tmp/ciao-project"))
        missing_project = {"execution": {"environment": {"platform": {"linux": {}}}}}
        with self.assertRaisesRegex(module.ProjectConfigError, "install_directory"):
            module.android_gradle_executable(missing_project)

    def test_app_test_runner_command_forwards_config_and_avd(self) -> None:
        command = module.app_test_runner_command(
            "ui_e2e", config_path="fixtures/project-test.json", avd_name="Tablet",
        )
        self.assertEqual(
            command,
            [
                sys.executable,
                str(module.ROOT / "tools" / "android" / "app-test-runner" / "app-test-runner.py"),
                "--scenario", "ui_e2e",
                "-c", "fixtures/project-test.json",
                "--avd-name", "Tablet",
            ],
        )

    def test_app_test_runner_command_omits_unselected_config_and_avd(self) -> None:
        command = module.app_test_runner_command("android_suite_prepare")
        self.assertNotIn("-c", command)
        self.assertNotIn("--avd-name", command)

    def test_native_ui_e2e_command_forwards_selected_project_config(self) -> None:
        command = module.native_ui_e2e_command(
            "desktop", config_path="fixtures/project-test.json",
        )
        self.assertEqual(
            command,
            [
                sys.executable,
                str(module.ROOT / "scripts" / "test" / "test-native-ui-e2e.py"),
                "--target", "desktop",
                "-c", "fixtures/project-test.json",
            ],
        )

    def test_native_ui_e2e_command_omits_config_when_not_selected(self) -> None:
        command = module.native_ui_e2e_command("android")
        self.assertNotIn("-c", command)

    def test_main_does_not_shadow_report_function(self) -> None:
        source = (ROOT / "scripts" / "test" / "test-suite.py").read_text(encoding="utf-8")
        symbols = symtable.symtable(source, "test-suite.py", "exec")
        main_symbols = next(child for child in symbols.get_children() if child.get_name() == "main")
        self.assertTrue(main_symbols.lookup("report").is_global())

    def test_report_is_silent_by_default(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("TARGET android: android-ui-e2e")
        self.assertEqual(output.getvalue(), "")

    def test_report_uses_message_when_verbalized(self) -> None:
        module.VERBOSE = True
        output = io.StringIO()
        with redirect_stdout(output):
            module.report("test in corso", verbalize=True)
        self.assertRegex(output.getvalue(), r"^\[\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\] test in corso\n$")

    def test_report_prints_end_timestamp_without_second_dot(self) -> None:
        module.VERBOSE = True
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

    def test_android_target_on_unsupported_host_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            report_dir = Path(temporary) / "reports"
            output = io.StringIO()
            with redirect_stdout(output):
                result = module.emit_skipped_target("android", "macos", "linux", report_dir)

            self.assertEqual(result, 0)
            self.assertEqual(output.getvalue(), "PASS=0 FAIL=0 BLOCKED=0\n")
            report_path = report_dir / "test-suite-target-android.json"
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["host"], "macos")
            self.assertEqual(report["target"], "android")
            self.assertEqual(report["summary"]["SKIP"], 1)
            self.assertIn(
                "supportato solo su host linux",
                (report_dir / "test-suite-target-android.log").read_text(encoding="utf-8"),
            )

    def test_concise_summary_shows_only_fail_and_blocked_details(self) -> None:
        output = io.StringIO()
        counts = {"PASS": 3, "FAIL": 1, "BLOCKED": 1, "SKIP": 2}
        results = [
            {"name": "passed test", "status": "PASS"},
            {"name": "failed test", "status": "FAIL", "reason": "assertion failed"},
            {"name": "blocked test", "status": "BLOCKED", "reason": "AVD unavailable"},
            {"name": "skipped test", "status": "SKIP", "reason": "not applicable"},
        ]
        with redirect_stdout(output):
            module.emit_summary(
                counts, results,
                report_path=ROOT / "build/report.json",
                log_path=ROOT / "build/report.log",
            )
        self.assertEqual(
            output.getvalue(),
            "[FAIL] failed test - assertion failed\n"
            "[BLOCKED] blocked test - AVD unavailable\n"
            "PASS=3 FAIL=1 BLOCKED=1\n",
        )

    def test_concise_summary_has_only_counts_when_everything_passes(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            module.emit_summary(
                {"PASS": 3, "FAIL": 0, "BLOCKED": 0, "SKIP": 2},
                [{"name": "passed test", "status": "PASS"}],
                report_path=ROOT / "build/report.json",
                log_path=ROOT / "build/report.log",
            )
        self.assertEqual(output.getvalue(), "PASS=3 FAIL=0 BLOCKED=0\n")

    def run_python_child(self, code: str, timeout: float = 300) -> tuple[list[dict], str, str]:
        output, errors, results = io.StringIO(), io.StringIO(), []
        module.TARGET_STEP_TIMEOUT = timeout
        command = [sys.executable, "-u", "-c", code]
        with patch.object(module.shutil, "which", return_value=sys.executable), redirect_stdout(output), redirect_stderr(errors):
            module.run_command("Python child", command, {}, results)
        return results, output.getvalue(), errors.getvalue()

    def test_run_command_is_quiet_on_success_by_default_and_preserves_logs(self) -> None:
        results, output, errors = self.run_python_child(
            "import sys; print('stdout live'); print('stderr live', file=sys.stderr)"
        )
        self.assertEqual(results[0]["status"], "PASS")
        self.assertEqual(output, "")
        self.assertEqual(errors, "")
        self.assertIn("stdout live", module.LOG_CHUNKS[0])
        self.assertIn("stderr live", module.LOG_CHUNKS[0])

    def test_run_command_shows_warning_lines_in_silent_mode(self) -> None:
        results, output, errors = self.run_python_child(
            "import sys; "
            "print('ordinary stdout'); "
            "print('WARNING [Android/ADB]: command still running'); "
            "print('AVVISO: cleanup requires attention', file=sys.stderr); "
            "print('DeprecationWarning: legacy API', file=sys.stderr); "
            "print('ordinary stderr', file=sys.stderr)"
        )
        self.assertEqual(results[0]["status"], "PASS")
        self.assertIn("WARNING [Android/ADB]", output)
        self.assertNotIn("ordinary stdout", output)
        self.assertIn("AVVISO: cleanup requires attention", errors)
        self.assertIn("DeprecationWarning: legacy API", errors)
        self.assertNotIn("ordinary stderr", errors)
        self.assertIn("ordinary stdout", module.LOG_CHUNKS[0])
        self.assertIn("ordinary stderr", module.LOG_CHUNKS[0])

    def test_silent_print_forwards_warning_lines_only(self) -> None:
        output, errors = io.StringIO(), io.StringIO()
        with redirect_stdout(output), redirect_stderr(errors):
            module.print("ordinary progress")
            module.print("WARNING [Android/test-suite]: operation is still running")
            module.print("AVVISO: cleanup non riuscito", file=sys.stderr)
        self.assertEqual(
            output.getvalue(),
            "WARNING [Android/test-suite]: operation is still running\n",
        )
        self.assertEqual(errors.getvalue(), "AVVISO: cleanup non riuscito\n")

    def test_run_command_streams_output_with_verbose_enabled(self) -> None:
        module.VERBOSE = True
        results, output, errors = self.run_python_child(
            "import sys; print('stdout live'); print('stderr live', file=sys.stderr)"
        )
        self.assertEqual(results[0]["status"], "PASS")
        self.assertIn("stdout live", output)
        self.assertIn("stderr live", errors)

    def test_run_command_timeout_keeps_partial_output_in_log_without_console_noise(self) -> None:
        results, output, _ = self.run_python_child(
            "import time; print('partial output', flush=True); time.sleep(2)", timeout=0.15
        )
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertIn("TIMEOUT step dopo 0.15s", results[0]["reason"])
        self.assertEqual(output, "")
        self.assertIn("partial output", module.LOG_CHUNKS[0])

    def test_run_command_classifies_nonzero_exit(self) -> None:
        results, output, errors = self.run_python_child(
            "import sys; print('assertion failed', file=sys.stderr); sys.exit(7)"
        )
        self.assertEqual(results[0]["status"], "FAIL")
        self.assertEqual(results[0]["reason"], "assertion failed")
        self.assertEqual(output, "")
        self.assertEqual(errors, "")
        self.assertIn("assertion failed", module.LOG_CHUNKS[0])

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

        module.VERBOSE = True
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

    def test_macos_python_unit_test_suites_exclude_other_platform_adapters(self) -> None:
        suites = module.python_unit_test_suites("macos")
        selected = [
            (path.relative_to(module.ROOT).as_posix(), pattern)
            for path, pattern in suites
        ]
        self.assertEqual(selected, [
            ("scripts/configure/google-drive/tests", "test_configure_google_drive_macos.py"),
            ("scripts/lib/tests", "test_*.py"),
            ("scripts/run/tests", "test_run_macos.py"),
            ("scripts/run/tests", "test_run_web_os.py"),
            ("scripts/run/tests", "test_vscode_build_layout.py"),
            ("scripts/setup/tests", "test_*.py"),
            ("scripts/test/tests", "test_chk_pull.py"),
            ("scripts/test/tests", "test_native_logging.py"),
            ("scripts/test/tests", "test_test_suite_output.py"),
            ("scripts/test/tests", "test_native_ui_e2e.py"),
            ("scripts/test/tests", "test_web_e2e.py"),
            ("scripts/test/tests", "test_validate_vscode_tasks.py"),
            ("tools/common", "test_*.py"),
        ])
        self.assertTrue(all(path.is_dir() for path, _ in suites))



class ProjectBuildLayoutTests(unittest.TestCase):
    def test_linux_playwright_interpreter_uses_configured_virtualenv(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "linux": {
                            "targets": {
                                "web": {
                                    "modules": {
                                        "python": {
                                            "playwright": {
                                                "enabled_on": ["linux"],
                                                "virtualenv": "build/linux/custom-web-venv",
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        root = Path("/tmp/ciao").resolve()
        self.assertEqual(
            module.web_e2e_python_executable(project, root, "linux"),
            root / "build/linux/custom-web-venv/bin/python",
        )


    def test_linux_playwright_virtualenv_cannot_escape_repository(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "linux": {
                            "targets": {
                                "web": {
                                    "modules": {
                                        "python": {
                                            "playwright": {
                                                "enabled_on": ["linux"],
                                                "virtualenv": "../outside-venv",
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(module.ProjectConfigError, "rimanere nella repository"):
            module.web_e2e_python_executable(project, Path("/tmp/ciao"), "linux")

    def test_macos_playwright_uses_configured_virtualenv(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "macos": {
                            "targets": {
                                "web": {
                                    "modules": {
                                        "playwright": {
                                            "enabled": True,
                                            "python_minimum": "3.14.0",
                                            "python_formula": "python@3.14",
                                            "python_executable": "python3.14",
                                            "virtualenv": "build/macos/custom-web-venv",
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        root = Path("/tmp/ciao").resolve()
        self.assertEqual(
            module.web_e2e_python_executable(project, root, "macos"),
            root / "build/macos/custom-web-venv/bin/python",
        )

    def test_macos_playwright_virtualenv_cannot_escape_repository(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "macos": {
                            "targets": {
                                "web": {
                                    "modules": {
                                        "playwright": {
                                            "enabled": True,
                                            "virtualenv": "../outside-venv",
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(module.ProjectConfigError, "rimanere nella repository"):
            module.web_e2e_python_executable(project, Path("/tmp/ciao"), "macos")

    def test_macos_playwright_disabled_is_rejected(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "macos": {
                            "targets": {
                                "web": {
                                    "modules": {"playwright": {"enabled": False}}
                                }
                            }
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(module.ProjectConfigError, "non è abilitato"):
            module.web_e2e_python_executable(project, Path("/tmp/ciao"), "macos")

    def test_windows_playwright_uses_configured_global_python(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "windows": {
                            "targets": {
                                "web": {
                                    "modules": {"playwright": {"enabled": True}}
                                }
                            }
                        }
                    }
                }
            }
        }
        self.assertEqual(
            module.web_e2e_python_executable(project, Path("/tmp/ciao"), "windows"),
            Path(sys.executable),
        )

    def test_linux_playwright_missing_virtualenv_is_rejected(self) -> None:
        project = {
            "execution": {
                "environment": {
                    "platform": {
                        "linux": {
                            "targets": {
                                "web": {
                                    "modules": {"python": {"playwright": {"enabled_on": ["linux"]}}}
                                }
                            }
                        }
                    }
                }
            }
        }
        with self.assertRaisesRegex(module.ProjectConfigError, "virtualenv"):
            module.web_e2e_python_executable(project, Path("/tmp/ciao"), "linux")

    def test_report_directory_comes_from_native_build_layout(self) -> None:
        project = {
            "execution": {
                "build_layout": [{
                    "host": "host.linux",
                    "target": "target.native-linux-desktop",
                    "directories": ["custom-host/test-reports"],
                }]
            }
        }
        root = Path("/tmp/ciao").resolve()
        self.assertEqual(
            module.resolve_test_report_directory(project, root, "linux"),
            root / "build/custom-host/test-reports",
        )

    def test_web_e2e_command_forwards_selected_config(self) -> None:
        command = module.web_e2e_command("/tmp/web-venv/bin/python", "project-test.json")
        self.assertEqual(command[-2:], ["-c", "project-test.json"])


if __name__ == "__main__":
    unittest.main()
