from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

import importlib.util

SCRIPT = Path(__file__).resolve().parents[1] / "run-macOS.py"
spec = importlib.util.spec_from_file_location("run_macos_launcher", SCRIPT)
launcher = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(launcher)


class TestRunMacOS(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve() / "Ciao-GUI"
        self.root.mkdir()
        (self.root / "Cargo.lock").write_text("", encoding="utf-8")
        self.script = self.root / "scripts" / "run" / "run-macOS.py"
        self.script.parent.mkdir(parents=True)
        self.script.write_text("", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_repository_root(self):
        self.assertEqual(launcher.repository_root(self.script), self.root)

    def test_repository_root_rejects_wrong_name(self):
        other = Path(self.temp.name) / "wrong"
        other.mkdir()
        script = other / "scripts" / "run" / "launcher.py"
        script.parent.mkdir(parents=True)
        with self.assertRaises(launcher.RunMacOSError):
            launcher.repository_root(script)

    def test_release_is_default(self):
        self.assertEqual(launcher.select_profile(""), ("Release", "release"))

    def test_release_explicit(self):
        self.assertEqual(launcher.select_profile("1"), ("Release", "release"))

    def test_debug_profile(self):
        self.assertEqual(launcher.select_profile("2"), ("Debug", "debug"))

    def test_invalid_profile(self):
        with self.assertRaises(launcher.RunMacOSError):
            launcher.select_profile("3")

    def test_require_commands_reports_missing(self):
        with self.assertRaisesRegex(launcher.RunMacOSError, "sips"):
            launcher.require_commands(("cargo", "sips"), which=lambda name: "/bin/cargo" if name == "cargo" else None)

    def test_run_propagates_command_failure(self):
        runner = Mock(return_value=subprocess.CompletedProcess(["false"], 7))
        with self.assertRaisesRegex(launcher.RunMacOSError, "7"):
            launcher.run(["false"], runner=runner)

    def test_build_debug_paths_and_environment(self):
        def runner(args, **kwargs):
            target = Path(kwargs["env"]["CARGO_TARGET_DIR"])
            output = target / "debug" / "ciao-gui"
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text("binary", encoding="utf-8")
            output.chmod(0o755)
            return subprocess.CompletedProcess(args, 0)
        executable = launcher.build(self.root, "debug", runner=runner)
        self.assertEqual(executable, self.root / "build/macos/native/cargo/debug/ciao-gui")
        self.assertTrue(executable.is_file())

    def test_build_release_adds_release_flag(self):
        seen = {}
        def runner(args, **kwargs):
            seen["args"] = args
            target = Path(kwargs["env"]["CARGO_TARGET_DIR"])
            output = target / "release" / "ciao-gui"
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text("binary", encoding="utf-8")
            output.chmod(0o755)
            return subprocess.CompletedProcess(args, 0)
        launcher.build(self.root, "release", runner=runner)
        self.assertIn("--release", seen["args"])

    def test_build_requires_lockfile(self):
        (self.root / "Cargo.lock").unlink()
        with self.assertRaisesRegex(launcher.RunMacOSError, "Cargo.lock"):
            launcher.build(self.root, "debug", runner=Mock())

    def test_build_rejects_missing_executable(self):
        with self.assertRaisesRegex(launcher.RunMacOSError, "Eseguibile"):
            launcher.build(self.root, "debug", runner=lambda *a, **k: subprocess.CompletedProcess(a, 0))

    def test_plist_contains_bundle_identity(self):
        plist = launcher.bundle_info_plist()
        self.assertIn("com.dave2k.ciaogui", plist)
        self.assertIn("Ciao-GUI.icns", plist)
        self.assertIn("APPL", plist)

    def test_create_bundle_builds_icon_and_metadata(self):
        icon_source = self.root / "icon.png"
        icon_source.write_bytes(b"source")
        executable = self.root / "ciao-gui"
        executable.write_bytes(b"binary")
        executable.chmod(0o755)
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            if args[0] == "iconutil":
                Path(args[args.index("-o") + 1]).write_bytes(b"icns")
            if args[0] == "file":
                target = args[-1]
                output = "Mac OS X icon" if target.endswith(".icns") else "Mach-O 64-bit executable"
                return subprocess.CompletedProcess(args, 0, stdout=output)
            return subprocess.CompletedProcess(args, 0, stdout="")
        bundle = launcher.create_bundle(self.root, executable, icon_source, runner=runner)
        self.assertTrue((bundle / "Contents/MacOS/ciao-gui").is_file())
        self.assertTrue((bundle / "Contents/Resources/Ciao-GUI.icns").is_file())
        self.assertTrue((bundle / "Contents/Info.plist").is_file())
        self.assertEqual((bundle / "Contents/PkgInfo").read_bytes(), b"APPL????")
        self.assertEqual(sum(call[0] == "sips" for call in calls), 10)

    def test_create_bundle_requires_icon_source(self):
        with self.assertRaisesRegex(launcher.RunMacOSError, "Icona"):
            launcher.create_bundle(self.root, self.root / "binary", self.root / "missing.png", runner=Mock())

    def test_create_bundle_rejects_invalid_icon_output(self):
        icon_source = self.root / "icon.png"
        icon_source.write_bytes(b"source")
        executable = self.root / "ciao-gui"
        executable.write_bytes(b"binary")
        executable.chmod(0o755)
        def runner(args, **kwargs):
            if args[0] == "iconutil":
                Path(args[args.index("-o") + 1]).write_bytes(b"not-empty")
            if args[0] == "file":
                return subprocess.CompletedProcess(args, 0, stdout="ordinary data")
            return subprocess.CompletedProcess(args, 0)
        with self.assertRaisesRegex(launcher.RunMacOSError, "icona macOS"):
            launcher.create_bundle(self.root, executable, icon_source, runner=runner)

    def test_register_bundle_uses_available_lsregister(self):
        runner = Mock(return_value=subprocess.CompletedProcess(["lsregister"], 0))
        launcher.register_bundle(Path("/tmp/Ciao-GUI.app"), runner=runner,
                                 exists=lambda _: True, executable=lambda *_: True)
        runner.assert_called_once()

    def test_register_bundle_warns_when_missing(self):
        with patch("builtins.print") as output:
            launcher.register_bundle(Path("/tmp/Ciao-GUI.app"), runner=Mock(),
                                     exists=lambda _: False, executable=lambda *_: False)
        output.assert_called_once()
        self.assertIn("lsregister non trovato", output.call_args.args[0])

    def test_register_bundle_warns_on_failure(self):
        runner = Mock(return_value=subprocess.CompletedProcess(["lsregister"], 2))
        with patch("builtins.print") as output:
            launcher.register_bundle(Path("/tmp/Ciao-GUI.app"), runner=runner,
                                     exists=lambda _: True, executable=lambda *_: True)
        output.assert_called_once()
        self.assertIn("non riuscita", output.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
