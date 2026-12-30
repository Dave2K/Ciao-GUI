#!/usr/bin/env python3
"""Test di configurazione e primitive isolate dell'orchestratore Android."""

from __future__ import annotations

import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("app-test-runner.py")
SPEC = importlib.util.spec_from_file_location("android_app_test_runner", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Impossibile caricare lo script sotto test: {SCRIPT}")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)

DEFAULT_PARAMS = {
    "mode": "installed_app",
    "app_name": "Impostazioni Android",
    "app_package": "com.android.settings",
    "profile": "Debug",
    "apk_path": None,
    "test_script": "tools/android/app-test-runner/test_android_settings.py",
    "test_args": [],
    "keep_app_open": False,
    "emulator_policy": "close_after",
    "dry_run": False,
    "verbose": False,
}


class RunnerConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        RUNNER.load_configuration(["--scenario", "default"])
        RUNNER.CAPTURED_WARNINGS.clear()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project_path = Path(self.temp.name) / "project-test.json"

    def write_params(self, updates: dict | None = None, raw: str | None = None) -> Path:
        params = dict(DEFAULT_PARAMS)
        if updates:
            params.update(updates)
        project = json.loads((RUNNER.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["default"] = "__RUNNER_CONFIG__"
        serialized = json.dumps(project)
        serialized = serialized.replace(
            '"__RUNNER_CONFIG__"',
            raw if raw is not None else json.dumps(params),
        )
        self.project_path.write_text(serialized, encoding="utf-8")
        return self.project_path

    def load(self, path: Path | None = None, extra_args: list[str] | None = None):
        selected = path or self.write_params()
        argv = [str(SCRIPT), "-c", str(selected), "--scenario", "default", *(extra_args or [])]
        with mock.patch.object(sys, "argv", argv):
            return RUNNER.load_configuration()

    def test_cli_avd_name_overrides_profile_without_persisting_it(self):
        path = self.write_params()
        config = self.load(path, ["--avd-name", "Tablet_API"])
        self.assertEqual(config["avd_name"], "Tablet_API")
        saved = json.loads(path.read_text(encoding="utf-8"))
        profile = saved["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["default"]
        self.assertNotIn("avd_name", profile)
        self.assertNotIn("serial", profile)

    def test_scenario_selects_the_centralized_profile(self):
        with mock.patch.object(sys, "argv", [str(SCRIPT), "--scenario", "pipeline"]):
            config = RUNNER.load_configuration()
        self.assertEqual(config["mode"], "pipeline")
        self.assertEqual(config["profile"], "Release")

    def test_run_debug_scenario_builds_and_launches_ciao_gui_without_functional_test(self):
        config = RUNNER.load_configuration(["--scenario", "run_debug"])
        self.assertEqual(config["mode"], "run")
        self.assertEqual(config["app_name"], "Ciao-GUI")
        self.assertEqual(config["app_package"], "com.dave2k.ciaogui")
        self.assertEqual(config["profile"], "Debug")
        self.assertIsNone(config["test_script"])
        self.assertTrue(config["keep_app_open"])
        self.assertEqual(config["emulator_policy"], "keep_open")

    def test_run_release_scenario_builds_and_launches_ciao_gui_without_functional_test(self):
        config = RUNNER.load_configuration(["--scenario", "run_release"])
        self.assertEqual(config["mode"], "run")
        self.assertEqual(config["app_name"], "Ciao-GUI")
        self.assertEqual(config["app_package"], "com.dave2k.ciaogui")
        self.assertEqual(config["profile"], "Release")
        self.assertIsNone(config["test_script"])
        self.assertTrue(config["keep_app_open"])
        self.assertEqual(config["emulator_policy"], "keep_open")

    def test_run_mode_builder_and_cleanup_preserve_interactive_app(self):
        config = RUNNER.load_configuration(["--scenario", "run_debug"])
        self.assertFalse(RUNNER.builder_params(config)["ui_testing"])
        self.assertEqual(
            RUNNER.cleanup_emulator_policy(config, avd_started_by_runner=True),
            "keep_open",
        )

    def test_run_cleanup_keeps_app_only_after_successful_launch(self):
        config = RUNNER.load_configuration(["--scenario", "run_debug"])
        self.assertEqual(RUNNER.cleanup_app_mode(config, primary_error=None), "keep")
        self.assertEqual(
            RUNNER.cleanup_app_mode(config, primary_error="build failed"),
            "none",
        )

    def test_other_cleanup_modes_keep_existing_contract(self):
        lifecycle = RUNNER.load_configuration(["--scenario", "lifecycle_only"])
        ui_e2e = RUNNER.load_configuration(["--scenario", "ui_e2e"])
        installed = RUNNER.load_configuration(["--scenario", "default"])
        self.assertEqual(RUNNER.cleanup_app_mode(lifecycle, primary_error=None), "none")
        self.assertEqual(RUNNER.cleanup_app_mode(ui_e2e, primary_error=None), "stop")
        self.assertEqual(RUNNER.cleanup_app_mode(installed, primary_error=None), "keep")

    def test_run_mode_rejects_functional_test_script(self):
        self.write_params({
            "mode": "run",
            "app_name": "Ciao-GUI",
            "app_package": "com.dave2k.ciaogui",
            "test_script": "tools/android/app-test-runner/test_android_settings.py",
            "keep_app_open": True,
            "emulator_policy": "keep_open",
        })
        with self.assertRaisesRegex(RUNNER.ConfigError, "mode=run"):
            self.load(self.project_path)

    def test_run_mode_rejects_functional_test_args(self):
        self.write_params({
            "mode": "run",
            "app_name": "Ciao-GUI",
            "app_package": "com.dave2k.ciaogui",
            "test_script": None,
            "test_args": ["--smoke"],
            "keep_app_open": True,
            "emulator_policy": "keep_open",
        })
        with self.assertRaisesRegex(RUNNER.ConfigError, "test_args"):
            self.load(self.project_path)

    def test_run_mode_requires_app_to_remain_open(self):
        self.write_params({
            "mode": "run",
            "app_name": "Ciao-GUI",
            "app_package": "com.dave2k.ciaogui",
            "test_script": None,
            "test_args": [],
            "keep_app_open": False,
            "emulator_policy": "keep_open",
        })
        with self.assertRaisesRegex(RUNNER.ConfigError, "keep_app_open"):
            self.load(self.project_path)

    def test_run_mode_requires_avd_to_remain_open(self):
        self.write_params({
            "mode": "run",
            "app_name": "Ciao-GUI",
            "app_package": "com.dave2k.ciaogui",
            "test_script": None,
            "test_args": [],
            "keep_app_open": True,
            "emulator_policy": "close_after",
        })
        with self.assertRaisesRegex(RUNNER.ConfigError, "emulator_policy"):
            self.load(self.project_path)

    def test_standalone_android_smoke_and_probe_profiles_restore_initial_avd(self):
        for scenario, script in (
            ("android_smoke", "scripts/test/test-android-smoke.py"),
            ("android_ui_probe", "scripts/test/test-android-ui-probe.py"),
        ):
            with self.subTest(scenario=scenario):
                config = RUNNER.load_configuration(["--scenario", scenario])
                self.assertEqual(config["mode"], "installed_app")
                self.assertEqual(config["test_script"], script)
                self.assertFalse(config["keep_app_open"])
                self.assertEqual(config["emulator_policy"], "restore_initial")

    def test_android_tools_suite_profiles_preserve_avd_for_coordinator(self):
        default_settings = RUNNER.load_configuration(["--scenario", "default"])
        prepare = RUNNER.load_configuration(["--scenario", "android_suite_prepare"])
        settings = RUNNER.load_configuration(["--scenario", "android_suite_settings"])
        self.assertTrue(default_settings["keep_app_open"])
        self.assertEqual(prepare["mode"], "lifecycle_only")
        self.assertEqual(prepare["emulator_policy"], "keep_open")
        self.assertEqual(settings["mode"], "installed_app")
        self.assertEqual(settings["app_package"], "com.android.settings")
        self.assertTrue(settings["keep_app_open"])
        self.assertEqual(settings["emulator_policy"], "keep_open")

    def test_selected_project_document_controls_mcp_port(self):
        project = json.loads((RUNNER.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["tools"]["native_ui_e2e"]["port"] = 8123
        path = self.write_params()
        path.write_text(json.dumps(project), encoding="utf-8")
        self.load(path)
        self.assertEqual(RUNNER.UI_E2E_PORT, 8123)

    def test_ui_e2e_child_suite_receives_selected_project_config(self):
        path = self.write_params()
        self.load(path)
        command = RUNNER.ui_e2e_test_command()
        self.assertEqual(command[-2:], ["-c", str(path)])

    def test_ui_e2e_child_suite_uses_canonical_project_without_override(self):
        RUNNER.load_configuration(["--scenario", "default"])
        command = RUNNER.ui_e2e_test_command()
        self.assertNotIn("-c", command)

    def test_ui_e2e_child_suite_receives_verbose_flag(self):
        RUNNER.load_configuration(["--scenario", "default"])
        command = RUNNER.ui_e2e_test_command(verbose=True)
        self.assertEqual(command[-1], "--verbose")

    def test_temporary_tool_config_preserves_selected_project_document(self):
        project = json.loads((RUNNER.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["environment"]["shared"]["android_min_sdk"] = "27"
        path = self.write_params()
        path.write_text(json.dumps(project), encoding="utf-8")
        self.load(path)
        generated = RUNNER.write_tool_config(
            Path(self.temp.name), "builder.json", "builder", {"profile": "Debug"}
        )
        saved = json.loads(generated.read_text(encoding="utf-8"))
        self.assertEqual(saved["execution"]["environment"]["shared"]["android_min_sdk"], "27")


    def test_android_report_directory_uses_selected_project_build_layout(self):
        project = json.loads((RUNNER.ROOT / "project.json").read_text(encoding="utf-8"))
        entry = next(
            item for item in project["execution"]["build_layout"]
            if item["host"] == "host.linux" and item["target"] == "target.native-android"
        )
        entry["directories"] = [
            "custom-host/" + value
            for value in entry["directories"]
        ]
        self.project_path.write_text(json.dumps(project), encoding="utf-8")
        root = Path(self.temp.name).resolve()
        with mock.patch.object(RUNNER, "ROOT", root):
            self.load(self.project_path)
            self.assertEqual(
                RUNNER.android_report_directory(),
                root / "build/custom-host/android/test-reports",
            )


    def test_android_log_directory_uses_selected_project_build_layout(self):
        project = json.loads((RUNNER.ROOT / "project.json").read_text(encoding="utf-8"))
        entry = next(
            item for item in project["execution"]["build_layout"]
            if item["host"] == "host.linux" and item["target"] == "target.native-android"
        )
        entry["directories"] = [
            "custom-host/" + value
            for value in entry["directories"]
        ]
        self.project_path.write_text(json.dumps(project), encoding="utf-8")
        root = Path(self.temp.name).resolve()
        with mock.patch.object(RUNNER, "ROOT", root):
            self.load(self.project_path)
            self.assertEqual(
                RUNNER.android_log_directory("Debug"),
                root / "build/custom-host/android/logs/debug",
            )

    def test_run_process_default_suppresses_child_command_and_output(self):
        process = mock.Mock()
        process.communicate.return_value = ("child output", None)
        process.returncode = 0
        captured = io.StringIO()
        with (
            mock.patch.object(RUNNER.subprocess, "Popen", return_value=process),
            redirect_stdout(captured),
        ):
            result = RUNNER.run_process(["python", "child.py"], label="child")
        self.assertEqual(result.stdout, "child output")
        self.assertEqual(captured.getvalue(), "")

    def test_run_process_default_captures_child_warning_for_summary(self):
        process = mock.Mock()
        process.communicate.return_value = ("WARNING [Android/ADB]: evento non ricevuto\n", None)
        process.returncode = 0
        with mock.patch.object(RUNNER.subprocess, "Popen", return_value=process):
            RUNNER.run_process(["python", "child.py"], label="child")
        self.assertEqual(
            RUNNER.CAPTURED_WARNINGS,
            ["WARNING [Android/ADB]: evento non ricevuto"],
        )

    def test_run_process_verbose_shows_child_command_output_and_exit(self):
        process = mock.Mock()
        process.communicate.return_value = ("child output", None)
        process.returncode = 0
        captured = io.StringIO()
        with (
            mock.patch.object(RUNNER.subprocess, "Popen", return_value=process),
            redirect_stdout(captured),
        ):
            result = RUNNER.run_process(
                ["python", "child.py"], label="child", verbose=True,
            )
        self.assertEqual(result.stdout, "child output")
        self.assertIn("$ python child.py", captured.getvalue())
        self.assertIn("child output", captured.getvalue())
        self.assertIn("[DEBUG] exit=0", captured.getvalue())

    def test_default_result_summary_reports_specific_failures_and_warnings(self):
        report = {
            "result": "FAIL",
            "primary_error": None,
            "cleanup_error": "Listener terminato senza annuncio",
            "phases": {
                "test": {
                    "status": "PASS",
                    "output": "WARNING: avviso specifico del test\\n",
                },
                "cleanup": {
                    "status": "FAIL",
                    "diagnostic": {"error": "Listener terminato senza annuncio"},
                    "output": "ERROR: evento di accessibilità non ricevuto\\n",
                },
            },
        }
        captured = io.StringIO()
        with redirect_stdout(captured):
            RUNNER.print_result_summary(report, Path("report.json"))
        output = captured.getvalue()
        self.assertIn("FAIL cleanup: Listener terminato senza annuncio", output)
        self.assertIn("ERROR: evento di accessibilità non ricevuto", output)
        self.assertIn("WARNING: avviso specifico del test", output)
        self.assertIn("Report completo: report.json", output)
        self.assertNotIn("APP_TEST_RUNNER_RESULT=", output)

    def test_default_result_summary_preserves_blocked_status(self):
        report = {
            "result": "FAIL",
            "phases": {
                "lifecycle": {
                    "status": "BLOCKED",
                    "reason": "AVD non disponibile",
                },
            },
        }
        captured = io.StringIO()
        with redirect_stdout(captured):
            RUNNER.print_result_summary(report, Path("report.json"))
        self.assertIn("BLOCKED lifecycle: AVD non disponibile", captured.getvalue())

    def test_default_result_summary_reports_orchestration_error_without_phase(self):
        report = {
            "result": "FAIL",
            "primary_error": "ADB non trovato",
            "phases": {},
        }
        captured = io.StringIO()
        with redirect_stdout(captured):
            RUNNER.print_result_summary(report, Path("report.json"))
        self.assertIn("FAIL orchestrazione: ADB non trovato", captured.getvalue())

    def test_run_process_ctrl_c_terminates_the_running_child(self):
        process = mock.Mock()
        process.poll.return_value = None
        process.communicate.side_effect = [KeyboardInterrupt(), ("", None)]
        with (
            mock.patch.object(RUNNER.subprocess, "Popen", return_value=process),
            self.assertRaises(KeyboardInterrupt),
        ):
            RUNNER.run_process(
                ["python", "android-build.py"], label="build APK",
            )
        process.terminate.assert_called_once_with()
        process.communicate.assert_called_with()

    def test_unknown_scenario_is_rejected(self):
        with mock.patch.object(sys, "argv", [str(SCRIPT), "--scenario", "missing"]):
            with self.assertRaisesRegex(RUNNER.ConfigError, "Scenario Android sconosciuto"):
                RUNNER.load_configuration()

    def test_complete_json_configuration_is_loaded(self):
        config = self.load()
        self.assertEqual(config["mode"], "installed_app")
        self.assertEqual(config["app_package"], "com.android.settings")

    def test_avd_name_is_optional_and_has_no_profile_default(self):
        config = self.load(self.write_params())
        self.assertIsNone(config["avd_name"])

    def test_empty_avd_name_cli_argument_is_rejected(self):
        with self.assertRaisesRegex(RUNNER.ConfigError, "--avd-name"):
            self.load(self.write_params(), ["--avd-name", ""])

    def test_missing_configuration_is_rejected(self):
        with self.assertRaises(RUNNER.ConfigError):
            self.load(self.project_path)

    def test_unknown_key_is_rejected(self):
        self.write_params({"unexpected": True})
        with self.assertRaisesRegex(RUNNER.ConfigError, "unexpected"):
            self.load(self.project_path)

    def test_runtime_device_identifiers_are_rejected_in_project_profile(self):
        self.write_params({"serial": "emulator-5554"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "serial"):
            self.load(self.project_path)
        self.write_params({"avd_name": "Tablet_API"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "avd_name"):
            self.load(self.project_path)

    def test_only_supported_modes_are_accepted(self):
        self.write_params({"mode": "interactive"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "mode"):
            self.load(self.project_path)

    def test_existing_apk_mode_requires_path(self):
        self.write_params({"mode": "existing_apk"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "apk_path"):
            self.load(self.project_path)

    def test_ui_e2e_mode_uses_the_dedicated_suite_without_test_script(self):
        config = self.load(self.write_params({
            "mode": "ui_e2e",
            "app_name": "Ciao-GUI",
            "app_package": "com.dave2k.ciaogui",
            "app_activity": ".CiaoActivity",
            "test_script": None,
            "emulator_policy": "keep_open",
        }))
        self.assertEqual(config["mode"], "ui_e2e")
        self.assertEqual(config["app_activity"], ".CiaoActivity")
        self.assertIsNone(config["test_script"])

    def test_ui_e2e_mode_rejects_custom_test_script(self):
        self.write_params({"mode": "ui_e2e"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "test_script"):
            self.load(self.project_path)

    def test_ui_e2e_mode_rejects_existing_apk(self):
        self.write_params({
            "mode": "ui_e2e",
            "app_package": "com.dave2k.ciaogui",
            "test_script": None,
            "emulator_policy": "keep_open",
            "apk_path": "build/app.apk",
        })
        with self.assertRaisesRegex(RUNNER.ConfigError, "apk_path"):
            self.load(self.project_path)

    def test_ui_e2e_mode_uses_configured_package_and_activity(self):
        config = self.load(self.write_params({
            "mode": "ui_e2e",
            "app_package": "org.example.ciaogui",
            "app_activity": ".MainActivity",
            "test_script": None,
            "emulator_policy": "keep_open",
        }))
        self.assertEqual(config["app_package"], "org.example.ciaogui")
        self.assertEqual(config["app_activity"], ".MainActivity")

    def test_ui_e2e_mode_requires_activity(self):
        self.write_params({
            "mode": "ui_e2e",
            "test_script": None,
            "emulator_policy": "keep_open",
        })
        with self.assertRaisesRegex(RUNNER.ConfigError, "app_activity"):
            self.load(self.project_path)

    def test_emulator_policy_accepts_all_supported_policies(self):
        for policy in ("keep_open", "close_after", "restore_initial"):
            with self.subTest(policy=policy):
                config = self.load(self.write_params({"emulator_policy": policy}))
                self.assertEqual(config["emulator_policy"], policy)

    def test_restore_initial_closes_only_avd_started_by_runner(self):
        config = {"emulator_policy": "restore_initial"}
        self.assertEqual(RUNNER.cleanup_emulator_policy(config, avd_started_by_runner=True), "close_after")
        self.assertEqual(RUNNER.cleanup_emulator_policy(config, avd_started_by_runner=False), "keep_open")

    def test_explicit_emulator_policies_keep_their_meaning(self):
        for policy in ("keep_open", "close_after"):
            with self.subTest(policy=policy):
                self.assertEqual(
                    RUNNER.cleanup_emulator_policy({"emulator_policy": policy}, avd_started_by_runner=True),
                    policy,
                )

    def test_restore_initial_defers_shutdown_for_aggregate_ui_e2e(self):
        config = {"mode": "ui_e2e", "emulator_policy": "restore_initial"}
        self.assertEqual(
            RUNNER.cleanup_emulator_policy(
                config, avd_started_by_runner=True, aggregate_suite=True,
            ),
            "keep_open",
        )
        self.assertEqual(
            RUNNER.cleanup_emulator_policy(
                config, avd_started_by_runner=True, aggregate_suite=False,
            ),
            "close_after",
        )

    def test_invalid_emulator_policy_is_rejected(self):
        self.write_params({"emulator_policy": "automatic"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "emulator_policy"):
            self.load(self.project_path)


    def test_failure_logcat_saves_only_relevant_lines(self):
        output = (
            "irrelevant background message\n"
            "E AndroidRuntime: FATAL EXCEPTION: main\n"
            "I Ciao-GUI: app diagnostic\n"
        )
        with tempfile.TemporaryDirectory() as folder:
            with (
                mock.patch.object(RUNNER, "ROOT", Path(folder).resolve()),
                mock.patch.object(RUNNER, "find_adb", return_value="adb"),
                mock.patch.object(
                    RUNNER, "run_process",
                    return_value=mock.Mock(returncode=0, stdout=output),
                ) as run,
            ):
                result = RUNNER.collect_failure_logcat(
                    "emulator-5554", profile="Debug",
                    verbose=False, max_lines=120,
                )
            self.assertEqual(result["status"], "SAVED")
            saved = Path(folder) / result["path"]
            content = saved.read_text(encoding="utf-8")
            self.assertIn("FATAL EXCEPTION", content)
            self.assertIn("Ciao-GUI", content)
            self.assertNotIn("irrelevant background", content)
            run.assert_called_once_with(
                ["adb", "-s", "emulator-5554", "logcat", "-d", "-t", "5000"],
                label="raccolta Logcat diagnostico",
                verbose=False,
            )

    def test_failure_logcat_reports_unavailable_without_masking_original_failure(self):
        with (
            mock.patch.object(RUNNER, "find_adb", return_value="adb"),
            mock.patch.object(
                RUNNER, "run_process",
                return_value=mock.Mock(returncode=1, stdout="device offline"),
            ),
        ):
            result = RUNNER.collect_failure_logcat(
                "emulator-5554", profile="Debug",
                verbose=False, max_lines=120,
            )
        self.assertEqual(result["status"], "UNAVAILABLE")
        self.assertIn("device offline", result["error"])

    def test_ui_e2e_force_stop_helper_reports_verified_state(self):
        expected = {
            "status": "PASS", "method": "am force-stop",
            "pid_before": "1234", "pid_after": None, "verified": True,
        }
        with mock.patch.object(RUNNER, "force_stop_and_verify", return_value=expected) as stop:
            result = RUNNER.force_stop_app_process(
                "adb", "emulator-5554", "com.dave2k.ciaogui",
                verbose=False,
            )
        self.assertEqual(result, expected)
        stop.assert_called_once_with(
            "adb", "emulator-5554", "com.dave2k.ciaogui",
        )

    def test_ui_e2e_force_stop_helper_propagates_unverified_process(self):
        with (
            mock.patch.object(
                RUNNER, "force_stop_and_verify",
                side_effect=RUNNER.AndroidAppProcessError("process still running"),
            ),
            self.assertRaisesRegex(RUNNER.RunnerError, "process still running"),
        ):
            RUNNER.force_stop_app_process(
                "adb", "emulator-5554", "com.dave2k.ciaogui",
                verbose=False,
            )

    def test_ui_e2e_start_launches_activity_and_forwards_mcp_port(self):
        with mock.patch.object(
            RUNNER, "run_process",
            side_effect=[
                mock.Mock(returncode=0, stdout=""),  # avvio Activity
                mock.Mock(returncode=0, stdout="mResumedActivity: com.dave2k.ciaogui/.CiaoActivity"),  # Activity foreground
                mock.Mock(returncode=0, stdout=""),  # port forwarding
                mock.Mock(returncode=0, stdout=f"emulator-5554 tcp:{RUNNER.UI_E2E_PORT} tcp:{RUNNER.UI_E2E_PORT}\n"),  # mapping verificato
            ],
        ) as run:
            RUNNER.start_ui_e2e(
                "adb", "emulator-5554", "com.dave2k.ciaogui", ".CiaoActivity",
                verbose=False,
            )
        self.assertEqual(run.call_count, 4)
        self.assertEqual(run.call_args_list[0].args[0], [
            "adb", "-s", "emulator-5554", "shell", "am", "start", "-n",
            "com.dave2k.ciaogui/.CiaoActivity", "--ez", "ciao_gui_ui_testing", "true",
            "--ei", "ciao_gui_ui_testing_port", str(RUNNER.UI_E2E_PORT),
        ])
        self.assertEqual(run.call_args_list[2].args[0], [
            "adb", "-s", "emulator-5554", "forward", f"tcp:{RUNNER.UI_E2E_PORT}", f"tcp:{RUNNER.UI_E2E_PORT}",
        ])
        self.assertEqual(run.call_args_list[3].args[0], ["adb", "forward", "--list"])

    def test_ui_e2e_forward_cleanup_is_idempotent(self):
        listed = mock.Mock(returncode=0, stdout=f"emulator-5554\ttcp:{RUNNER.UI_E2E_PORT}\ttcp:{RUNNER.UI_E2E_PORT}\n")
        with mock.patch.object(
            RUNNER, "run_process",
            side_effect=[listed, mock.Mock(returncode=0, stdout=""), mock.Mock(returncode=0, stdout="")],
        ) as run:
            RUNNER.remove_ui_e2e_forward("adb", "emulator-5554", verbose=False)
        self.assertEqual(run.call_count, 3)
        absent = mock.Mock(returncode=0, stdout="")
        with mock.patch.object(RUNNER, "run_process", side_effect=[absent, absent]) as run:
            RUNNER.remove_ui_e2e_forward("adb", "emulator-5554", verbose=False)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(run.call_args_list[0].args[0], ["adb", "forward", "--list"])
        self.assertEqual(run.call_args_list[1].args[0], ["adb", "forward", "--list"])


    def test_pipeline_mode_rejects_external_apk_override(self):
        self.write_params({"mode": "pipeline", "apk_path": "old.apk"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "mode=pipeline"):
            self.load(self.project_path)

    def test_test_script_is_required_when_functional_test_runs(self):
        self.write_params({"test_script": None})
        with self.assertRaisesRegex(RUNNER.ConfigError, "test_script"):
            self.load(self.project_path)

    def test_lifecycle_only_does_not_require_test_script(self):
        config = self.load(self.write_params({"mode": "lifecycle_only", "test_script": None}))
        self.assertIsNone(config["test_script"])

    def test_app_keep_policy_is_independent_from_emulator_policy(self):
        config = self.load(self.write_params({
            "keep_app_open": True,
            "emulator_policy": "close_after",
        }))
        self.assertTrue(config["keep_app_open"])
        self.assertEqual(config["emulator_policy"], "close_after")

    def test_boolean_parameters_are_strict(self):
        self.write_params({"verbose": "false"})
        with self.assertRaisesRegex(RUNNER.ConfigError, "verbose"):
            self.load(self.project_path)

    def test_test_args_must_be_strings(self):
        self.write_params({"test_args": ["--flag", 2]})
        with self.assertRaisesRegex(RUNNER.ConfigError, "test_args"):
            self.load(self.project_path)

    def test_ui_e2e_enables_builder_ui_testing_feature(self):
        config = dict(DEFAULT_PARAMS)
        config.update({"mode": "ui_e2e", "emulator_policy": "keep_open"})
        params = RUNNER.builder_params(config)
        self.assertTrue(params["ui_testing"])
        self.assertNotIn("serial", params)
        self.assertEqual(params["profile"], "Debug")

    def test_builder_command_forwards_runtime_serial(self):
        command = RUNNER.builder_command(
            Path("/tmp/build-params.json"), "emulator-5554"
        )
        self.assertEqual(
            command,
            [
                sys.executable, str(RUNNER.BUILDER), "-c",
                "/tmp/build-params.json", "--serial", "emulator-5554",
            ],
        )
        verbose_command = RUNNER.builder_command(
            Path("/tmp/build-params.json"), "emulator-5554", verbose=True,
        )
        self.assertEqual(verbose_command[-1], "--verbose")
        with self.assertRaisesRegex(ValueError, "seriale ADB"):
            RUNNER.builder_command(Path("/tmp/build-params.json"), "  ")

    def test_functional_test_command_forwards_verbose_once(self):
        script = Path("/repo/scripts/test/example.py")
        command = RUNNER.functional_test_command(
            script, "emulator-5554", ["--case", "smoke"], verbose=True,
        )
        self.assertEqual(command[-1], "--verbose")
        already_enabled = RUNNER.functional_test_command(
            script, "emulator-5554", ["--verbose"], verbose=True,
        )
        self.assertEqual(already_enabled.count("--verbose"), 1)

    def test_lifecycle_parameters_contain_only_project_configuration(self):
        config = dict(DEFAULT_PARAMS)
        config["emulator_policy"] = "close_after"
        result = RUNNER.lifecycle_params(config, app_mode="stop")
        self.assertEqual(result["app_mode"], "stop")
        self.assertEqual(result["emulator_policy"], "close_after")
        self.assertNotIn("serial", result)
        self.assertNotIn("avd_name", result)
        self.assertNotIn("avd_selection_confirmed", result)

    def test_lifecycle_command_forwards_runtime_device_identifiers(self):
        path = Path("/tmp/lifecycle-project.json")
        self.assertEqual(
            RUNNER.lifecycle_command(path, avd_name="Tablet_API")[-2:],
            ["--avd-name", "Tablet_API"],
        )
        serial_command = RUNNER.lifecycle_command(path, serial="emulator-5554")
        self.assertEqual(serial_command[-2:], ["--serial", "emulator-5554"])
        verbose_command = RUNNER.lifecycle_command(
            path, serial="emulator-5554", verbose=True,
        )
        self.assertEqual(verbose_command[-1], "--verbose")
        with self.assertRaisesRegex(ValueError, "serial oppure avd_name"):
            RUNNER.lifecycle_command(
                path, serial="emulator-5554", avd_name="Tablet_API",
            )
        with self.assertRaisesRegex(ValueError, "serial oppure avd_name per il lifecycle"):
            RUNNER.lifecycle_command(path)
        with self.assertRaisesRegex(ValueError, "seriale ADB non può essere vuoto"):
            RUNNER.lifecycle_command(path, serial="")
        with self.assertRaisesRegex(ValueError, "nome AVD non può essere vuoto"):
            RUNNER.lifecycle_command(path, avd_name="")

    def test_diagnostic_line_is_parsed(self):
        result = RUNNER.extract_diagnostic(
            'DIAGNOSTICA_FINALE={"result":"SUCCESS","serial":"emulator-5554"}',
            "DIAGNOSTICA_FINALE=",
        )
        self.assertEqual(result["serial"], "emulator-5554")


if __name__ == "__main__":
    unittest.main(verbosity=2)
