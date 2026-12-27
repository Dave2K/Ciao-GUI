from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "test-native-ui-e2e.py"
SPEC = importlib.util.spec_from_file_location("native_ui_e2e", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AndroidRestartTests(unittest.TestCase):
    def test_mcp_port_comes_from_project_configuration(self):
        project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(MODULE.PORT, project["execution"]["tools"]["native_ui_e2e"]["port"])

    def test_mcp_port_can_be_injected_by_runner_configuration(self):
        with mock.patch.dict(MODULE.os.environ, {"CIAO_GUI_UI_TESTING_PORT": "8123"}):
            self.assertEqual(MODULE.configured_mcp_port(), 8123)
        with mock.patch.dict(MODULE.os.environ, {"CIAO_GUI_UI_TESTING_PORT": "70000"}):
            with self.assertRaisesRegex(RuntimeError, "Porta MCP"):
                MODULE.configured_mcp_port()

    def test_stop_android_app_uses_package_force_stop(self):
        with mock.patch.object(
            MODULE, "adb_run", return_value=mock.Mock(returncode=0, stdout="")
        ) as run:
            MODULE.stop_android_app("adb", "emulator-5554")
        run.assert_called_once_with(
            "adb", "emulator-5554", "shell", "am", "force-stop", MODULE.PACKAGE
        )

    def test_restart_force_stops_old_process_before_starting_activity(self):
        with mock.patch.object(
            MODULE,
            "adb_run",
            side_effect=[
                mock.Mock(returncode=0, stdout=""),
                mock.Mock(returncode=0, stdout="Starting: Intent"),
            ],
        ) as run:
            MODULE.restart_android_app("adb", "emulator-5554")

        self.assertEqual(run.call_count, 2)
        self.assertEqual(
            run.call_args_list[0].args,
            ("adb", "emulator-5554", "shell", "am", "force-stop", MODULE.PACKAGE),
        )
        self.assertEqual(
            run.call_args_list[1].args,
            (
                "adb", "emulator-5554", "shell", "am", "start", "-n",
                f"{MODULE.PACKAGE}/.CiaoActivity",
                "--ez", "ciao_gui_ui_testing", "true",
                "--ei", "ciao_gui_ui_testing_port", str(MODULE.PORT),
            ),
        )

    def test_restart_does_not_start_activity_if_force_stop_fails(self):
        with mock.patch.object(
            MODULE, "adb_run", return_value=mock.Mock(returncode=1, stdout="stop failed")
        ) as run:
            with self.assertRaisesRegex(RuntimeError, "stop failed"):
                MODULE.restart_android_app("adb", "emulator-5554")
        run.assert_called_once()

    def test_restart_reports_activity_start_failure(self):
        with mock.patch.object(
            MODULE,
            "adb_run",
            side_effect=[
                mock.Mock(returncode=0, stdout=""),
                mock.Mock(returncode=1, stdout="start failed"),
            ],
        ):
            with self.assertRaisesRegex(RuntimeError, "start failed"):
                MODULE.restart_android_app("adb", "emulator-5554")



class TodoListHandleTests(unittest.TestCase):
    def test_mobile_rows_list_identifier_is_supported(self):
        client = MODULE.SlintMcp()
        element = {
            "handle": {"id": "mobile-list-handle"},
            "typeNamesAndIds": [{"id": "TodoPage::mobile-rows-list"}],
        }
        with mock.patch.object(client, "tree", return_value=[element]):
            self.assertEqual(
                client.list_handle({"id": "root"}, MODULE.TODO_LIST_HINTS),
                element["handle"],
            )

    def test_all_todo_scroll_call_sites_share_the_canonical_hints(self):
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn('"mobile-rows_list"', source)
        self.assertEqual(source.count("TODO_LIST_HINTS"), 13)


if __name__ == "__main__":
    unittest.main(verbosity=2)
