from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.common.project_config import (
    ProjectConfigError,
    load_project_config,
    load_vscode_extensions,
    resolve_project_config_path,
    resolve_build_layout_path,
)


class ProjectConfigLoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve() / "repo"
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

    def test_loads_vscode_extensions_recommendations(self):
        vscode_dir = self.root / ".vscode"
        vscode_dir.mkdir()
        (vscode_dir / "extensions.json").write_text(
            json.dumps({"recommendations": ["publisher.extension", "publisher.other"]}),
            encoding="utf-8",
        )
        self.assertEqual(
            load_vscode_extensions(self.root),
            ("publisher.extension", "publisher.other"),
        )

    def test_rejects_missing_vscode_extensions_file(self):
        with self.assertRaisesRegex(ProjectConfigError, "non trovata"):
            load_vscode_extensions(self.root)

    def test_rejects_duplicate_vscode_extension_recommendations(self):
        vscode_dir = self.root / ".vscode"
        vscode_dir.mkdir()
        (vscode_dir / "extensions.json").write_text(
            json.dumps({"recommendations": ["publisher.extension", "publisher.extension"]}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ProjectConfigError, "duplicati"):
            load_vscode_extensions(self.root)

    def test_rejects_invalid_vscode_extension_recommendations(self):
        vscode_dir = self.root / ".vscode"
        vscode_dir.mkdir()
        (vscode_dir / "extensions.json").write_text(
            json.dumps({"recommendations": ["publisher.extension", " "]}),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ProjectConfigError, "ID non vuoti"):
            load_vscode_extensions(self.root)

    def test_rejects_duplicate_json_keys(self):
        self.path.write_text(
            '{"schema_version":2,"schema_version":2,"execution":{}}',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ProjectConfigError, "Chiave JSON duplicata"):
            load_project_config(self.root)


    def test_resolves_build_layout_parent_from_host_and_target(self):
        self.document["execution"]["build_layout"] = [{
            "host": "host.linux",
            "target": "target.native-linux-desktop",
            "directories": [
                "linux/native/cargo/debug",
                "linux/native/cargo/release",
                "linux/native/logs/debug",
                "linux/native/logs/release",
            ],
        }]
        self.write(self.document)
        self.assertEqual(
            resolve_build_layout_path(
                self.root, self.document, "host.linux",
                "target.native-linux-desktop", "native/cargo",
            ),
            self.root / "build/linux/native/cargo",
        )

    def test_resolves_exact_build_layout_directory(self):
        self.document["execution"]["build_layout"] = [{
            "host": "host.linux",
            "target": "target.web-browser",
            "directories": ["linux/web/artifacts/dist"],
        }]
        self.write(self.document)
        self.assertEqual(
            resolve_build_layout_path(
                self.root, self.document, "host.linux",
                "target.web-browser", "web/artifacts/dist",
            ),
            self.root / "build/linux/web/artifacts/dist",
        )

    def test_rejects_missing_or_ambiguous_host_target_entry(self):
        with self.assertRaisesRegex(ProjectConfigError, "trovate 0"):
            resolve_build_layout_path(
                self.root, self.document, "host.linux",
                "target.native-linux-desktop", "native/cargo",
            )
        self.document["execution"]["build_layout"] = [
            {"host": "host.linux", "target": "target.native-linux-desktop",
             "directories": ["linux/native/cargo/debug"]},
            {"host": "host.linux", "target": "target.native-linux-desktop",
             "directories": ["linux/native/cargo/release"]},
        ]
        with self.assertRaisesRegex(ProjectConfigError, "trovate 2"):
            resolve_build_layout_path(
                self.root, self.document, "host.linux",
                "target.native-linux-desktop", "native/cargo",
            )

    def test_rejects_undeclared_or_unsafe_build_paths(self):
        self.document["execution"]["build_layout"] = [{
            "host": "host.linux",
            "target": "target.native-linux-desktop",
            "directories": ["linux/native/cargo/debug"],
        }]
        with self.assertRaisesRegex(ProjectConfigError, "nessuna corrispondenza"):
            resolve_build_layout_path(
                self.root, self.document, "host.linux",
                "target.native-linux-desktop", "native/logs",
            )
        for path in ("../outside", "/absolute/path", "native/../outside"):
            with self.subTest(path=path):
                with self.assertRaisesRegex(ProjectConfigError, "non sicuro"):
                    resolve_build_layout_path(
                        self.root, self.document, "host.linux",
                        "target.native-linux-desktop", path,
                    )


if __name__ == "__main__":
    unittest.main()
