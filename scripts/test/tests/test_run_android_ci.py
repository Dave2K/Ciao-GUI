from __future__ import annotations

import importlib.util
import json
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


def run_report(*, test_status="SKIP", mode="run", result="SUCCESS"):
    phases = {
        "build": {"status": "PASS"},
        "install": {"status": "PASS"},
        "launch": {"status": "PASS"},
        "test": {"status": test_status},
        "cleanup": {
            "status": "PASS",
            "avd_policy": "keep_open",
            "configured_avd_policy": "keep_open",
            "diagnostic": {
                "device_type": "emulator",
                "avd_name": "Ciao_CI_Phone",
                "serial": "emulator-5554",
                "app_final_state": {
                    "process_running": True,
                    "foreground": True,
                },
            },
        },
    }
    return {
        "mode": mode,
        "result": result,
        "phases": phases,
    }


class RunAndroidCiTests(unittest.TestCase):
    def test_runs_targets_in_order_and_propagates_config(self):
        calls = []

        def runner(command, **kwargs):
            calls.append((command, kwargs))
            return subprocess.CompletedProcess(command, 0)

        result = MODULE.run_targets(
            ["android", "android-tools"],
            "Ciao_CI_Phone",
            "project-test.json",
            runner=runner,
        )

        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 2)
        self.assertIn("--target", calls[0][0])
        self.assertIn("android", calls[0][0])
        self.assertIn("--avd-name", calls[0][0])
        self.assertIn("Ciao_CI_Phone", calls[0][0])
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
            "Ciao_CI_Phone",
            runner=runner,
        )

        self.assertEqual(result, 7)
        self.assertEqual(len(calls), 1)

    def test_rejects_empty_avd_name(self):
        self.assertEqual(MODULE.run_targets(["android-tools"], " "), 2)

    def test_run_only_executes_real_runner_and_checks_report(self):
        calls = []
        report = run_report()

        def runner(command, **kwargs):
            calls.append((command, kwargs))
            output = "APP_TEST_RUNNER_RESULT=" + json.dumps(report) + "\n"
            return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

        result = MODULE.run_run_only_scenario(
            "Ciao_CI_Phone", "project-ci.json", runner=runner
        )

        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 1)
        command, kwargs = calls[0]
        self.assertIn(str(MODULE.LAUNCHER_SCRIPT), command)
        self.assertEqual(command[command.index("--scenario") + 1], "run_debug")
        self.assertEqual(command[command.index("--avd-name") + 1], "Ciao_CI_Phone")
        self.assertEqual(command[-2:], ["-c", "project-ci.json"])
        self.assertTrue(kwargs["capture_output"])
        self.assertTrue(kwargs["text"])

    def test_run_only_rejects_a_functional_test_execution(self):
        report = run_report(test_status="PASS")

        def runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0,
                stdout="APP_TEST_RUNNER_RESULT=" + json.dumps(report) + "\n",
                stderr="",
            )

        self.assertEqual(
            MODULE.run_run_only_scenario("Ciao_CI_Phone", runner=runner), 1
        )

    def test_run_only_rejects_cleanup_that_would_close_avd(self):
        report = run_report()
        report["phases"]["cleanup"]["avd_policy"] = "close_after"

        def runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0,
                stdout="APP_TEST_RUNNER_RESULT=" + json.dumps(report) + "\n",
                stderr="",
            )

        self.assertEqual(
            MODULE.run_run_only_scenario("Ciao_CI_Phone", runner=runner), 1
        )

    def test_full_android_mode_runs_both_targets_and_run_only(self):
        calls = []

        def runner(command, **kwargs):
            calls.append((command, kwargs))
            if str(MODULE.LAUNCHER_SCRIPT) in command:
                report = run_report()
                return subprocess.CompletedProcess(
                    command, 0,
                    stdout="APP_TEST_RUNNER_RESULT=" + json.dumps(report) + "\n",
                    stderr="",
                )
            return subprocess.CompletedProcess(command, 0)

        result = MODULE.run_targets(
            ["android", "android-tools"],
            "Ciao_CI_Phone",
            runner=runner,
            include_run_only=True,
        )
        self.assertEqual(result, 0)
        self.assertEqual(len(calls), 3)
        self.assertIn(str(MODULE.LAUNCHER_SCRIPT), calls[2][0])

    def test_full_android_mode_requests_run_only_after_targets(self):
        with patch.object(MODULE, "run_targets", return_value=0) as run:
            self.assertEqual(
                MODULE.main(["--avd-name", "Ciao_CI_Phone", "--full-android"]),
                0,
            )
        run.assert_called_once_with(
            ["android", "android-tools"],
            "Ciao_CI_Phone",
            None,
            include_run_only=True,
        )

    def test_default_mode_runs_android_tools_without_run_only(self):
        with patch.object(MODULE, "run_targets", return_value=0) as run:
            self.assertEqual(MODULE.main(["--avd-name", "Ciao_CI_Tablet"]), 0)
        run.assert_called_once_with(
            ["android-tools"],
            "Ciao_CI_Tablet",
            None,
            include_run_only=False,
        )

    def test_run_only_rejects_app_not_left_in_foreground(self):
        report = run_report()
        report["phases"]["cleanup"]["diagnostic"]["app_final_state"]["foreground"] = False

        def runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0,
                stdout="APP_TEST_RUNNER_RESULT=" + json.dumps(report) + "\\n",
                stderr="",
            )

        self.assertEqual(
            MODULE.run_run_only_scenario("Ciao_CI_Phone", runner=runner), 1
        )

    def test_run_only_rejects_wrong_avd_in_final_diagnostics(self):
        report = run_report()
        report["phases"]["cleanup"]["diagnostic"]["avd_name"] = "Other_AVD"

        def runner(command, **kwargs):
            return subprocess.CompletedProcess(
                command, 0,
                stdout="APP_TEST_RUNNER_RESULT=" + json.dumps(report) + "\\n",
                stderr="",
            )

        self.assertEqual(
            MODULE.run_run_only_scenario("Ciao_CI_Phone", runner=runner), 1
        )

    def test_linux_workspace_defines_the_android_debug_task(self):
        shared = json.loads(
            (ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8")
        )
        self.assertFalse(
            any(
                task["label"].startswith("05 RUN - Android")
                for task in shared["tasks"]
            )
        )

        workspace = json.loads(
            (ROOT / "Ciao-GUI.Linux.code-workspace").read_text(encoding="utf-8")
        )
        tasks = workspace["tasks"]["tasks"]
        task = next(item for item in tasks if item["label"] == "[Ciao-GUI.Linux.code-workspace] 05 RUN - Android Debug (Linux)")
        self.assertEqual(task["type"], "process")
        self.assertEqual(task["command"], "python3")
        self.assertEqual(
            task["args"],
            ["scripts/run/run-androidOS.py", "--scenario", "run_debug"],
        )
        self.assertEqual(task["options"]["cwd"], "${workspaceFolder}")
        self.assertNotIn("windows", task)
        self.assertNotIn("osx", task)

        for workspace_name in ("Ciao-GUI.Windows.code-workspace", "Ciao-GUI.macOS.code-workspace"):
            other_workspace = json.loads(
                (ROOT / workspace_name).read_text(encoding="utf-8")
            )
            other_tasks = other_workspace.get("tasks", {}).get("tasks", [])
            self.assertNotIn(
                "[Ciao-GUI.Linux.code-workspace] 05 RUN - Android Debug (Linux)",
                [item.get("label") for item in other_tasks],
            )


if __name__ == "__main__":
    unittest.main()
