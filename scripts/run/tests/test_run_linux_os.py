from __future__ import annotations
import importlib.util
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "run-linuxOS.py"
spec = importlib.util.spec_from_file_location("run_linux_os", MODULE_PATH)
assert spec and spec.loader
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunLinuxOSTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.env_patch = patch.dict(os.environ, {"HOME": self.temp.name})
        self.env_patch.start()
        self.repo = Path(self.temp.name) / "Ciao-GUI"
        self.script = self.repo / "scripts/run/run-linuxOS.py"
        self.script.parent.mkdir(parents=True)
        (self.repo / "build/linux/native/cargo").mkdir(parents=True)
        (self.repo / "scripts/build").mkdir(parents=True)
        (self.repo / "scripts/build/linux-native-cargo.py").touch()
        (self.repo / "Cargo.lock").touch()
        project = {
            "schema_version": 2,
            "execution": {
                "build_layout": [{
                    "host": "host.kubuntu",
                    "target": "target.native-linux-desktop",
                    "directories": [
                        "linux/native/cargo/debug",
                        "linux/native/cargo/release",
                        "linux/native/logs/debug",
                        "linux/native/logs/release",
                    ],
                }]
            },
        }
        (self.repo / "project.json").write_text(json.dumps(project), encoding="utf-8")
        self.icon = self.repo / "sources/assets/branding/Robot italiano sorridente in primo piano ritagliato.png"
        self.icon.parent.mkdir(parents=True)
        self.icon.touch()

    def tearDown(self):
        self.env_patch.stop()
        self.temp.cleanup()

    def test_release_default_and_debug_selection(self):
        self.assertEqual(runner.resolve_profile(input_fn=lambda: ""), ("release", "Release", ["--release"]))
        self.assertEqual(runner.resolve_profile(input_fn=lambda: "2"), ("debug", "Debug", []))

    def test_invalid_profile_and_eof(self):
        with self.assertRaises(runner.RunnerError):
            runner.resolve_profile(input_fn=lambda: "3")
        def eof():
            raise EOFError
        with self.assertRaisesRegex(runner.RunnerError, "Input terminato"):
            runner.resolve_profile(input_fn=eof)

    def test_repository_root(self):
        self.assertEqual(runner.resolve_repository(self.script), self.repo)

    def test_rejects_wrong_repository_name(self):
        path = Path(self.temp.name) / "wrong/scripts/run/a.py"
        path.parent.mkdir(parents=True)
        path.touch()
        with self.assertRaisesRegex(runner.RunnerError, "Root repository inattesa"):
            runner.resolve_repository(path)

    def test_rejects_non_linux(self):
        with self.assertRaisesRegex(runner.RunnerError, "Linux"):
            runner.run(script_path=self.script, system_name="Darwin")

    def test_requires_build_directory(self):
        (self.repo / "build/linux/native/cargo").rmdir()
        with self.assertRaisesRegex(runner.RunnerError, "Directory build assente"):
            runner.run(script_path=self.script, input_fn=lambda: "1")

    def test_requires_python_cargo_helper(self):
        (self.repo / "scripts/build/linux-native-cargo.py").unlink()
        with self.assertRaisesRegex(runner.RunnerError, "Helper Cargo Python non trovato"):
            runner.run(script_path=self.script, input_fn=lambda: "1")

    def test_requires_cargo_lock(self):
        (self.repo / "Cargo.lock").unlink()
        with self.assertRaisesRegex(runner.RunnerError, "Cargo.lock"):
            runner.run(script_path=self.script, input_fn=lambda: "1")

    def test_requires_icon(self):
        self.icon.unlink()
        with self.assertRaisesRegex(runner.RunnerError, "Icona applicazione"):
            runner.run(script_path=self.script, input_fn=lambda: "1")

    def test_build_environment(self):
        env = runner.build_environment(self.repo, "debug")
        self.assertEqual(env["CARGO_TARGET_DIR"], str(self.repo / "build/linux/native/cargo"))
        self.assertEqual(env["CIAO_GUI_LOG_DIR"], str(self.repo / "build/linux/native/logs/debug"))

    def test_preserves_environment(self):
        with patch.dict(os.environ, {"CIAO_RUN_TEST": "yes"}):
            self.assertEqual(runner.build_environment(self.repo, "release")["CIAO_RUN_TEST"], "yes")

    def test_desktop_exec_escaping(self):
        self.assertEqual(runner.desktop_exec_arg('/a b/quo"te$\\x'), '"/a b/quo\\\"te\\$\\\\x"')

    def test_writes_desktop_entry_using_xdg_data_home(self):
        app = self.repo / "app"
        env = {"HOME": self.temp.name, "XDG_DATA_HOME": str(Path(self.temp.name) / "xdg data")}
        entry = runner.write_desktop_entry(app, self.icon, env)
        content = entry.read_text()
        self.assertEqual(entry, Path(env["XDG_DATA_HOME"]) / "applications/ciao-gui.desktop")
        self.assertIn(f'Exec="{app}"', content)
        self.assertIn(f"Icon={self.icon}", content)
        self.assertIn("StartupWMClass=ciao-gui", content)
        self.assertIn("Categories=Development;", content)
        self.assertNotIn("Categories=Utility;Development;", content)

    def test_relative_xdg_data_home_is_relative_to_repository(self):
        app = self.repo / "build/linux/native/cargo/debug/ciao-gui"
        app.parent.mkdir(parents=True)
        app.touch()
        def fake(command, **kwargs):
            return subprocess.CompletedProcess(command, 0)
        with patch.dict(os.environ, {"XDG_DATA_HOME": "relative/data"}), patch.object(runner.os, "access", return_value=True):
            status = runner.run(script_path=self.script, input_fn=lambda: "2", runner=fake, which=lambda _: None)
        self.assertEqual(status, 0)
        self.assertTrue((self.repo / "relative/data/applications/ciao-gui.desktop").is_file())


    def test_desktop_entry_passes_desktop_file_validate(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            entry = runner.write_desktop_entry(
                self.repo / "build" / "linux" / "native" / "cargo" / "debug" / "ciao-gui",
                self.icon,
                {"HOME": str(home)},
            )
            try:
                result = subprocess.run(
                    ["desktop-file-validate", str(entry)],
                    capture_output=True, text=True, check=False,
                )
            except FileNotFoundError:
                self.skipTest("desktop-file-validate non installato")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_desktop_entry_home_fallback(self):
        env = {"HOME": self.temp.name}
        entry = runner.write_desktop_entry(self.repo / "app", self.icon, env)
        self.assertEqual(entry, Path(self.temp.name) / ".local/share/applications/ciao-gui.desktop")

    def test_build_failure_stops_before_launch(self):
        calls = []
        def fake(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 17)
        with patch.object(runner.os, "access", return_value=True):
            status = runner.run(script_path=self.script, input_fn=lambda: "2", runner=fake, which=lambda _: None)
        self.assertEqual(status, 17)
        self.assertEqual(len(calls), 1)
        self.assertIn("--package", calls[0])

    def test_successful_build_validates_updates_cache_and_launches(self):
        app = self.repo / "build/linux/native/cargo/release/ciao-gui"
        app.parent.mkdir(parents=True)
        app.touch()
        calls = []
        def fake(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0)
        def which(name):
            return {"desktop-file-validate": "validate", "kbuildsycoca6": "cache6"}.get(name)
        with patch.object(runner.os, "access", return_value=True):
            status = runner.run(script_path=self.script, input_fn=lambda: "", runner=fake, which=which)
        self.assertEqual(status, 0)
        self.assertEqual(len(calls), 4)
        self.assertEqual(calls[0][0], runner.sys.executable)
        self.assertEqual(calls[0][1], str(self.repo / "scripts/build/linux-native-cargo.py"))
        self.assertEqual(calls[1][0], "validate")
        self.assertEqual(calls[2], ["cache6", "--noincremental"])
        self.assertEqual(calls[3], [str(app)])
        self.assertTrue((Path(self.temp.name) / ".local/share/applications/ciao-gui.desktop").is_file())

    def test_kde_cache_failure_is_nonfatal(self):
        app = self.repo / "build/linux/native/cargo/debug/ciao-gui"
        app.parent.mkdir(parents=True)
        app.touch()
        def fake(command, **kwargs):
            return subprocess.CompletedProcess(command, 9 if command[0] == "cache5" else 0)
        error = io.StringIO()
        with patch.object(runner.os, "access", return_value=True):
            status = runner.run(script_path=self.script, input_fn=lambda: "2", runner=fake,
                                which=lambda name: "cache5" if name == "kbuildsycoca5" else None,
                                stderr=error)
        self.assertEqual(status, 0)
        self.assertIn("AVVISO", error.getvalue())

    def test_validator_failure_is_fatal(self):
        app = self.repo / "build/linux/native/cargo/debug/ciao-gui"
        app.parent.mkdir(parents=True)
        app.touch()
        def fake(command, **kwargs):
            return subprocess.CompletedProcess(command, 4 if command[0] == "validate" else 0)
        with patch.object(runner.os, "access", return_value=True), self.assertRaisesRegex(runner.RunnerError, "desktop entry"):
            runner.run(script_path=self.script, input_fn=lambda: "2", runner=fake,
                       which=lambda name: "validate" if name == "desktop-file-validate" else None)

    def test_app_exit_code_propagates(self):
        app = self.repo / "build/linux/native/cargo/debug/ciao-gui"
        app.parent.mkdir(parents=True)
        app.touch()
        def fake(command, **kwargs):
            return subprocess.CompletedProcess(command, 31 if command[0] == str(app) else 0)
        with patch.object(runner.os, "access", return_value=True):
            status = runner.run(script_path=self.script, input_fn=lambda: "2", runner=fake, which=lambda _: None)
        self.assertEqual(status, 31)

    def test_command_start_error_is_reported(self):
        def fail(*args, **kwargs):
            raise FileNotFoundError("missing executable")
        with self.assertRaisesRegex(runner.RunnerError, "Impossibile avviare"):
            runner.run_command(["missing"], cwd=self.repo, env=os.environ.copy(), runner=fail)


if __name__ == "__main__":
    unittest.main()
