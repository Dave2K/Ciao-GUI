from __future__ import annotations

import importlib.util
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[3]
MODULE_PATH = ROOT / "scripts/test/run-android-ci.py"
SPEC = importlib.util.spec_from_file_location("run_android_ci", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RunAndroidCiTests(unittest.TestCase):
    def test_runs_targets_in_order_and_propagates_config(self):
        calls = []

        def runner(command, **kwargs):
            calls.append((command, kwargs))
            return subprocess.CompletedProcess(command, 0)

        result = MODULE.run_targets(
            ["android", "android-tools"],
            "Medium_Phone_API_37.0",
            "project-test.json",
            runner=runner,
        )

        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 2)
        self.assertIn("--target", calls[0][0])
        self.assertIn("android", calls[0][0])
        self.assertIn("--avd-name", calls[0][0])
        self.assertIn("Medium_Phone_API_37.0", calls[0][0])
        self.assertEqual(calls[0][0][-2:], ["-c", "project-test.json"])
        self.assertEqual(calls[1][0][calls[1][0].index("--target") + 1], "android-tools")
        self.assertEqual(calls[0][1]["cwd"], ROOT)
        self.assertFalse(calls[0][1]["check"])

    def test_stops_after_first_failed_target(self):
        calls = []

        def runner(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 7)

        result = MODULE.run_targets(
            ["android", "android-tools"],
            "Medium_Phone_API_37.0",
            runner=runner,
        )

        self.assertEqual(result, 7)
        self.assertEqual(len(calls), 1)

    def test_rejects_empty_avd_name(self):
        self.assertEqual(MODULE.run_targets(["android-tools"], " "), 2)

    def test_full_android_mode_runs_both_targets(self):
        with patch.object(MODULE, "run_targets", return_value=0) as run:
            self.assertEqual(
                MODULE.main(["--avd-name", "Medium_Phone_API_37.0", "--full-android"]),
                0,
            )
        run.assert_called_once_with(
            ["android", "android-tools"], "Medium_Phone_API_37.0", None
        )

    def test_default_mode_runs_android_tools_only(self):
        with patch.object(MODULE, "run_targets", return_value=0) as run:
            self.assertEqual(MODULE.main(["--avd-name", "Small_Tablet_API_37.0"]), 0)
        run.assert_called_once_with(["android-tools"], "Small_Tablet_API_37.0", None)


if __name__ == "__main__":
    unittest.main()
