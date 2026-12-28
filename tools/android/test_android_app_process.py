#!/usr/bin/env python3
"""Test unitari delle primitive ADB per il ciclo di vita del processo app."""

from __future__ import annotations

import io
import subprocess
import unittest
from contextlib import redirect_stdout
from unittest import mock

import app_process


class AndroidAppProcessTests(unittest.TestCase):
    def completed(self, returncode: int, stdout: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=[], returncode=returncode, stdout=stdout)

    def fake_process(self, completed: subprocess.CompletedProcess[str]):
        process = mock.Mock()
        process.returncode = completed.returncode
        process.communicate.return_value = (completed.stdout, None)
        process.poll.return_value = completed.returncode
        return process

    def test_force_stop_waits_until_package_pid_disappears(self):
        processes = [
            self.fake_process(self.completed(0, "1234")),
            self.fake_process(self.completed(0, "")),
            self.fake_process(self.completed(1, "")),
        ]
        with mock.patch.object(app_process.subprocess, "Popen", side_effect=processes) as run:
            result = app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=10,
            )
        self.assertEqual(result, {
            "status": "PASS",
            "method": "am force-stop",
            "pid_before": "1234",
            "pid_after": None,
            "verified": True,
        })
        self.assertEqual(run.call_args_list[0].args[0][-2:], ["pidof", "com.dave2k.ciaogui"])
        self.assertEqual(run.call_args_list[1].args[0][-2:], ["force-stop", "com.dave2k.ciaogui"])
        self.assertEqual(run.call_args_list[2].args[0][-2:], ["pidof", "com.dave2k.ciaogui"])

    def test_force_stop_succeeds_when_package_was_already_stopped(self):
        processes = [
            self.fake_process(self.completed(1)),
            self.fake_process(self.completed(0)),
            self.fake_process(self.completed(1)),
        ]
        with mock.patch.object(app_process.subprocess, "Popen", side_effect=processes):
            result = app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=10,
            )
        self.assertIsNone(result["pid_before"])
        self.assertTrue(result["verified"])

    def test_force_stop_fails_when_process_remains_alive(self):
        clock = [0.0]
        with (
            mock.patch.object(
                app_process.subprocess, "Popen",
                side_effect=[
                    self.fake_process(self.completed(0, "1234")),
                    self.fake_process(self.completed(0)),
                    self.fake_process(self.completed(0, "1234")),
                ],
            ),
            mock.patch.object(app_process.time, "monotonic", side_effect=lambda: clock[0]),
            mock.patch.object(
                app_process.time, "sleep",
                side_effect=lambda seconds: clock.__setitem__(0, clock[0] + 2),
            ),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "ancora attivo"),
        ):
            app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui",
                timeout=1, poll_interval=0.1,
            )

    def test_force_stop_rejects_adb_command_failure(self):
        with (
            mock.patch.object(
                app_process.subprocess, "Popen",
                side_effect=[
                    self.fake_process(self.completed(0, "1234")),
                    self.fake_process(self.completed(1, "permission denied")),
                ],
            ),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "permission denied"),
        ):
            app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=10,
            )

    def test_adb_wait_time_warns_then_continues_until_command_completes(self):
        process = mock.Mock()
        process.returncode = 0
        process.poll.return_value = 0
        process.communicate.side_effect = [
            subprocess.TimeoutExpired("adb shell pidof package", 1, output="in corso"),
            ("pid=1234", None),
        ]
        output = io.StringIO()
        with (
            mock.patch.object(app_process.subprocess, "Popen", return_value=process),
            redirect_stdout(output),
        ):
            result = app_process.adb_run(
                "adb", "emulator-5554", "pidof", "com.example.app",
                timeout=10, warning_after=1,
            )
        self.assertEqual(result.stdout, "pid=1234")
        self.assertIn("WARNING [Android/ADB]", output.getvalue())
        self.assertIn("emulator-5554", output.getvalue())
        self.assertIn("Ctrl+C", output.getvalue())

    def test_adb_ctrl_c_terminates_the_running_command(self):
        process = mock.Mock()
        process.poll.return_value = None
        process.communicate.side_effect = [KeyboardInterrupt(), ("", None)]
        with (
            mock.patch.object(app_process.subprocess, "Popen", return_value=process),
            self.assertRaises(KeyboardInterrupt),
        ):
            app_process.adb_run(
                "adb", "emulator-5554", "shell", "getprop",
                timeout=10, warning_after=0,
            )
        process.terminate.assert_called_once_with()
        process.communicate.assert_called_with(timeout=2)

    def test_pidof_unexpected_exit_is_reported(self):
        with (
            mock.patch.object(
                app_process.subprocess, "Popen",
                return_value=self.fake_process(self.completed(127, "pidof: not found")),
            ),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "not found"),
        ):
            app_process.package_pid(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=5,
            )


if __name__ == "__main__":
    unittest.main()
