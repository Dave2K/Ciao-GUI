from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "test" / "test-web-e2e.py"
SPEC = importlib.util.spec_from_file_location("web_e2e_module", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class WebE2EProjectLayoutTests(unittest.TestCase):
    def write_project(self, root: Path, directories: list[str]) -> Path:
        project = {
            "schema_version": 2,
            "execution": {
                "build_layout": [
                    {
                        "host": "host.linux",
                        "target": "target.web-browser",
                        "directories": directories,
                    },
                    {
                        "host": "host.linux",
                        "target": "target.native-linux-desktop",
                        "directories": ["linux/test-reports"],
                    },
                ]
            },
        }
        path = root / "project-test.json"
        path.write_text(json.dumps(project), encoding="utf-8")
        return path

    def test_resolves_all_web_e2e_directories_from_selected_project(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            config = self.write_project(root, [
                "linux/web/cargo/debug",
                "linux/web/cargo/release",
                "linux/web/artifacts/e2e-dist",
                "linux/web/logs/e2e",
            ])
            with patch.object(module, "ROOT", root), patch.object(module, "HOST", "linux"):
                paths = module.web_e2e_paths(str(config))
        self.assertEqual(paths["cargo_target_dir"], root / "build/linux/web/cargo")
        self.assertEqual(paths["trunk_build_dist"], root / "build/linux/web/artifacts/e2e-dist")
        self.assertEqual(paths["log_dir"], root / "build/linux/web/logs/e2e")
        self.assertEqual(paths["report_dir"], root / "build/linux/test-reports")

    def test_resolves_all_web_e2e_directories_from_macos_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            project = {
                "schema_version": 2,
                "execution": {
                    "build_layout": [
                        {
                            "host": "host.macos",
                            "target": "target.native-macos-desktop",
                            "directories": ["macos/test-reports"],
                        },
                        {
                            "host": "host.macos",
                            "target": "target.web-browser",
                            "directories": [
                                "macos/web/cargo/debug",
                                "macos/web/cargo/release",
                                "macos/web/artifacts/e2e-dist",
                                "macos/web/logs/e2e",
                            ],
                        },
                    ]
                },
            }
            config = root / "project-test.json"
            config.write_text(json.dumps(project), encoding="utf-8")
            with patch.object(module, "ROOT", root), patch.object(module, "HOST", "macos"):
                paths = module.web_e2e_paths(str(config))
        self.assertEqual(paths["cargo_target_dir"], root / "build/macos/web/cargo")
        self.assertEqual(paths["trunk_build_dist"], root / "build/macos/web/artifacts/e2e-dist")
        self.assertEqual(paths["log_dir"], root / "build/macos/web/logs/e2e")
        self.assertEqual(paths["report_dir"], root / "build/macos/test-reports")

    def test_rejects_missing_web_e2e_artifact_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            config = self.write_project(root, [
                "linux/web/cargo/debug",
                "linux/web/cargo/release",
                "linux/web/artifacts/dist",
                "linux/web/logs/e2e",
            ])
            with patch.object(module, "ROOT", root), patch.object(module, "HOST", "linux"):
                with self.assertRaisesRegex(module.ProjectConfigError, "e2e-dist"):
                    module.web_e2e_paths(str(config))


if __name__ == "__main__":
    unittest.main()
