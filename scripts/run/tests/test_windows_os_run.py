from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

SCRIPT = Path(__file__).resolve().parents[1] / "windowsOS-run.py"
spec = importlib.util.spec_from_file_location("windows_os_run", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


class ChooseProfileTests(unittest.TestCase):
    def test_default_is_release(self):
        self.assertEqual(module.choose_profile(""), "Release")

    def test_release_number(self):
        self.assertEqual(module.choose_profile("1"), "Release")

    def test_debug_number(self):
        self.assertEqual(module.choose_profile("2"), "Debug")

    def test_invalid_choice_rejected(self):
        with self.assertRaises(ValueError):
            module.choose_profile("3")

    def test_prompt_used_when_profile_missing(self):
        self.assertEqual(module.choose_profile(None, lambda _: "2"), "Debug")


class CommandTests(unittest.TestCase):
    def test_release_command(self):
        self.assertEqual(module.build_command("Release"), ["cargo", "run", "--locked", "--release", "--package", "ciao-gui-native", "--bin", "ciao-gui"])

    def test_debug_command(self):
        self.assertEqual(module.build_command("Debug"), ["cargo", "run", "--locked", "--package", "ciao-gui-native", "--bin", "ciao-gui"])


class EnvironmentTests(unittest.TestCase):
    def make_root(self, root: Path):
        (root / "Cargo.lock").write_text("# lock\n", encoding="utf-8")
        (root / "build/windows/native/cargo").mkdir(parents=True)

    def test_release_environment_and_log_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            root.mkdir()
            self.make_root(root)
            env = module.prepare_environment(root, "Release", {"KEEP": "yes"})
            self.assertEqual(env["CARGO_TARGET_DIR"], str(root / "build/windows/native/cargo"))
            self.assertEqual(env["CIAO_GUI_LOG_DIR"], str(root / "build/windows/native/logs/release"))
            self.assertEqual(env["KEEP"], "yes")
            self.assertTrue((root / "build/windows/native/logs/release").is_dir())

    def test_debug_log_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            root.mkdir()
            self.make_root(root)
            env = module.prepare_environment(root, "Debug", {})
            self.assertTrue(env["CIAO_GUI_LOG_DIR"].endswith("logs/debug"))

    def test_missing_build_directory_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            root.mkdir()
            (root / "Cargo.lock").touch()
            with self.assertRaises(FileNotFoundError):
                module.prepare_environment(root, "Release", {})

    def test_missing_lockfile_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            (root / "build/windows/native/cargo").mkdir(parents=True)
            with self.assertRaisesRegex(FileNotFoundError, "Cargo.lock"):
                module.prepare_environment(root, "Release", {})


class RunTests(unittest.TestCase):
    def test_rejects_non_windows_host(self):
        with self.assertRaisesRegex(RuntimeError, "Windows"):
            module.run("Release", script_file=SCRIPT, environ={"OS": "Linux"})

    def test_invokes_cargo_and_propagates_exit_code(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            (root / "scripts/run").mkdir(parents=True)
            script = root / "scripts/run/windowsOS-run.py"
            script.touch()
            (root / "Cargo.lock").touch()
            (root / "build/windows/native/cargo").mkdir(parents=True)
            runner = Mock(return_value=Mock(returncode=17))
            result = module.run("Debug", script_file=script, environ={"OS": "Windows_NT"}, runner=runner)
            self.assertEqual(result, 17)
            args, kwargs = runner.call_args
            self.assertEqual(args[0], module.build_command("Debug"))
            self.assertEqual(kwargs["cwd"], root)
            self.assertEqual(kwargs["env"]["CARGO_TARGET_DIR"], str(root / "build/windows/native/cargo"))


if __name__ == "__main__":
    unittest.main()
