from __future__ import annotations

import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "linux-native-cargo.py"
SPEC = importlib.util.spec_from_file_location("linux_native_cargo", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(helper)


class LinuxNativeCargoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve() / "Ciao-GUI"
        (self.root / "scripts/build").mkdir(parents=True)
        self.script = self.root / "scripts/build/linux-native-cargo.py"
        project = {
            "schema_version": 2,
            "execution": {
                "build_layout": [{
                    "host": "host.linux",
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
        (self.root / "project.json").write_text(json.dumps(project), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _run_mocked(self, *, cargo_returncode: int = 0, tee_returncode: int = 0) -> tuple[int, bytes, Path]:
        log_dir = self.root / "custom-logs"
        env = {"PATH": os.environ.get("PATH", ""), "CIAO_GUI_LOG_DIR": str(log_dir)}
        terminal = io.BytesIO()
        cargo_process = SimpleNamespace(stdout=io.BytesIO(b"compiling crate\n"), wait=lambda: cargo_returncode)
        tee_process = SimpleNamespace(wait=lambda: tee_returncode)
        popen_calls = 0

        def fake_popen(command, **kwargs):
            nonlocal popen_calls
            popen_calls += 1
            if popen_calls == 1:
                self.assertEqual(command[0], "/usr/bin/cargo")
                return cargo_process
            self.assertEqual(command[0], "/usr/bin/tee")
            data = kwargs["stdin"].read()
            if tee_returncode == 0:
                with Path(command[2]).open("ab") as stream:
                    stream.write(data)
                terminal.write(data)
            return tee_process

        def fake_run(command, *, input, stdout, check):
            self.assertEqual(command[0], "/usr/bin/tee")
            self.assertFalse(check)
            if tee_returncode == 0:
                with Path(command[2]).open("ab") as stream:
                    stream.write(input)
                stdout.write(input)
            return SimpleNamespace(returncode=tee_returncode)

        with patch.object(helper.sys, "platform", "linux"), \
             patch.object(helper.shutil, "which", side_effect=lambda name, path=None: f"/usr/bin/{name}"), \
             patch.object(helper.subprocess, "Popen", side_effect=fake_popen), \
             patch.object(helper.subprocess, "run", side_effect=fake_run), \
             patch.object(helper.sys, "stdout") as stdout:
            stdout.buffer = terminal
            result = helper.run(["build", "--locked"], script_path=self.script, env=env)
        return result, terminal.getvalue(), log_dir / "cargo-build.log"

    def test_repository_root_from_script(self) -> None:
        self.assertEqual(helper.repository_root(self.script), self.root)

    def test_rejects_wrong_repository_name(self) -> None:
        path = Path(self.temp.name) / "wrong/scripts/build/tool.py"
        path.parent.mkdir(parents=True)
        path.touch()
        with self.assertRaisesRegex(helper.CargoHelperError, "Root repository inattesa"):
            helper.repository_root(path)

    def test_profile_defaults_debug(self) -> None:
        self.assertEqual(helper.profile_directory(["build"]), "debug")

    def test_profile_release_when_flag_present(self) -> None:
        self.assertEqual(helper.profile_directory(["build", "--release"]), "release")

    def test_shell_status_converts_signal_returncode(self) -> None:
        self.assertEqual(helper.shell_status(-15), 143)
        self.assertEqual(helper.shell_status(17), 17)

    def test_requires_cargo_arguments(self) -> None:
        with patch.object(helper.sys, "platform", "linux"):
            with self.assertRaisesRegex(helper.CargoHelperError, "Specificare il comando Cargo"):
                helper.run([], script_path=self.script, env={})

    def test_rejects_non_linux(self) -> None:
        with patch.object(helper.sys, "platform", "darwin"):
            with self.assertRaisesRegex(helper.CargoHelperError, "riservato a Linux"):
                helper.run(["build"], script_path=self.script, env={})

    def test_cargo_missing_is_reported(self) -> None:
        with patch.object(helper.sys, "platform", "linux"), patch.object(helper.shutil, "which", return_value=None):
            with self.assertRaisesRegex(helper.CargoHelperError, "Cargo non è installato"):
                helper.run(["build"], script_path=self.script, env={"PATH": ""})

    def test_streams_output_logs_and_returns_success(self) -> None:
        result, output, log_file = self._run_mocked()
        self.assertEqual(result, 0)
        self.assertIn(b"compiling crate", output)
        log = log_file.read_text(encoding="utf-8")
        self.assertIn("cargo build --locked", log)
        self.assertIn("compiling crate", log)
        self.assertIn("Esito Cargo: OK", log)

    def test_default_log_dir_uses_release_profile(self) -> None:
        env = {"PATH": os.environ.get("PATH", "")}
        terminal = io.BytesIO()
        cargo_process = SimpleNamespace(stdout=io.BytesIO(b""), wait=lambda: 0)
        tee_process = SimpleNamespace(wait=lambda: 0)
        with patch.object(helper.sys, "platform", "linux"), \
             patch.object(helper.shutil, "which", side_effect=lambda name, path=None: f"/usr/bin/{name}"), \
             patch.object(helper.subprocess, "Popen", side_effect=[cargo_process, tee_process]), \
             patch.object(helper.subprocess, "run", return_value=SimpleNamespace(returncode=0)), \
             patch.object(helper.sys, "stdout") as stdout:
            stdout.buffer = terminal
            self.assertEqual(helper.run(["build", "--release"], script_path=self.script, env=env), 0)
        self.assertTrue((self.root / "build/linux/native/logs/release/cargo-build.log").is_file())

    def test_cargo_exit_code_takes_priority(self) -> None:
        result, _, _ = self._run_mocked(cargo_returncode=17)
        self.assertEqual(result, 17)

    def test_signal_exit_code_matches_shell_convention(self) -> None:
        result, _, _ = self._run_mocked(cargo_returncode=-15)
        self.assertEqual(result, 143)

    def test_tee_exit_code_is_propagated(self) -> None:
        result, output, log_file = self._run_mocked(tee_returncode=31)
        self.assertEqual(result, 31)
        self.assertNotIn(b"compiling crate", output)
        self.assertNotIn("compiling crate", log_file.read_text(encoding="utf-8"))

    def test_log_directory_creation_error_is_reported(self) -> None:
        env = {"PATH": os.environ.get("PATH", ""), "CIAO_GUI_LOG_DIR": str(self.root / "file" / "child")}
        (self.root / "file").write_text("not a directory")
        with patch.object(helper.sys, "platform", "linux"), patch.object(helper.shutil, "which", side_effect=lambda name, path=None: f"/usr/bin/{name}"):
            with self.assertRaisesRegex(helper.CargoHelperError, "Impossibile preparare o scrivere il log"):
                helper.run(["build"], script_path=self.script, env=env)


if __name__ == "__main__":
    unittest.main()
