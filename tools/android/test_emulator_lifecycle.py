#!/usr/bin/env python3
"""Test di configurazione e primitive isolate per emulator-lifecycle.py.

I test non avviano ADB o emulatori e non modificano dispositivi Android.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("emulator-lifecycle.py")
SPEC = importlib.util.spec_from_file_location("emulator_lifecycle", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Impossibile caricare lo script sotto test: {SCRIPT}")
LIFECYCLE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LIFECYCLE)

DEFAULT_PARAMS = {
    "app_name": "Ciao-GUI",
    "app_package": "com.dave2k.ciaogui",
    "timeout": 10,
    "adb_timeout": 10,
    "boot_timeout": 60,
    "app_timeout": 20,
    "wait_time": 5,
    "app_mode": "restart",
    "emulator_policy": "keep_open",
    "dry_run": False,
    "verbose": False,
}


def completed(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout)


class EmulatorLifecycleConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project_path = self.root / "project-test.json"
        self.environment_patch = mock.patch.dict(os.environ, {
            key: "" for key in (
                "ANDROID_HOME", "ANDROID_SDK_ROOT", "ADB", "EMULATOR",
            )
        })
        self.environment_patch.start()
        self.addCleanup(self.environment_patch.stop)
        LIFECYCLE.FINAL_DIAGNOSTICS.clear()
        LIFECYCLE.CURRENT_STAGE = "test"

    def write_params(self, updates: dict[str, object] | None = None, raw: str | None = None) -> Path:
        if raw is None:
            params = dict(DEFAULT_PARAMS)
            if updates:
                params.update(updates)
            raw = json.dumps(params)
        project = json.loads((LIFECYCLE.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["tools"]["android"]["lifecycle"] = "__LIFECYCLE_CONFIG__"
        serialized = json.dumps(project)
        serialized = serialized.replace('"__LIFECYCLE_CONFIG__"', raw)
        self.project_path.write_text(serialized, encoding="utf-8")
        return self.project_path

    def load(self, path: Path | None = None, extra_args: list[str] | None = None):
        selected = path or self.write_params()
        argv = [str(SCRIPT), "-c", str(selected), *(extra_args or [])]
        with mock.patch.object(sys, "argv", argv):
            return LIFECYCLE.load_configuration()

    def test_complete_configuration_is_loaded_from_path(self):
        params = self.load()
        self.assertEqual(params.app_name, "Ciao-GUI")
        self.assertEqual(params.app_mode, "restart")
        self.assertEqual(params.emulator_policy, "keep_open")
        self.assertIsNone(params.serial)
        self.assertEqual(params.wait_time, 5)

    def test_invalid_emulator_policy_is_rejected(self):
        self.write_params({"emulator_policy": "automatic"})
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "emulator_policy"):
            self.load(self.project_path)

    def test_emulator_policy_is_required(self):
        params = dict(DEFAULT_PARAMS)
        del params["emulator_policy"]
        self.write_params(raw=json.dumps(params))
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "emulator_policy"):
            self.load(self.project_path)

    def test_device_selection_is_per_run_cli_not_project_configuration(self):
        loaded = self.load()
        self.assertIsNone(loaded.avd_name)
        self.assertIsNone(loaded.serial)
        selected_avd = self.load(extra_args=["--avd-name", "Tablet_API"])
        self.assertEqual(selected_avd.avd_name, "Tablet_API")
        self.assertIsNone(selected_avd.serial)
        selected_serial = self.load(extra_args=["--serial", "emulator-5554"])
        self.assertEqual(selected_serial.serial, "emulator-5554")
        self.assertIsNone(selected_serial.avd_name)

    def test_malformed_json_is_rejected(self):
        self.write_params(raw='{"app_mode": }')
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "JSON non valido"):
            self.load(self.project_path)

    def test_duplicate_json_keys_are_rejected(self):
        raw = json.dumps(DEFAULT_PARAMS)[:-1] + ',"app_mode":"stop"}'
        self.write_params(raw=raw)
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "duplicata"):
            self.load(self.project_path)

    def test_unknown_key_is_rejected(self):
        self.write_params({"unexpected": True})
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "unexpected"):
            self.load(self.project_path)

    def test_every_persistent_parameter_is_required(self):
        params = dict(DEFAULT_PARAMS)
        del params["app_name"]
        self.write_params(raw=json.dumps(params))
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "app_name"):
            self.load(self.project_path)

    def test_required_text_values_must_be_non_empty_strings(self):
        for key, value in (("app_name", ""), ("app_package", None)):
            with self.subTest(key=key):
                self.write_params({key: value})
                with self.assertRaisesRegex(LIFECYCLE.ConfigError, key):
                    self.load(self.project_path)

    def test_device_cli_arguments_must_be_non_empty_and_mutually_exclusive(self):
        for argument in ("--serial", "--avd-name"):
            with self.subTest(argument=argument):
                with self.assertRaisesRegex(LIFECYCLE.ConfigError, "non può essere vuoto"):
                    self.load(extra_args=[argument, ""])
        with self.assertRaises(SystemExit) as caught:
            LIFECYCLE.parse_arguments([
                "--serial", "emulator-5554", "--avd-name", "Tablet_API",
            ])
        self.assertEqual(caught.exception.code, 2)

    def test_app_mode_must_be_supported(self):
        self.write_params({"app_mode": "launch"})
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "app_mode"):
            self.load(self.project_path)

    def test_boolean_parameters_are_strict(self):
        self.write_params({"dry_run": "true"})
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "dry_run"):
            self.load(self.project_path)

    def test_timeouts_must_be_positive_numbers(self):
        for key, value in (("timeout", 0), ("adb_timeout", -1), ("boot_timeout", True)):
            with self.subTest(key=key):
                self.write_params({key: value})
                with self.assertRaisesRegex(LIFECYCLE.ConfigError, key):
                    self.load(self.project_path)

    def test_wait_time_can_be_zero(self):
        params = self.load(self.write_params({"wait_time": 0}))
        self.assertEqual(params.wait_time, 0)

    def test_wait_time_cannot_be_negative(self):
        self.write_params({"wait_time": -0.1})
        with self.assertRaisesRegex(LIFECYCLE.ConfigError, "wait_time"):
            self.load(self.project_path)

    def test_project_config_and_runtime_device_cli_arguments_are_accepted(self):
        args = LIFECYCLE.parse_arguments([
            "-c", "project-test.json", "--avd-name", "Tablet_API",
        ])
        self.assertEqual(args.config_path, "project-test.json")
        self.assertEqual(args.avd_name, "Tablet_API")
        args = LIFECYCLE.parse_arguments(["--serial", "emulator-5554"])
        self.assertEqual(args.serial, "emulator-5554")

    def test_android_home_is_used_when_sdk_directory_exists(self):
        sdk = self.root / "Android" / "Sdk"
        sdk.mkdir(parents=True)
        with mock.patch.dict(os.environ, {"ANDROID_HOME": str(sdk)}):
            self.assertEqual(LIFECYCLE.find_sdk(), sdk)

    def test_adb_command_includes_selected_serial(self):
        with mock.patch.object(LIFECYCLE, "command", return_value=completed()) as run:
            LIFECYCLE.adb_command("adb", "shell", "get-state", serial="emulator-5554")
        self.assertEqual(
            run.call_args.args[0],
            ["adb", "-s", "emulator-5554", "shell", "get-state"],
        )

    def test_command_timeout_becomes_lifecycle_error(self):
        process = mock.Mock()
        process.communicate.side_effect = [
            subprocess.TimeoutExpired("adb devices", 1, output="ADB bloccato"),
            ("ADB bloccato", None),
        ]
        process.poll.return_value = None
        with (
            mock.patch.object(LIFECYCLE, "WAIT_TIME", 0),
            mock.patch.object(LIFECYCLE.subprocess, "Popen", return_value=process),
            self.assertRaises(LIFECYCLE.LifecycleError) as caught,
        ):
            LIFECYCLE.command(["adb", "devices"], timeout=1)
        self.assertIn("TIMEOUT", str(caught.exception))
        self.assertIn("ADB bloccato", str(caught.exception))

    def test_wait_for_immediate_success_does_not_print_a_warning(self):
        output = io.StringIO()
        with (
            mock.patch.object(LIFECYCLE, "WAIT_TIME", 0.01),
            contextlib.redirect_stdout(output),
        ):
            LIFECYCLE.wait_for("ADB già pronto", lambda: (True, "state=device"), timeout=2)
        self.assertNotIn("WARNING", output.getvalue())

    def test_wait_time_longer_than_timeout_does_not_emit_a_warning(self):
        clock = [0.0]

        def sleep(seconds):
            clock[0] += seconds

        output = io.StringIO()
        with (
            mock.patch.object(LIFECYCLE, "WAIT_TIME", 5),
            mock.patch.object(LIFECYCLE.time, "monotonic", side_effect=lambda: clock[0]),
            mock.patch.object(LIFECYCLE.time, "sleep", side_effect=sleep),
            contextlib.redirect_stdout(output),
            self.assertRaisesRegex(LIFECYCLE.LifecycleError, "TIMEOUT"),
        ):
            LIFECYCLE.wait_for(
                "boot Android", lambda: (False, "ADB state=offline"), timeout=1,
            )
        self.assertNotIn("WARNING", output.getvalue())

    def test_wait_for_propagates_a_hard_command_timeout(self):
        def command_timed_out():
            raise LIFECYCLE.CommandTimeoutError("TIMEOUT adb shell getprop")

        with (
            mock.patch.object(LIFECYCLE.time, "sleep") as sleep,
            self.assertRaisesRegex(LIFECYCLE.CommandTimeoutError, "TIMEOUT adb shell getprop"),
        ):
            LIFECYCLE.wait_for("boot Android", command_timed_out, timeout=30)
        sleep.assert_not_called()

    def test_lifecycle_command_ctrl_c_terminates_adb_process(self):
        process = mock.Mock()
        process.poll.return_value = None
        process.communicate.side_effect = [KeyboardInterrupt(), ("", None)]
        with (
            mock.patch.object(LIFECYCLE, "WAIT_TIME", 0),
            mock.patch.object(LIFECYCLE.subprocess, "Popen", return_value=process),
            self.assertRaises(KeyboardInterrupt),
        ):
            LIFECYCLE.command(["adb", "devices"], timeout=10)
        process.terminate.assert_called_once_with()
        process.communicate.assert_called_with(timeout=2)

    def test_wait_for_warns_after_wait_time_and_continues_until_success(self):
        clock = [0.0]
        attempts = [0]

        def sleep(seconds):
            clock[0] += seconds

        def predicate():
            attempts[0] += 1
            if clock[0] >= 6:
                return True, "ADB state=device; sys.boot_completed=1"
            return False, "ADB state=offline"

        output = io.StringIO()
        with (
            mock.patch.object(LIFECYCLE, "WAIT_TIME", 5),
            mock.patch.object(LIFECYCLE.time, "monotonic", side_effect=lambda: clock[0]),
            mock.patch.object(LIFECYCLE.time, "sleep", side_effect=sleep),
            contextlib.redirect_stdout(output),
        ):
            LIFECYCLE.wait_for("boot Android", predicate, timeout=10)
        self.assertGreaterEqual(attempts[0], 2)
        self.assertIn("WARNING [Android/lifecycle]", output.getvalue())
        self.assertIn("ADB state=offline", output.getvalue())
        self.assertIn("Ctrl+C", output.getvalue())

    def test_dry_run_does_not_execute_adb_or_start_emulator(self):
        params_path = self.write_params({"dry_run": True})
        output = io.StringIO()
        with (
            mock.patch.object(sys, "argv", [str(SCRIPT), "-c", str(params_path)]),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=self.root),
            mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
            mock.patch.object(LIFECYCLE, "command") as command,
            mock.patch.object(LIFECYCLE, "list_available_avds", return_value=["Test_AVD"]) as list_avds,
            mock.patch.object(LIFECYCLE.subprocess, "Popen") as popen,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        command.assert_not_called()
        list_avds.assert_called_once_with("/fake/emulator")
        popen.assert_not_called()
        self.assertIn('"result": "DRY_RUN"', output.getvalue())
        self.assertIn("[DRY-RUN] AVD installati: Test_AVD", output.getvalue())

    def test_invalid_configuration_stops_before_sdk_detection(self):
        self.write_params({"app_mode": "invalid"})
        with (
            mock.patch.object(sys, "argv", [str(SCRIPT), "-c", str(self.project_path)]),
            mock.patch.object(LIFECYCLE, "find_sdk") as find_sdk,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            with self.assertRaises(LIFECYCLE.LifecycleError):
                LIFECYCLE.main()
        find_sdk.assert_not_called()


class EmulatorOwnershipPolicyTests(unittest.TestCase):
    def test_policy_is_independent_from_initial_avd_state(self):
        for started in (False, True):
            with self.subTest(started_by_script=started):
                self.assertFalse(LIFECYCLE.should_shutdown_emulator(
                    is_emulator=True, emulator_policy="keep_open",
                ))
                self.assertTrue(LIFECYCLE.should_shutdown_emulator(
                    is_emulator=True, emulator_policy="close_after",
                ))

    def test_force_stop_app_process_waits_for_pid_disappearance(self):
        expected = {"status": "PASS", "pid_before": "1234"}
        with mock.patch.object(LIFECYCLE, "force_stop_and_verify", return_value=expected) as stop:
            LIFECYCLE.force_stop_app_process("adb", "emulator-5554")
        stop.assert_called_once_with(
            "adb", "emulator-5554", LIFECYCLE.APP_PACKAGE,
            timeout=LIFECYCLE.APP_TIMEOUT,
            warning_after=LIFECYCLE.WAIT_TIME,
            adb_timeout=LIFECYCLE.ADB_TIMEOUT,
            poll_interval=LIFECYCLE.POLL_INTERVAL,
        )

    def test_physical_devices_are_never_shutdown(self):
        for policy in ("keep_open", "close_after"):
            self.assertFalse(LIFECYCLE.should_shutdown_emulator(
                is_emulator=False, emulator_policy=policy,
            ))

    def test_error_cleanup_closes_preexisting_avd_when_requested(self):
        with (
            mock.patch.object(LIFECYCLE, "EMULATOR_POLICY", "close_after"),
            mock.patch.object(LIFECYCLE, "ACTIVE_ADB", "adb"),
            mock.patch.object(LIFECYCLE, "ACTIVE_SERIAL", "emulator-5554"),
            mock.patch.object(LIFECYCLE, "command", return_value=completed()) as run,
        ):
            LIFECYCLE.cleanup_owned_emulator_on_error()
        self.assertEqual(run.call_args.args[0], ["adb", "-s", "emulator-5554", "emu", "kill"])
        self.assertEqual(run.call_args.kwargs["timeout"], max(LIFECYCLE.ADB_TIMEOUT, 5.0))

    def test_error_cleanup_keeps_avd_open_when_requested(self):
        with (
            mock.patch.object(LIFECYCLE, "EMULATOR_POLICY", "keep_open"),
            mock.patch.object(LIFECYCLE, "ACTIVE_ADB", "adb"),
            mock.patch.object(LIFECYCLE, "ACTIVE_SERIAL", "emulator-5554"),
            mock.patch.object(LIFECYCLE, "command") as run,
        ):
            LIFECYCLE.cleanup_owned_emulator_on_error()
        run.assert_not_called()

    def test_error_cleanup_terminates_startup_process_for_close_policy(self):
        process = mock.Mock()
        process.poll.return_value = None
        with (
            mock.patch.object(LIFECYCLE, "EMULATOR_POLICY", "close_after"),
            mock.patch.object(LIFECYCLE, "ACTIVE_ADB", "adb"),
            mock.patch.object(LIFECYCLE, "ACTIVE_SERIAL", None),
            mock.patch.object(LIFECYCLE, "ACTIVE_AVD_NAME", "Test_AVD"),
            mock.patch.object(LIFECYCLE, "ACTIVE_EMULATOR_PROCESS", process),
            mock.patch.object(LIFECYCLE, "find_running_avd", return_value=""),
        ):
            LIFECYCLE.cleanup_owned_emulator_on_error()
        process.terminate.assert_called_once_with()
        process.wait.assert_called_once_with(timeout=5)


class EmulatorLifecycleRecentsTests(unittest.TestCase):
    def test_hidden_task_is_not_reported_as_visible_in_recents(self):
        output = f"""Recent tasks:
  mHiddenTasks=[Task{{71ee088 #33 type=standard A=10242:{LIFECYCLE.APP_PACKAGE}}}]
"""
        with mock.patch.object(LIFECYCLE, "adb_command", return_value=completed(output)):
            present, detail = LIFECYCLE.app_is_open("adb", "emulator-5554")
        self.assertFalse(present)
        self.assertIn("Nessuna attività recente visibile", detail)

    def test_visible_task_is_reported_as_present_in_recents(self):
        output = f"""Recent tasks:
  * Recent #0: Task{{71ee088 #33 type=standard A=10242:{LIFECYCLE.APP_PACKAGE}}}
"""
        with mock.patch.object(LIFECYCLE, "adb_command", return_value=completed(output)):
            present, detail = LIFECYCLE.app_is_open("adb", "emulator-5554")
        self.assertTrue(present)
        self.assertIn(LIFECYCLE.APP_PACKAGE, detail)

    PIXEL_RECENTS_XML = """<?xml version='1.0' encoding='UTF-8'?>
<hierarchy rotation="0">
  <node index="0" class="android.widget.FrameLayout" package="com.google.android.apps.nexuslauncher" bounds="[0,0][1080,2400]">
    <node index="0" resource-id="com.google.android.apps.nexuslauncher:id/overview_panel" class="android.widget.ListView" bounds="[0,0][1080,2400]">
      <node index="1" resource-id="com.google.android.apps.nexuslauncher:id/task_view_single" class="android.widget.FrameLayout" clickable="true" bounds="[173,258][907,1889]">
        <node index="0" resource-id="com.google.android.apps.nexuslauncher:id/snapshot" content-desc="Impostazioni" class="android.widget.FrameLayout" bounds="[173,258][907,1889]" />
      </node>
    </node>
  </node>
</hierarchy>"""

    def setUp(self) -> None:
        LIFECYCLE.APP_NAME = "Impostazioni Android"
        LIFECYCLE.APP_PACKAGE = "com.android.settings"

    def test_pixel_launcher_card_is_found_from_localized_snapshot_label(self):
        self.assertEqual(
            LIFECYCLE.app_card_bounds(self.PIXEL_RECENTS_XML),
            (173, 258, 907, 1889),
        )

    def test_card_for_another_app_is_not_selected(self):
        LIFECYCLE.APP_NAME = "Ciao-GUI"
        self.assertIsNone(LIFECYCLE.app_card_bounds(self.PIXEL_RECENTS_XML))

    def test_app_label_matching_ignores_android_suffix_and_case(self):
        self.assertEqual(
            LIFECYCLE.normalized_app_label("Impostazioni Android"),
            LIFECYCLE.normalized_app_label("IMPOSTAZIONI"),
        )

    def test_home_waits_for_home_state_without_fixed_delay(self):
        with (
            mock.patch.object(LIFECYCLE, "adb_command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "wait_for") as wait,
            mock.patch.object(LIFECYCLE.time, "sleep") as sleep,
        ):
            LIFECYCLE.go_home_and_wait("adb", "emulator-5554", "prima di aprire Recenti")
        wait.assert_called_once()
        sleep.assert_not_called()

    def test_app_card_removal_waits_for_absence_without_fixed_delay(self):
        bounds = (100, 100, 900, 1800)
        with (
            mock.patch.object(LIFECYCLE, "recents_contains_app", return_value=(True, "presente", bounds)),
            mock.patch.object(LIFECYCLE, "adb_command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "wait_for") as wait,
            mock.patch.object(LIFECYCLE.time, "sleep") as sleep,
        ):
            LIFECYCLE.dismiss_app_card("adb", "emulator-5554")
        wait.assert_called_once()
        sleep.assert_not_called()

    def test_recents_open_uses_gesture_and_confirms_overview_panel(self):
        calls = []
        def fake_adb(_adb, *args, **kwargs):
            calls.append(args)
            if args[:3] == ("shell", "wm", "size"):
                return completed("Physical size: 1080x2400")
            return completed()
        with (
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "read_recents_xml", return_value=self.PIXEL_RECENTS_XML),
            mock.patch.object(LIFECYCLE.time, "sleep"),
        ):
            LIFECYCLE.open_recents("adb", "emulator-5554")
        self.assertIn(("shell", "input", "motionevent", "DOWN", "540", "2390"), calls)
        self.assertIn(("shell", "input", "motionevent", "MOVE", "540", "1704"), calls)
        self.assertIn(("shell", "input", "motionevent", "UP", "540", "1704"), calls)

    def test_recents_open_uses_rotated_ui_bounds_on_tablet(self):
        tablet_xml = """<?xml version='1.0' encoding='UTF-8'?>
<hierarchy rotation="3">
  <node index="0" class="android.widget.FrameLayout" package="com.android.settings" bounds="[0,0][1200,1920]">
    <node index="0" resource-id="com.android.settings:id/content" bounds="[0,48][1200,1856]" />
  </node>
</hierarchy>"""
        calls = []

        def fake_adb(_adb, *args, **kwargs):
            calls.append(args)
            if args[:3] == ("shell", "wm", "size"):
                return completed("Physical size: 1920x1200")
            return completed()

        with (
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "read_recents_xml", side_effect=[tablet_xml, self.PIXEL_RECENTS_XML]),
            mock.patch.object(LIFECYCLE.time, "sleep"),
        ):
            LIFECYCLE.open_recents("adb", "emulator-5554")

        self.assertIn(("shell", "input", "motionevent", "DOWN", "600", "1910"), calls)
        self.assertIn(("shell", "input", "motionevent", "MOVE", "600", "1363"), calls)
        self.assertIn(("shell", "input", "motionevent", "UP", "600", "1363"), calls)

    def test_recents_open_fails_when_overview_panel_is_absent(self):
        with (
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=[
                completed("Physical size: 1080x2400"),
                completed(), completed(), completed(), completed(""),
                completed("mCurrentFocus=Home"),
            ]),
            mock.patch.object(LIFECYCLE, "read_recents_xml", return_value="<hierarchy><node resource-id='home' bounds='[0,0][1080,2400]'/></hierarchy>"),
            mock.patch.object(LIFECYCLE.time, "sleep"),
        ):
            with self.assertRaisesRegex(LIFECYCLE.LifecycleError, "non ha aperto"):
                LIFECYCLE.open_recents("adb", "emulator-5554")


if __name__ == "__main__":
    unittest.main(verbosity=2)
