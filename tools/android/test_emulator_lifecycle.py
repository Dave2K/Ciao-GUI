#!/usr/bin/env python3
"""Test automatici isolati per tools/android/emulator-lifecycle.py.

Usa esclusivamente la libreria standard Python. I comandi ADB, l'avvio
dell'emulatore, le attese e le interazioni Android sono simulati: nessun
dispositivo reale viene modificato.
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


def completed(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout)


def app_state(
    *,
    recent: bool = False,
    foreground: bool = False,
    running: bool = False,
) -> dict[str, object]:
    return {
        "package": "com.example.test",
        "in_recents": recent,
        "foreground": foreground,
        "process_running": running,
        "pid": "1234" if running else None,
        "recents_detail": "fixture Recenti",
        "foreground_detail": "fixture Activity",
    }


class EmulatorLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.environment_patch = mock.patch.dict(os.environ, {
            key: "" for key in (
                "APP_NAME", "APP_PACKAGE", "AVD_NAME", "ANDROID_SERIAL",
                "TIMEOUT", "ADB_TIMEOUT", "BOOT_TIMEOUT", "APP_TIMEOUT",
                "WAIT_TIME", "APP_MODE", "ANDROID_HOME", "ANDROID_SDK_ROOT",
                "ADB", "EMULATOR",
            )
        })
        self.environment_patch.start()
        self.addCleanup(self.environment_patch.stop)
        LIFECYCLE.FINAL_DIAGNOSTICS.clear()
        LIFECYCLE.CURRENT_STAGE = "test"

    def test_cli_help_contains_summary_modes_and_exit_codes(self) -> None:
        env = os.environ.copy()
        for key in (
            "TIMEOUT", "ADB_TIMEOUT", "BOOT_TIMEOUT", "APP_TIMEOUT",
            "WAIT_TIME", "APP_NAME", "APP_PACKAGE", "AVD_NAME",
            "APP_MODE", "ANDROID_SERIAL",
        ):
            env.pop(key, None)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--help"],
            capture_output=True,
            text=True,
            timeout=10,
            env=env,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for option in (
            "--help", "--avd-name", "--serial", "--app-mode",
            "--app-name", "--app-package", "--timeout", "--wait-time",
            "--adb-timeout", "--boot-timeout", "--app-timeout",
            "--config", "--dry-run", "--verbose", "--keep-emulator-open",
            "--close-emulator", "--leave-app-open", "--keep-app-open-if-running",
        ):
            self.assertIn(option, result.stdout)
        for mode in ("restart", "start", "keep", "stop", "none"):
            self.assertIn(mode, result.stdout)
        self.assertIn("DIAGNOSTICA_FINALE", result.stdout)
        self.assertIn("2 = argomenti non validi", result.stdout)

    def test_find_sdk_uses_android_home_when_directory_exists(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory) / "Android" / "Sdk"
            sdk.mkdir(parents=True)
            with mock.patch.dict(os.environ, {"ANDROID_HOME": str(sdk)}):
                self.assertEqual(LIFECYCLE.find_sdk(), sdk)

    def test_find_tool_prefers_sdk_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sdk = Path(directory)
            adb = sdk / "platform-tools" / ("adb.exe" if sys.platform == "win32" else "adb")
            adb.parent.mkdir(parents=True)
            adb.write_text("", encoding="utf-8")
            self.assertEqual(
                LIFECYCLE.find_tool("ADB", sdk, "platform-tools", adb.name),
                str(adb),
            )

    def test_adb_command_includes_selected_serial(self) -> None:
        with mock.patch.object(LIFECYCLE, "command", return_value=completed()) as run:
            LIFECYCLE.adb_command("adb", "shell", "get-state", serial="emulator-5554")
        self.assertEqual(
            run.call_args.args[0],
            ["adb", "-s", "emulator-5554", "shell", "get-state"],
        )

    def test_command_timeout_becomes_lifecycle_error(self) -> None:
        with mock.patch.object(
            LIFECYCLE.subprocess, "run",
            side_effect=subprocess.TimeoutExpired("adb devices", 1, output=b"ADB bloccato"),
        ):
            with self.assertRaises(LIFECYCLE.LifecycleError) as caught:
                LIFECYCLE.command(["adb", "devices"], timeout=1)
        self.assertIn("Comando scaduto", str(caught.exception))
        self.assertIn("ADB bloccato", str(caught.exception))

    def test_debug_output_is_controlled_by_verbose_flag(self) -> None:
        with (
            mock.patch.object(LIFECYCLE, "VERBOSE", False),
            contextlib.redirect_stdout(io.StringIO()) as quiet,
        ):
            LIFECYCLE.debug("dettaglio")
        self.assertEqual(quiet.getvalue(), "")
        with (
            mock.patch.object(LIFECYCLE, "VERBOSE", True),
            contextlib.redirect_stdout(io.StringIO()) as verbose,
        ):
            LIFECYCLE.debug("dettaglio")
        self.assertIn("[DEBUG] dettaglio", verbose.getvalue())

    def test_app_is_open_matches_package_in_recent_tasks(self) -> None:
        output = "Recent #0: Task{abc com.example.test/.MainActivity}\n"
        with (
            mock.patch.object(LIFECYCLE, "APP_PACKAGE", "com.example.test"),
            mock.patch.object(LIFECYCLE, "adb_command", return_value=completed(output)),
        ):
            present, detail = LIFECYCLE.app_is_open("adb", "serial-1")
        self.assertTrue(present)
        self.assertIn("com.example.test", detail)

    def test_app_in_foreground_uses_window_and_activity_markers(self) -> None:
        outputs = [
            completed("mCurrentFocus=Window{abc com.example.test/.MainActivity}"),
            completed("topResumedActivity=ActivityRecord{abc com.example.test/.MainActivity}"),
        ]
        with (
            mock.patch.object(LIFECYCLE, "APP_PACKAGE", "com.example.test"),
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=outputs),
        ):
            foreground, detail = LIFECYCLE.app_in_foreground("adb", "serial-1")
        self.assertTrue(foreground)
        self.assertIn("com.example.test", detail)

    def test_device_rows_parses_online_and_offline_devices(self) -> None:
        output = (
            "List of devices attached\n"
            "emulator-5554 device product:sdk_gphone64\n"
            "R58M123456A offline transport_id:2\n"
        )
        with mock.patch.object(LIFECYCLE, "adb_command", return_value=completed(output)):
            self.assertEqual(
                LIFECYCLE.device_rows("adb"),
                [("emulator-5554", "device"), ("R58M123456A", "offline")],
            )

    def test_find_running_avd_matches_name_and_ignores_physical_devices(self) -> None:
        rows = [("R58M123456A", "device"), ("emulator-5554", "device")]
        with (
            mock.patch.object(LIFECYCLE, "device_rows", return_value=rows),
            mock.patch.object(LIFECYCLE, "avd_for_serial", return_value="Pixel_Test"),
        ):
            self.assertEqual(LIFECYCLE.find_running_avd("adb", "Pixel_Test"), "emulator-5554")
            self.assertEqual(LIFECYCLE.find_running_avd("adb", "Other_AVD"), "")

    def test_app_card_bounds_finds_clickable_parent(self) -> None:
        xml = (
            '<hierarchy bounds="[0,0][1080,2400]">'
            '<node text="" clickable="true" bounds="[10,250][1070,1200]">'
            '<node text="Ciao-GUI" bounds="[20,300][200,360]"/>'
            "</node></hierarchy>"
        )
        with mock.patch.object(LIFECYCLE, "APP_NAME", "Ciao-GUI"):
            self.assertEqual(
                LIFECYCLE.app_card_bounds(xml),
                (10, 250, 1070, 1200),
            )

    def test_app_card_bounds_returns_none_when_app_is_absent(self) -> None:
        xml = (
            '<hierarchy bounds="[0,0][1080,2400]">'
            '<node text="Another App" bounds="[10,10][500,500]"/>'
            "</hierarchy>"
        )
        self.assertIsNone(LIFECYCLE.app_card_bounds(xml))

    def test_app_state_diagnostics_distinguishes_recent_foreground_and_process(self) -> None:
        with (
            mock.patch.object(LIFECYCLE, "app_is_open", return_value=(True, "recent")),
            mock.patch.object(LIFECYCLE, "app_in_foreground", return_value=(False, "background")),
            mock.patch.object(
                LIFECYCLE, "adb_command", return_value=completed("1234\n")
            ) as adb,
            mock.patch.object(LIFECYCLE, "APP_PACKAGE", "com.example.test"),
        ):
            state = LIFECYCLE.app_state_diagnostics("adb", "serial-1")
        self.assertTrue(state["in_recents"])
        self.assertFalse(state["foreground"])
        self.assertTrue(state["process_running"])
        self.assertEqual(state["pid"], "1234")
        adb.assert_called_once()

    def test_wait_for_timeout_includes_last_diagnostic(self) -> None:
        with self.assertRaises(LIFECYCLE.LifecycleError) as caught:
            LIFECYCLE.wait_for("boot Android", lambda: (False, "sys.boot_completed='0'"), timeout=0)
        self.assertIn("TIMEOUT", str(caught.exception))
        self.assertIn("sys.boot_completed='0'", str(caught.exception))

    def test_dismiss_app_card_sends_swipe_for_detected_card(self) -> None:
        with (
            mock.patch.object(
                LIFECYCLE, "recents_contains_app",
                return_value=(True, "scheda presente", (100, 200, 900, 1500)),
            ),
            mock.patch.object(LIFECYCLE, "adb_command", return_value=completed()) as adb,
            mock.patch.object(LIFECYCLE.time, "sleep"),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            LIFECYCLE.dismiss_app_card("adb", "serial-1")
        args = adb.call_args.args
        self.assertEqual(args[:2], ("adb", "shell"))
        self.assertIn("swipe", args)
        self.assertIn("serial-1", adb.call_args.kwargs.values())

    def _run_physical_mode(
        self,
        mode: str,
        initial: dict[str, object] | None = None,
        final: dict[str, object] | None = None,
    ) -> tuple[list[tuple[str, ...]], mock.Mock, mock.Mock]:
        initial = initial or app_state()
        final = final or app_state()
        adb_calls: list[tuple[str, ...]] = []

        def fake_adb(_adb: str, *args: str, **kwargs: object) -> subprocess.CompletedProcess[str]:
            adb_calls.append(tuple(args))
            if args[:3] == ("shell", "getprop", "sys.boot_completed"):
                return completed("1\n")
            if args[:1] == ("get-state",):
                return completed("device\n")
            if args[:2] == ("shell", "pm"):
                return completed("package:/data/app/base.apk\n")
            if args[:2] == ("shell", "monkey"):
                return completed("Events injected: 1\n")
            return completed()

        def immediate_wait(_description: str, predicate, *, timeout=None) -> None:
            ready, detail = predicate()
            if not ready:
                raise LIFECYCLE.LifecycleError(f"fixture non soddisfatta: {detail}")

        states = mock.Mock(side_effect=[initial, final])
        close = mock.Mock()
        argv = [
            str(SCRIPT), "--serial", "physical-1", "--app-mode", mode,
            "--wait-time", "0", "--keep-emulator-open",
        ]
        output = io.StringIO()
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", return_value="/fake/adb") as find_tool,
            mock.patch.object(LIFECYCLE, "command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "device_rows", return_value=[("physical-1", "device")]),
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "wait_for", side_effect=immediate_wait),
            mock.patch.object(LIFECYCLE, "app_state_diagnostics", states),
            mock.patch.object(LIFECYCLE, "app_in_foreground", return_value=(True, "foreground")),
            mock.patch.object(LIFECYCLE, "close_app_from_recents", close),
            mock.patch.object(LIFECYCLE.time, "sleep"),
            contextlib.redirect_stdout(output),
        ):
            result = LIFECYCLE.main()
        self.assertEqual(result, 0)
        self.assertEqual(find_tool.call_count, 1, "Un dispositivo fisico non richiede l'eseguibile emulator.")
        return adb_calls, close, states

    def test_mode_restart_closes_existing_recent_card_then_launches(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "restart",
            app_state(recent=True, foreground=False, running=True),
            app_state(recent=True, foreground=True, running=True),
        )
        close.assert_called_once()
        self.assertTrue(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_mode_start_does_not_close_existing_app(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "start",
            app_state(recent=True, foreground=False, running=True),
            app_state(recent=True, foreground=True, running=True),
        )
        close.assert_not_called()
        self.assertTrue(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_mode_keep_preserves_running_process_without_launch(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "keep",
            app_state(recent=True, foreground=True, running=True),
            app_state(recent=True, foreground=True, running=True),
        )
        close.assert_not_called()
        self.assertFalse(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_mode_stop_force_stops_process_without_launch(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "stop",
            app_state(recent=False, foreground=False, running=True),
            app_state(),
        )
        close.assert_not_called()
        self.assertTrue(any(call[:3] == ("shell", "am", "force-stop") for call in calls))
        self.assertFalse(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_mode_none_does_not_inspect_or_launch_app(self) -> None:
        calls, close, states = self._run_physical_mode("none", app_state(), app_state())
        close.assert_not_called()
        states.assert_not_called()
        self.assertFalse(any(call[:2] == ("shell", "monkey") for call in calls))
        self.assertFalse(any(call[:2] == ("shell", "pm") for call in calls))

    def test_mode_keep_launches_when_no_process_exists(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "keep",
            app_state(),
            app_state(foreground=True, running=True),
        )
        close.assert_not_called()
        self.assertTrue(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_mode_stop_closes_recent_card_when_present(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "stop",
            app_state(recent=True, foreground=False, running=True),
            app_state(),
        )
        close.assert_called_once()
        self.assertFalse(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_restart_force_stops_process_when_not_in_recents(self) -> None:
        calls, close, _ = self._run_physical_mode(
            "restart",
            app_state(recent=False, foreground=False, running=True),
            app_state(foreground=True, running=True),
        )
        close.assert_not_called()
        self.assertTrue(any(call[:3] == ("shell", "am", "force-stop") for call in calls))
        self.assertTrue(any(call[:2] == ("shell", "monkey") for call in calls))

    def test_missing_package_fails_before_launch(self) -> None:
        adb_calls: list[tuple[str, ...]] = []

        def fake_adb(_adb: str, *args: str, **_kwargs: object) -> subprocess.CompletedProcess[str]:
            adb_calls.append(tuple(args))
            if args[:3] == ("shell", "getprop", "sys.boot_completed"):
                return completed("1\n")
            if args[:1] == ("get-state",):
                return completed("device\n")
            if args[:2] == ("shell", "pm"):
                return completed("")

            return completed()

        def immediate_wait(_description: str, predicate, *, timeout=None) -> None:
            ready, detail = predicate()
            if not ready:
                raise LIFECYCLE.LifecycleError(detail)

        argv = [str(SCRIPT), "--serial", "physical-1", "--app-mode", "restart"]
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", return_value="/fake/adb"),
            mock.patch.object(LIFECYCLE, "command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "device_rows", return_value=[("physical-1", "device")]),
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "wait_for", side_effect=immediate_wait),
            mock.patch.object(LIFECYCLE, "app_state_diagnostics", return_value=app_state()),
            mock.patch.object(LIFECYCLE, "time") as fake_time,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            with self.assertRaises(LIFECYCLE.LifecycleError) as caught:
                LIFECYCLE.main()
        self.assertIn("Package non installato", str(caught.exception))
        self.assertFalse(any(call[:2] == ("shell", "monkey") for call in adb_calls))
        fake_time.sleep.assert_not_called()

    def test_dry_run_does_not_execute_adb_or_start_emulator(self) -> None:
        argv = [str(SCRIPT), "--dry-run", "--app-mode", "none"]
        output = io.StringIO()
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
            mock.patch.object(LIFECYCLE, "command") as command,
            mock.patch.object(LIFECYCLE.subprocess, "Popen") as popen,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        command.assert_not_called()
        popen.assert_not_called()
        self.assertIn('"result": "DRY_RUN"', output.getvalue())

    def test_json_config_is_overridden_by_environment_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "settings.json"
            config_path.write_text(json.dumps({
                "app_name": "From JSON",
                "app_package": "com.example.fromjson",
                "app_mode": "none",
                "adb_timeout": 4,
                "keep_emulator_open": True,
            }), encoding="utf-8")
            argv = [
                str(SCRIPT), "--config", str(config_path),
                "--dry-run", "--app-name", "From CLI",
            ]
            output = io.StringIO()
            with (
                mock.patch.object(sys, "argv", argv),
                mock.patch.dict(os.environ, {"APP_NAME": "From ENV"}),
                mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
                mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
                contextlib.redirect_stdout(output),
            ):
                self.assertEqual(LIFECYCLE.main(), 0)
            text = output.getvalue()
            self.assertIn("APP_NAME=From CLI", text)
            self.assertIn("APP_PACKAGE=com.example.fromjson", text)
            self.assertIn("APP_MODE=none", text)
            self.assertIn("ADB_TIMEOUT=4 secondi", text)
            self.assertIn('"result": "DRY_RUN"', text)

    def test_config_can_override_legacy_timeout_per_specific_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "timeouts.json"
            config_path.write_text(json.dumps({
                "timeout": 3,
                "adb_timeout": 4,
                "boot_timeout": 5,
                "app_timeout": 6,
            }), encoding="utf-8")
            argv = [str(SCRIPT), "--config", str(config_path), "--dry-run"]
            output = io.StringIO()
            with (
                mock.patch.object(sys, "argv", argv),
                mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
                mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
                contextlib.redirect_stdout(output),
            ):
                self.assertEqual(LIFECYCLE.main(), 0)
            text = output.getvalue()
            self.assertIn("TIMEOUT=3 secondi", text)
            self.assertIn("ADB_TIMEOUT=4 secondi", text)
            self.assertIn("BOOT_TIMEOUT=5 secondi", text)
            self.assertIn("APP_TIMEOUT=6 secondi", text)

    def test_unknown_json_key_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "invalid.json"
            config_path.write_text('{"unknown_option": true}', encoding="utf-8")
            with (
                mock.patch.object(sys, "argv", [str(SCRIPT), "--config", str(config_path)]),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                with self.assertRaises(LIFECYCLE.LifecycleError) as caught:
                    LIFECYCLE.main()
        self.assertIn("Chiavi non riconosciute", str(caught.exception))

    def test_negative_wait_time_is_rejected(self) -> None:
        with (
            mock.patch.object(sys, "argv", [str(SCRIPT), "--wait-time", "-1"]),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            with self.assertRaises(LIFECYCLE.LifecycleError) as caught:
                LIFECYCLE.main()
        self.assertIn("--wait-time", str(caught.exception))

    def test_legacy_timeout_sets_all_specific_timeouts(self) -> None:
        argv = [str(SCRIPT), "--timeout", "3", "--dry-run"]
        output = io.StringIO()
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        text = output.getvalue()
        self.assertIn("ADB_TIMEOUT=3 secondi", text)
        self.assertIn("BOOT_TIMEOUT=3 secondi", text)
        self.assertIn("APP_TIMEOUT=3 secondi", text)

    def test_close_emulator_option_overrides_json_keep_setting(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            config_path = Path(directory) / "settings.json"
            config_path.write_text(json.dumps({"keep_emulator_open": True}), encoding="utf-8")
            argv = [
                str(SCRIPT), "--config", str(config_path),
                "--close-emulator", "--dry-run",
            ]
            output = io.StringIO()
            with (
                mock.patch.object(sys, "argv", argv),
                mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
                mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
                contextlib.redirect_stdout(output),
            ):
                self.assertEqual(LIFECYCLE.main(), 0)
            self.assertIn("KEEP_EMULATOR_OPEN=False", output.getvalue())
            self.assertIn("Chiusura emulatore: True", output.getvalue())

    def test_physical_serial_dry_run_does_not_resolve_emulator_binary(self) -> None:
        argv = [str(SCRIPT), "--serial", "physical-1", "--dry-run", "--app-mode", "none"]
        output = io.StringIO()
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", return_value="/fake/adb") as find_tool,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        find_tool.assert_called_once_with(
            "ADB", Path("/fake/sdk"), "platform-tools",
            "adb.exe" if sys.platform == "win32" else "adb",
        )
        self.assertIn("Chiusura emulatore: False", output.getvalue())

    def test_avd_is_closed_and_disappearance_is_verified_by_default(self) -> None:
        argv = [str(SCRIPT), "--app-mode", "none", "--wait-time", "0"]
        adb_calls: list[tuple[str, ...]] = []

        def fake_adb(_adb: str, *args: str, **_kwargs: object) -> subprocess.CompletedProcess[str]:
            adb_calls.append(tuple(args))
            if args[:3] == ("shell", "getprop", "sys.boot_completed"):
                return completed("1\n")
            if args[:1] == ("get-state",):
                return completed("device\n")
            if args[:3] == ("shell", "getprop", "ro.kernel.qemu"):
                return completed("1\n")
            return completed()

        def immediate_wait(_description: str, predicate, *, timeout=None) -> None:
            ready, detail = predicate()
            if not ready:
                raise LIFECYCLE.LifecycleError(detail)

        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
            mock.patch.object(LIFECYCLE, "command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "find_running_avd", return_value="emulator-5554"),
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "device_rows", return_value=[]),
            mock.patch.object(LIFECYCLE, "wait_for", side_effect=immediate_wait),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        self.assertTrue(any(call[:2] == ("emu", "kill") for call in adb_calls))

    def test_explicit_emulator_serial_is_selected_and_identified(self) -> None:
        argv = [
            str(SCRIPT), "--serial", "emulator-5554",
            "--app-mode", "none", "--wait-time", "0", "--keep-emulator-open",
        ]
        adb_calls: list[tuple[str, ...]] = []

        def fake_adb(_adb: str, *args: str, **_kwargs: object) -> subprocess.CompletedProcess[str]:
            adb_calls.append(tuple(args))
            if args[:3] == ("shell", "getprop", "sys.boot_completed"):
                return completed("1\n")
            if args[:1] == ("get-state",):
                return completed("device\n")
            if args[:3] == ("shell", "getprop", "ro.kernel.qemu"):
                return completed("1\n")
            return completed()

        def immediate_wait(_description: str, predicate, *, timeout=None) -> None:
            ready, detail = predicate()
            if not ready:
                raise LIFECYCLE.LifecycleError(detail)

        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
            mock.patch.object(LIFECYCLE, "command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "device_rows", return_value=[("emulator-5554", "device")]),
            mock.patch.object(LIFECYCLE, "avd_for_serial", return_value="Pixel_Test") as avd_name,
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "wait_for", side_effect=immediate_wait),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        avd_name.assert_called_once_with("/fake/adb", "emulator-5554")
        self.assertTrue(any(call[:3] == ("shell", "getprop", "ro.kernel.qemu") for call in adb_calls))

    def test_avd_is_started_when_not_already_running(self) -> None:
        argv = [str(SCRIPT), "--app-mode", "none", "--wait-time", "0", "--keep-emulator-open"]
        running = mock.Mock(side_effect=["", "emulator-5554", "emulator-5554"])
        adb_calls: list[tuple[str, ...]] = []

        def fake_adb(_adb: str, *args: str, **_kwargs: object) -> subprocess.CompletedProcess[str]:
            adb_calls.append(tuple(args))
            if args[:3] == ("shell", "getprop", "sys.boot_completed"):
                return completed("1\n")
            if args[:1] == ("get-state",):
                return completed("device\n")
            if args[:3] == ("shell", "getprop", "ro.kernel.qemu"):
                return completed("1\n")
            return completed("List of devices attached\n")

        def immediate_wait(_description: str, predicate, *, timeout=None) -> None:
            ready, detail = predicate()
            if not ready:
                raise LIFECYCLE.LifecycleError(detail)

        output = io.StringIO()
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(LIFECYCLE, "find_sdk", return_value=Path("/fake/sdk")),
            mock.patch.object(LIFECYCLE, "find_tool", side_effect=["/fake/adb", "/fake/emulator"]),
            mock.patch.object(LIFECYCLE, "command", return_value=completed()),
            mock.patch.object(LIFECYCLE, "find_running_avd", running),
            mock.patch.object(LIFECYCLE, "adb_command", side_effect=fake_adb),
            mock.patch.object(LIFECYCLE, "wait_for", side_effect=immediate_wait),
            mock.patch.object(LIFECYCLE.subprocess, "Popen") as popen,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(LIFECYCLE.main(), 0)
        popen.assert_called_once()
        self.assertIn("/fake/emulator", popen.call_args.args[0])
        self.assertIn("-avd", popen.call_args.args[0])
        self.assertTrue(any(call[:3] == ("shell", "getprop", "ro.kernel.qemu") for call in adb_calls))


if __name__ == "__main__":
    unittest.main(verbosity=2)
