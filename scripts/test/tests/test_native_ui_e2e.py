from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "test-native-ui-e2e.py"
SPEC = importlib.util.spec_from_file_location("native_ui_e2e", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class AndroidRestartTests(unittest.TestCase):
    def setUp(self):
        MODULE.configure_runtime()

    def test_mcp_port_and_android_identity_come_from_project_configuration(self):
        project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
        profile = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["ui_e2e"]
        self.assertEqual(MODULE.PORT, project["execution"]["tools"]["native_ui_e2e"]["port"])
        self.assertEqual(MODULE.PACKAGE, profile["app_package"])
        self.assertEqual(MODULE.ACTIVITY, profile["app_activity"])
        self.assertEqual(MODULE.SlintMcp().url, f"http://127.0.0.1:{MODULE.PORT}/mcp")

    def test_selected_project_document_controls_port_package_and_activity(self):
        project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["tools"]["native_ui_e2e"]["port"] = 8123
        profile = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["ui_e2e"]
        profile["app_package"] = "org.example.ciaogui"
        profile["app_activity"] = ".MainActivity"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project-test.json"
            path.write_text(json.dumps(project), encoding="utf-8")
            config = MODULE.configure_runtime(str(path))
        self.assertEqual(config, {
            "port": 8123,
            "app_package": "org.example.ciaogui",
            "app_activity": ".MainActivity",
        })
        self.assertEqual(MODULE.SlintMcp().url, "http://127.0.0.1:8123/mcp")

    def test_invalid_mcp_port_is_rejected(self):
        project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["tools"]["native_ui_e2e"]["port"] = 70000
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project-test.json"
            path.write_text(json.dumps(project), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "port"):
                MODULE.load_ui_e2e_configuration(str(path))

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
                f"{MODULE.PACKAGE}/{MODULE.ACTIVITY}",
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



    def test_desktop_build_path_comes_from_selected_project_layout(self):
        project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
        entry = next(
            item for item in project["execution"]["build_layout"]
            if item["host"] == "host.linux" and item["target"] == "target.native-linux-desktop"
        )
        entry["directories"] = [
            value.replace("linux/", "custom-host/")
            for value in entry["directories"]
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project-test.json"
            path.write_text(json.dumps(project), encoding="utf-8")
            MODULE.configure_runtime(str(path))
        with mock.patch.object(MODULE.sys, "platform", "linux"):
            self.assertEqual(
                MODULE.desktop_cargo_target(),
                MODULE.ROOT / "build/custom-host/native/cargo",
            )
            self.assertEqual(
                MODULE.desktop_report_directory(),
                MODULE.ROOT / "build/custom-host/test-reports",
            )

    def test_macos_desktop_paths_use_the_macos_build_layout(self):
        project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
        entry = next(
            item for item in project["execution"]["build_layout"]
            if item["host"] == "host.macos" and item["target"] == "target.native-macos-desktop"
        )
        entry["directories"] = [
            value.replace("macos/", "custom-macos/")
            for value in entry["directories"]
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project-test.json"
            path.write_text(json.dumps(project), encoding="utf-8")
            MODULE.configure_runtime(str(path))
        with mock.patch.object(MODULE.sys, "platform", "darwin"):
            self.assertEqual(
                MODULE.desktop_cargo_target(),
                MODULE.ROOT / "build/custom-macos/native/cargo",
            )
            self.assertEqual(
                MODULE.desktop_report_directory(),
                MODULE.ROOT / "build/custom-macos/test-reports",
            )

    def test_desktop_runtime_environment_only_overrides_xdg_on_linux(self):
        data = Path("/tmp/ciao-gui-e2e")
        original = {
            "PATH": "/usr/bin",
            "XDG_DATA_HOME": "/home/test/.local/share",
            "XDG_CONFIG_HOME": "/home/test/.config",
            "XDG_CACHE_HOME": "/home/test/.cache",
        }
        macos = MODULE.desktop_runtime_environment(data, original, "darwin")
        self.assertEqual(macos["XDG_DATA_HOME"], original["XDG_DATA_HOME"])
        self.assertEqual(macos["XDG_CONFIG_HOME"], original["XDG_CONFIG_HOME"])
        self.assertEqual(macos["XDG_CACHE_HOME"], original["XDG_CACHE_HOME"])
        self.assertEqual(macos["CIAO_GUI_TEST_DATA_DIR"], str(data / "todo-data"))

        linux = MODULE.desktop_runtime_environment(data, original, "linux")
        self.assertEqual(linux["XDG_DATA_HOME"], str(data / "data"))
        self.assertEqual(linux["XDG_CONFIG_HOME"], str(data / "config"))
        self.assertEqual(linux["XDG_CACHE_HOME"], str(data / "cache"))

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
