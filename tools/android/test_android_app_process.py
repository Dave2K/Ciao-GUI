#!/usr/bin/env python3
"""Test unitari delle primitive ADB per il ciclo di vita del processo app."""

from __future__ import annotations

import subprocess
import unittest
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
            self.fake_process(self.completed(0)),
            self.fake_process(self.completed(1)),
        ]
        with mock.patch.object(app_process.subprocess, "Popen", side_effect=processes) as run:
            result = app_process.force_stop_and_verify("adb", "emulator-5554", "com.dave2k.ciaogui")
        self.assertEqual(result, {
            "status": "PASS", "method": "am force-stop",
            "pid_before": "1234", "pid_after": None, "verified": True,
        })
        self.assertEqual(run.call_args_list[0].args[0][-2:], ["pidof", "com.dave2k.ciaogui"])
        self.assertEqual(run.call_args_list[1].args[0][-2:], ["force-stop", "com.dave2k.ciaogui"])
        self.assertEqual(run.call_args_list[2].args[0][-2:], ["pidof", "com.dave2k.ciaogui"])
        self.assertTrue(all("timeout" not in call.kwargs for call in run.call_args_list))

    def test_force_stop_succeeds_when_package_was_already_stopped(self):
        processes = [
            self.fake_process(self.completed(1)),
            self.fake_process(self.completed(0)),
            self.fake_process(self.completed(1)),
        ]
        with mock.patch.object(app_process.subprocess, "Popen", side_effect=processes):
            result = app_process.force_stop_and_verify("adb", "emulator-5554", "com.dave2k.ciaogui")
        self.assertIsNone(result["pid_before"])
        self.assertTrue(result["verified"])

    def test_force_stop_rechecks_until_process_disappears(self):
        processes = [
            self.fake_process(self.completed(0, "1234")),
            self.fake_process(self.completed(0)),
            self.fake_process(self.completed(0, "1234")),
            self.fake_process(self.completed(1)),
        ]
        with mock.patch.object(app_process.subprocess, "Popen", side_effect=processes), \
             mock.patch.object(app_process.time, "sleep") as sleep:
            result = app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui", poll_interval=0.1,
            )
        self.assertTrue(result["verified"])
        sleep.assert_called_once_with(0.1)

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
            app_process.force_stop_and_verify("adb", "emulator-5554", "com.dave2k.ciaogui")

    def test_adb_uses_unbounded_process_communication(self):
        process = self.fake_process(self.completed(0, "device"))
        with mock.patch.object(app_process.subprocess, "Popen", return_value=process):
            result = app_process.adb_run("adb", "emulator-5554", "get-state")
        self.assertEqual(result.stdout, "device")
        process.communicate.assert_called_once_with()

    def test_adb_ctrl_c_terminates_running_command(self):
        process = mock.Mock()
        process.returncode = None
        process.poll.return_value = None
        process.communicate.side_effect = [KeyboardInterrupt(), ("", None)]
        with (
            mock.patch.object(app_process.subprocess, "Popen", return_value=process),
            self.assertRaises(KeyboardInterrupt),
        ):
            app_process.adb_run("adb", "emulator-5554", "shell", "getprop")
        process.terminate.assert_called_once_with()
        process.communicate.assert_called_with()

    def test_pidof_unexpected_exit_is_reported(self):
        with (
            mock.patch.object(
                app_process.subprocess, "Popen",
                return_value=self.fake_process(self.completed(127, "pidof: not found")),
            ),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "not found"),
        ):
            app_process.package_pid("adb", "emulator-5554", "com.example.app")


if __name__ == "__main__":
    unittest.main()
