from __future__ import annotations

import importlib.util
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

    def test_task_without_command_or_dependencies_is_rejected(self) -> None:
        document = {"version": "2.0.0", "tasks": [{"label": "empty"}]}
        errors = module.validate_task_document(document, "tasks.json", ROOT)
        self.assertTrue(any("command oppure dependsOn" in error for error in errors))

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


if __name__ == "__main__":
    unittest.main()
