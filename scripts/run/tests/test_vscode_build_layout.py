from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.common.project_config import resolve_build_layout_path

ROOT = Path(__file__).resolve().parents[3]


class VscodeBuildLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
        cls.tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))
        cls.launch = json.loads((ROOT / ".vscode" / "launch.json").read_text(encoding="utf-8"))
        cls.tasks_by_label = {task["label"]: task for task in cls.tasks["tasks"]}

    def test_linux_native_run_tasks_delegate_path_resolution_to_project_aware_helper(self):
        for label in ("[.vscode/tasks.json] 01 RUN - Desktop Debug", "[.vscode/tasks.json] 02 RUN - Desktop Release"):
            with self.subTest(label=label):
                task = self.tasks_by_label[label]
                self.assertEqual(task["linux"]["command"], "python3")
                self.assertEqual(task["linux"]["args"][0], "scripts/build/linux-native-cargo.py")
                self.assertNotIn("CARGO_TARGET_DIR", json.dumps(task["linux"]))
                self.assertNotIn("CIAO_GUI_LOG_DIR", json.dumps(task["linux"]))

    def test_linux_test_tasks_delegate_path_resolution_to_test_suite(self):
        for label in ("[.vscode/tasks.json] 11 TEST - ciao-core", "[.vscode/tasks.json] 12 TEST - Cloud Native", "[.vscode/tasks.json] 13 TEST - Cloud Web"):
            with self.subTest(label=label):
                task = self.tasks_by_label[label]
                self.assertEqual(task["command"], "python3")
                self.assertEqual(task["args"][0], "scripts/test/test-suite.py")
                self.assertNotIn("CARGO_TARGET_DIR", json.dumps(task))
                self.assertNotIn("CIAO_GUI_LOG_DIR", json.dumps(task))

    def test_native_control_and_debugger_build_use_project_aware_runner(self):
        control = self.tasks_by_label["[.vscode/tasks.json] 20 CONTROL - Check Native"]
        self.assertEqual(control["command"], "python3")
        self.assertEqual(control["args"], ["scripts/test/test-suite.py", "--step", "native-check"])

        build = self.tasks_by_label["[.vscode/tasks.json] Ciao-GUI: build desktop Debug"]
        self.assertEqual(build["linux"]["command"], "python3")
        self.assertEqual(build["linux"]["args"][0], "scripts/build/linux-native-cargo.py")
        self.assertEqual(build["linux"]["args"][1], "build")
        self.assertNotIn("CARGO_TARGET_DIR", json.dumps(build["linux"]))
        self.assertNotIn("CARGO_TARGET_DIR", json.dumps(build.get("options", {})))
        self.assertNotIn("CIAO_GUI_LOG_DIR", json.dumps(build.get("options", {})))

    def test_debugger_binary_matches_configured_native_build_layout(self):
        configured_target = resolve_build_layout_path(
            ROOT, self.project, "host.linux",
            "target.native-linux-desktop", "native/cargo",
        )
        expected = "${workspaceFolder}/" + (configured_target / "debug" / "ciao-gui").relative_to(ROOT).as_posix()
        debug = next(
            item for item in self.launch["configurations"]
            if item.get("name") == "Ciao-GUI: Debug desktop (CodeLLDB)"
        )
        self.assertEqual(debug["program"], expected)


if __name__ == "__main__":
    unittest.main()
