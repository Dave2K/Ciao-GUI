from __future__ import annotations

import importlib.util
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

    def test_creates_all_expected_directories(self):
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            result = setup_build.prepare(self.script)
        self.assertEqual(result, self.root)
        self.assertEqual(len(setup_build.DIRECTORIES), 70)
        for relative in setup_build.DIRECTORIES:
            self.assertTrue((self.root / "build" / relative).is_dir(), relative)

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

    def test_rejects_path_traversal(self):
        with patch.object(setup_build.platform, "system", return_value="Linux"), patch.object(setup_build.shutil, "which", return_value="git"), self._git_ok():
            with self.assertRaisesRegex(setup_build.SetupBuildError, "Percorso relativo non valido"):
                setup_build.prepare(self.script, ["../outside"])

    def test_rejects_unsupported_host(self):
        with patch.object(setup_build.platform, "system", return_value="FreeBSD"):
            with self.assertRaisesRegex(setup_build.SetupBuildError, "Sistema non supportato"):
                setup_build.prepare(self.script, [])


if __name__ == "__main__":
    unittest.main()
