from __future__ import annotations

import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "test" / "validate-vscode-tasks.py"
SPEC = importlib.util.spec_from_file_location("validate_vscode_tasks", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class VscodeTaskValidationTests(unittest.TestCase):
    def test_repository_task_and_workspace_files_are_valid(self) -> None:
        self.assertEqual(module.validate_repository(ROOT), [])

    def test_shared_and_linux_workspace_labels_are_compact(self) -> None:
        shared = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))["tasks"]
        workspace = json.loads((ROOT / "Ciao-GUI.Linux.code-workspace").read_text(encoding="utf-8"))["tasks"]["tasks"]
        self.assertTrue(all(".vscode/tasks.json" not in task["label"] for task in shared))
        self.assertTrue(all(not task["label"].startswith("[") for task in shared))
        self.assertTrue(all(bool(re.match(r"^\d{2} \[WS\] ", task["label"])) for task in workspace))

    def test_all_tests_task_runs_vscode_task_validation(self) -> None:
        tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))["tasks"]
        by_label = {task["label"]: task for task in tasks}
        aggregate = by_label["10 TEST - Esegue tutti i test"]
        validation = by_label["09 TEST - Runner e configurazione VS Code"]

        self.assertIn(validation["label"], aggregate["dependsOn"])
        self.assertEqual(validation["args"][-2:], ["--step", "test-runner"])

    def test_all_tests_task_includes_android_targets_after_web(self) -> None:
        tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))["tasks"]
        by_label = {task["label"]: task for task in tasks}
        aggregate = by_label["10 TEST - Esegue tutti i test"]
        android = by_label["16 TEST - Android (Linux)"]
        android_tools = by_label["17 TEST - Android tools (Linux)"]

        self.assertEqual(
            aggregate["dependsOn"][-2:],
            [android["label"], android_tools["label"]],
        )
        self.assertEqual(android["args"][-2:], ["--target", "android"])
        self.assertEqual(android_tools["args"][-2:], ["--target", "android-tools"])
        self.assertEqual(android["linux"]["presentation"]["panel"], "shared")
        self.assertIs(android["linux"]["presentation"]["clear"], False)
        self.assertEqual(android_tools["linux"]["presentation"]["panel"], "shared")
        self.assertIs(android_tools["linux"]["presentation"]["clear"], False)
        self.assertEqual(android["linux"]["presentation"]["reveal"], "always")
        self.assertIs(android["linux"]["presentation"]["focus"], True)
        self.assertEqual(android_tools["linux"]["presentation"]["reveal"], "always")
        self.assertIs(android_tools["linux"]["presentation"]["focus"], True)
        self.assertIs(android["linux"]["presentation"]["close"], False)
        self.assertIs(android_tools["linux"]["presentation"]["close"], False)

    def test_linux_aggregate_test_dependencies_share_terminal_without_clearing_it(self) -> None:
        tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))["tasks"]
        by_label = {task["label"]: task for task in tasks}
        aggregate = by_label["10 TEST - Esegue tutti i test"]

        self.assertEqual(aggregate["dependsOrder"], "sequence")
        for dependency in aggregate["dependsOn"]:
            presentation = by_label[dependency]["linux"]["presentation"]
            self.assertEqual(presentation["panel"], "shared", dependency)
            self.assertIs(presentation["clear"], False, dependency)

    def test_invalid_platform_presentation_value_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "invalid-linux-presentation",
                "linux": {"presentation": {"panel": "unknown", "close": "false"}},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any(
            ".linux: presentation.panel non valido" in error for error in errors
        ))
        self.assertTrue(any(
            ".linux: presentation.close deve essere booleano" in error for error in errors
        ))
    def test_macos_web_debug_and_release_tasks_use_shared_python_launcher(self) -> None:
        tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))["tasks"]
        by_label = {task["label"]: task for task in tasks}
        cases = {
            "03 RUN - Web Debug": "--debug",
            "04 RUN - Web Release": "--release",
        }

        for label, profile in cases.items():
            task = by_label[label]
            self.assertEqual(task["osx"]["command"], "python3")
            self.assertEqual(task["osx"]["args"], ["scripts/run/run-webOS.py", profile])
            self.assertEqual(task["osx"]["options"]["cwd"], "${workspaceFolder}")
            self.assertNotIn("run-webOS-macos.sh", task["osx"]["args"])
            self.assertNotIn("with-modern-bash.sh", task["osx"]["args"])


    def test_linux_android_debug_task_uses_run_debug_scenario(self) -> None:
        workspace_path = ROOT / "Ciao-GUI.Linux.code-workspace"
        workspace = json.loads(workspace_path.read_text(encoding="utf-8"))
        task = next(
            item for item in workspace["tasks"]["tasks"]
            if item["label"] == "05 [WS] RUN - Android Debug (Linux)"
        )

        self.assertEqual(task["args"][-2:], ["--scenario", "run_debug"])

    def test_linux_android_release_task_uses_run_release_scenario(self) -> None:
        workspace_path = ROOT / "Ciao-GUI.Linux.code-workspace"
        workspace = json.loads(workspace_path.read_text(encoding="utf-8"))
        task = next(
            item for item in workspace["tasks"]["tasks"]
            if item["label"] == "06 [WS] RUN - Android Release (Linux)"
        )

        self.assertEqual(task["args"][-2:], ["--scenario", "run_release"])

    def test_repository_rejects_shared_task_source_path_in_label(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vscode = root / ".vscode"
            vscode.mkdir()
            (vscode / "tasks.json").write_text(
                json.dumps({
                    "version": "2.0.0",
                    "tasks": [{
                        "label": "[.vscode/tasks.json] wrong",
                        "type": "process",
                        "command": "python",
                    }],
                }),
                encoding="utf-8",
            )
            (root / "test.code-workspace").write_text(
                json.dumps({
                    "folders": [{"path": "."}],
                    "tasks": {
                        "version": "2.0.0",
                        "tasks": [{"label": "01 [WS] valid"}],
                    },
                }),
                encoding="utf-8",
            )
            errors = module.validate_repository(root)
        self.assertTrue(any("non deve mostrare il percorso" in error for error in errors))

    def test_duplicate_task_labels_are_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [
                {"label": "duplicate", "type": "process", "command": "python"},
                {"label": "duplicate", "type": "process", "command": "python"},
            ],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("label duplicata" in error for error in errors))

    def test_missing_dependency_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "aggregate", "dependsOn": ["missing"]}],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("non presente" in error for error in errors))

    def test_task_without_command_or_dependencies_is_schema_valid(self) -> None:
        document = {"version": "2.0.0", "tasks": [{"label": "label-only"}]}
        self.assertEqual(module.validate_task_document(document, "tasks.json", ROOT), [])

    def test_missing_script_reference_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "broken",
                "type": "process",
                "command": "python3",
                "args": ["scripts/not-present.py"],
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("script referenziato inesistente" in error for error in errors))

    def test_duplicate_json_keys_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text('{"tasks": [], "tasks": []}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "chiave JSON duplicata"):
                module.load_json(path)

    def test_invalid_platform_override_args_are_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "broken-platform",
                "type": "process",
                "command": "python",
                "windows": {"args": "not-an-array"},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any(".windows: args" in error for error in errors))

    def test_invalid_task_type_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "broken-type", "type": "invalid", "command": "python"}],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("type deve essere" in error for error in errors))

    def test_platform_specific_missing_script_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "broken-platform-script",
                "type": "process",
                "command": "python",
                "linux": {"args": ["scripts/not-present-on-linux.py"]},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("script referenziato inesistente" in error for error in errors))

    def test_script_reference_cannot_escape_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)
            root = temporary_root / "repository"
            (root / "scripts").mkdir(parents=True)
            (temporary_root / "outside.py").write_text("# outside\n", encoding="utf-8")
            document = {
                "version": "2.0.0",
                "tasks": [{
                    "label": "escape",
                    "type": "process",
                    "command": "python",
                    "args": ["scripts/../../outside.py"],
                }],
            }
            errors = module.validate_task_document(document, "tasks.json", root)
            self.assertTrue(any("esterno alla repository" in error for error in errors))

    def test_workspace_folder_must_exist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workspace = root / "test.code-workspace"
            workspace.write_text("{}", encoding="utf-8")
            document = {"folders": [{"path": "missing-folder"}]}
            errors = module.validate_workspace_document(
                document, "test.code-workspace", root, workspace_path=workspace
            )
            self.assertTrue(any("directory workspace non trovata" in error for error in errors))

    def test_duplicate_labels_across_task_files_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vscode = root / ".vscode"
            vscode.mkdir()
            (vscode / "tasks.json").write_text(
                '{"version":"2.0.0","tasks":[{"label":"same","type":"process","command":"python"}]}',
                encoding="utf-8",
            )
            (root / "test.code-workspace").write_text(
                '{"folders":[{"path":"."}],"tasks":{"version":"2.0.0","tasks":['
                '{"label":"same","type":"process","command":"python"}]}}',
                encoding="utf-8",
            )
            errors = module.validate_repository(root)
            self.assertTrue(any("duplicata tra task condivise" in error for error in errors))

    def test_cross_file_task_dependency_resolves(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vscode = root / ".vscode"
            vscode.mkdir()
            (vscode / "tasks.json").write_text(
                '{"version":"2.0.0","tasks":[{"label":"shared","type":"process","command":"python"}]}',
                encoding="utf-8",
            )
            (root / "test.code-workspace").write_text(
                '{"folders":[{"path":"."}],"tasks":{"version":"2.0.0","tasks":['
                '{"label":"[test.code-workspace] aggregate","dependsOn":"shared"}]}}',
                encoding="utf-8",
            )
            self.assertEqual(module.validate_repository(root), [])

    def test_empty_dependency_list_is_accepted_by_task_schema(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "empty-dependencies", "dependsOn": []}],
        }
        self.assertEqual(module.validate_task_document(document, "tasks.json", ROOT), [])

    def test_platform_command_can_define_task_without_base_command(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "platform-command",
                "type": "process",
                "windows": {"command": "python"},
            }],
        }
        self.assertEqual(module.validate_task_document(document, "tasks.json", ROOT), [])

    def test_task_type_is_optional_when_command_exists(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "no-type", "command": "python"}],
        }
        self.assertEqual(module.validate_task_document(document, "tasks.json", ROOT), [])

    def test_invalid_platform_task_type_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "invalid-platform-type",
                "command": "python",
                "windows": {"type": "invalid"},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any(".windows: type deve essere" in error for error in errors))

    def test_invalid_options_environment_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "invalid-env",
                "command": "python",
                "options": {"env": {"VALID": 1}},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("options.env" in error for error in errors))

    def test_invalid_presentation_value_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "invalid-presentation",
                "presentation": {"panel": "unknown"},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("presentation.panel" in error for error in errors))

    def test_invalid_run_options_value_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{
                "label": "invalid-run-options",
                "runOptions": {"runOn": "startup"},
            }],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("runOptions.runOn" in error for error in errors))

    def test_invalid_group_value_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "invalid-group", "group": "deploy"}],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("group deve essere" in error for error in errors))

    def test_invalid_problem_matcher_value_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "invalid-matcher", "problemMatcher": 42}],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("problemMatcher" in error for error in errors))

    def test_invalid_boolean_task_metadata_is_rejected(self) -> None:
        document = {
            "version": "2.0.0",
            "tasks": [{"label": "invalid-boolean", "hide": "yes"}],
        }
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("hide deve essere booleano" in error for error in errors))

    def test_script_reference_with_parent_prefix_cannot_escape_repository(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            temporary_root = Path(directory)
            root = temporary_root / "repository"
            (root / "scripts").mkdir(parents=True)
            (temporary_root / "outside.py").write_text("# outside\n", encoding="utf-8")
            document = {
                "version": "2.0.0",
                "tasks": [{
                    "label": "parent-escape",
                    "command": "python",
                    "args": ["../scripts/../../outside.py"],
                }],
            }
            errors = module.validate_task_document(document, "tasks.json", root)
            self.assertTrue(any("esterno alla repository" in error for error in errors))

    def test_same_label_in_separate_host_workspaces_is_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vscode = root / ".vscode"
            vscode.mkdir()
            (vscode / "tasks.json").write_text(
                '{"version":"2.0.0","tasks":[{"label":"shared","command":"python"}]}',
                encoding="utf-8",
            )
            for name in ("Linux", "Windows"):
                (root / f"Ciao-GUI.{name}.code-workspace").write_text(
                    json.dumps({"folders": [{"path": "."}], "tasks": {"version": "2.0.0", "tasks": [{"label": f"[Ciao-GUI.{name}.code-workspace] host-task", "dependsOn": "shared"}]}}),
                    encoding="utf-8",
                )
            self.assertEqual(module.validate_repository(root), [])

    def test_workspace_cannot_depend_on_another_host_workspace_task(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vscode = root / ".vscode"
            vscode.mkdir()
            (vscode / "tasks.json").write_text(
                '{"version":"2.0.0","tasks":[]}', encoding="utf-8"
            )
            (root / "Ciao-GUI.Linux.code-workspace").write_text(
                '{"folders":[{"path":"."}],"tasks":{"version":"2.0.0","tasks":['
                '{"label":"android-task","dependsOn":"windows-task"}]}}',
                encoding="utf-8",
            )
            (root / "Ciao-GUI.Windows.code-workspace").write_text(
                '{"folders":[{"path":"."}],"tasks":{"version":"2.0.0","tasks":['
                '{"label":"windows-task","command":"python"}]}}',
                encoding="utf-8",
            )
            errors = module.validate_repository(root)
            self.assertTrue(any("windows-task" in error and "non presente" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
