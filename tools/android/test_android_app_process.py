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

    def test_force_stop_waits_until_package_pid_disappears(self):
        with mock.patch.object(
            app_process.subprocess, "run",
            side_effect=[
                self.completed(0, "1234"),
                self.completed(0, ""),
                self.completed(1, ""),
            ],
        ) as run:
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
        with mock.patch.object(
            app_process.subprocess, "run",
            side_effect=[
                self.completed(1),
                self.completed(0),
                self.completed(1),
            ],
        ):
            result = app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=10,
            )
        self.assertIsNone(result["pid_before"])
        self.assertTrue(result["verified"])

    def test_force_stop_fails_when_process_remains_alive(self):
        with (
            mock.patch.object(
                app_process.subprocess, "run",
                side_effect=[
                    self.completed(0, "1234"),
                    self.completed(0),
                    self.completed(0, "1234"),
                ],
            ),
            mock.patch.object(app_process.time, "monotonic", side_effect=[0, 2]),
            mock.patch.object(app_process.time, "sleep"),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "ancora attivo"),
        ):
            app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui",
                timeout=1, poll_interval=0.1,
            )

    def test_force_stop_rejects_adb_command_failure(self):
        with (
            mock.patch.object(
                app_process.subprocess, "run",
                side_effect=[
                    self.completed(0, "1234"),
                    self.completed(1, "permission denied"),
                ],
            ),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "permission denied"),
        ):
            app_process.force_stop_and_verify(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=10,
            )

    def test_pidof_unexpected_exit_is_reported(self):
        with (
            mock.patch.object(
                app_process.subprocess, "run",
                return_value=self.completed(127, "pidof: not found"),
            ),
            self.assertRaisesRegex(app_process.AndroidAppProcessError, "not found"),
        ):
            app_process.package_pid(
                "adb", "emulator-5554", "com.dave2k.ciaogui", timeout=5,
            )


if __name__ == "__main__":
    unittest.main()
