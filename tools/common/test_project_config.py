from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.common.project_config import (
    ProjectConfigError,
    load_project_config,
    resolve_project_config_path,
)


class ProjectConfigLoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "repo"
        self.root.mkdir()
        self.document = {
            "schema_version": 2,
            "execution": {
                "build_layout": [],
                "host_targets": [],
                "features": [],
                "operations": [],
                "toolchains": [],
                "environment": {"platform": {}},
            },
        }
        self.path = self.root / "project.json"
        self.write(self.document)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, document):
        self.path.write_text(json.dumps(document), encoding="utf-8")

    def test_default_path_is_repository_root_not_cwd(self):
        self.assertEqual(resolve_project_config_path(self.root), self.path)

    def test_relative_path_is_resolved_from_repository_root(self):
        alternate = self.root / "fixtures" / "project-test.json"
        alternate.parent.mkdir()
        alternate.write_text(json.dumps(self.document), encoding="utf-8")
        self.assertEqual(
            resolve_project_config_path(self.root, "fixtures/project-test.json"),
            alternate,
        )

    def test_absolute_path_is_preserved(self):
        self.assertEqual(resolve_project_config_path(self.root, self.path), self.path)

    def test_loads_project_v2(self):
        self.assertEqual(load_project_config(self.root), self.document)

    def test_rejects_missing_file(self):
        with self.assertRaisesRegex(ProjectConfigError, "non trovata"):
            load_project_config(self.root, "missing.json")

    def test_rejects_non_object_root(self):
        self.path.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(ProjectConfigError, "radice"):
            load_project_config(self.root)

    def test_rejects_wrong_schema_version(self):
        self.document["schema_version"] = 1
        self.write(self.document)
        with self.assertRaisesRegex(ProjectConfigError, "Versione configurazione"):
            load_project_config(self.root)

    def test_rejects_duplicate_json_keys(self):
        self.path.write_text(
            '{"schema_version":2,"schema_version":2,"execution":{}}',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ProjectConfigError, "Chiave JSON duplicata"):
            load_project_config(self.root)


if __name__ == "__main__":
    unittest.main()
