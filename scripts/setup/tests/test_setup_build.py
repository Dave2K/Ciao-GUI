from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "setup-build.py"
SPEC = importlib.util.spec_from_file_location("setup_build", MODULE_PATH)
assert SPEC and SPEC.loader
setup_build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup_build)


class SetupBuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "Ciao-GUI"
        (self.root / "scripts/setup").mkdir(parents=True)
        (self.root / "Cargo.toml").write_text("[workspace]\n")
        (self.root / "Cargo.lock").write_text("version = 4\n")
        self.script = self.root / "scripts/setup/setup-build.py"
        self.script.touch()
        document = json.loads((setup_build.REPOSITORY_ROOT / "project.json").read_text(encoding="utf-8"))
        (self.root / "project.json").write_text(json.dumps(document), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def _git_ok(self):
        result = type("Result", (), {
            "returncode": 0,
            "stdout": str(self.root) + "\n",
            "stderr": "",
        })()
        return patch.object(setup_build.subprocess, "run", return_value=result)

    def test_repository_root_is_derived_from_script(self):
        with patch.object(setup_build.shutil, "which", return_value="/usr/bin/git"), self._git_ok():
            self.assertEqual(setup_build.repository_root(self.script), self.root)

    def test_rejects_unexpected_repository_name(self):
        wrong = Path(self.temp.name) / "wrong/scripts/setup/tool.py"
        wrong.parent.mkdir(parents=True)
        wrong.touch()
        with self.assertRaisesRegex(setup_build.SetupBuildError, "Root repository inattesa"):
            setup_build.repository_root(wrong)

    def test_requires_cargo_manifests(self):
        (self.root / "Cargo.lock").unlink()
        with self.assertRaisesRegex(setup_build.SetupBuildError, "Cargo.toml o Cargo.lock"):
            setup_build.repository_root(self.script)

    def test_requires_git(self):
        with patch.object(setup_build.shutil, "which", return_value=None):
            with self.assertRaisesRegex(setup_build.SetupBuildError, "Git non è installato"):
                setup_build.repository_root(self.script)

    def test_rejects_non_git_root(self):
        result = type("Result", (), {"returncode": 128, "stdout": "", "stderr": "fatal"})()
        with patch.object(setup_build.shutil, "which", return_value="git"), patch.object(setup_build.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(setup_build.SetupBuildError, "non appartiene"):
                setup_build.repository_root(self.script)

    def test_rejects_git_root_different_from_script_root(self):
        other = Path(self.temp.name) / "Other"
        other.mkdir()
        result = type("Result", (), {"returncode": 0, "stdout": str(other), "stderr": ""})()
        with patch.object(setup_build.shutil, "which", return_value="git"), patch.object(setup_build.subprocess, "run", return_value=result):
            with self.assertRaisesRegex(setup_build.SetupBuildError, "non coincide"):
                setup_build.repository_root(self.script)

    def test_creates_only_current_host_directories(self):
        document = json.loads((self.root / "project.json").read_text(encoding="utf-8"))
        directories = setup_build.configured_directories(document, "host.kubuntu")
        other_directories = [
            relative
            for entry in document["execution"]["build_layout"]
            if entry["host"] != "host.kubuntu"
            for relative in entry["directories"]
            if relative not in directories
        ]
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            result = setup_build.prepare(self.script)
        self.assertEqual(result, self.root)
        for relative in directories:
            self.assertTrue((self.root / "build" / relative).is_dir(), relative)
        for relative in other_directories:
            self.assertFalse((self.root / "build" / relative).exists(), relative)

    def test_configured_directories_select_only_requested_host(self):
        document = {
            "execution": {
                "build_layout": [
                    {"host": "host.kubuntu", "target": "target.native-linux-desktop", "directories": ["linux/native"]},
                    {"host": "host.windows", "target": "target.native-windows-desktop", "directories": ["windows/native"]},
                    {"host": "host.macos", "target": "target.native-macos-desktop", "directories": ["macos/native", "ios/native"]},
                ]
            }
        }
        self.assertEqual(setup_build.configured_directories(document, "host.kubuntu"), ("linux/native",))
        self.assertEqual(setup_build.configured_directories(document, "host.windows"), ("windows/native",))
        self.assertEqual(setup_build.configured_directories(document, "host.macos"), ("macos/native", "ios/native"))

    def test_host_id_for_platform(self):
        self.assertEqual(setup_build.host_id_for_platform("Linux"), "host.kubuntu")
        self.assertEqual(setup_build.host_id_for_platform("Windows"), "host.windows")
        self.assertEqual(setup_build.host_id_for_platform("Darwin"), "host.macos")
        with self.assertRaisesRegex(setup_build.SetupBuildError, "Sistema non supportato"):
            setup_build.host_id_for_platform("FreeBSD")

    def test_is_idempotent_and_preserves_existing_file(self):
        keep = self.root / "build/linux/native/cache/keep.txt"
        keep.parent.mkdir(parents=True)
        keep.write_text("preserve")
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            setup_build.prepare(self.script)
            setup_build.prepare(self.script)
        self.assertEqual(keep.read_text(), "preserve")

    def test_rejects_build_file(self):
        (self.root / "build").write_text("not a directory")
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            with self.assertRaisesRegex(setup_build.SetupBuildError, "build esiste ma non è una directory"):
                setup_build.prepare(self.script)

    def test_rejects_build_symlink(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (self.root / "build").symlink_to(outside, target_is_directory=True)
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            with self.assertRaisesRegex(setup_build.SetupBuildError, "collegamento simbolico"):
                setup_build.prepare(self.script)

    def test_rejects_nested_symlink(self):
        build = self.root / "build"
        build.mkdir()
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (build / "linux").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(setup_build.SetupBuildError, "Collegamento simbolico"):
            setup_build.ensure_directory(build, "linux/native/cargo")

    def test_rejects_file_in_directory_path(self):
        build = self.root / "build"
        build.mkdir()
        (build / "linux").write_text("file")
        with self.assertRaisesRegex(setup_build.SetupBuildError, "non è una directory"):
            setup_build.ensure_directory(build, "linux/native")

    def test_rejects_path_traversal_without_creating_partial_layout(self):
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            with self.assertRaisesRegex(setup_build.SetupBuildError, "Percorso relativo non valido"):
                setup_build.prepare(self.script, ["valid/first", "../outside"])
        self.assertFalse((self.root / "build").exists())

    def test_rejects_windows_absolute_path_on_linux(self):
        with self.assertRaisesRegex(setup_build.SetupBuildError, "Percorso relativo non valido"):
            setup_build.configured_directories({"execution": {"build_layout": [{"host": "host.kubuntu", "directories": ["C:/outside"]}]}}, "host.kubuntu")


    def test_reads_alternate_project_config_with_c(self):
        document = json.loads((self.root / "project.json").read_text(encoding="utf-8"))
        document["execution"]["build_layout"] = [{
            "host": "host.kubuntu",
            "target": "target.native-linux-desktop",
            "directories": ["custom/output"],
        }]
        alternate = self.root / "project-test.json"
        alternate.write_text(json.dumps(document), encoding="utf-8")
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            setup_build.prepare(self.script, config_path="project-test.json")
        self.assertTrue((self.root / "build/custom/output").is_dir())

    def test_rejects_missing_build_layout(self):
        document = {"schema_version": 2, "execution": {"build_layout": []}}
        with self.assertRaisesRegex(setup_build.SetupBuildError, "almeno una configurazione"):
            setup_build.configured_directories(document, "host.kubuntu")

    def test_rejects_unsupported_host(self):
        with patch.object(setup_build.platform, "system", return_value="FreeBSD"):
            with self.assertRaisesRegex(setup_build.SetupBuildError, "Sistema non supportato"):
                setup_build.prepare(self.script, [])


if __name__ == "__main__":
    unittest.main()
