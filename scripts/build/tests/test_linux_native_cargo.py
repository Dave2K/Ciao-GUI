from __future__ import annotations

import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "linux-native-cargo.py"
SPEC = importlib.util.spec_from_file_location("linux_native_cargo", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(helper)


class LinuxNativeCargoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "Ciao-GUI"
        (self.root / "scripts/build").mkdir(parents=True)
        self.script = self.root / "scripts/build/linux-native-cargo.py"
        self.script.touch()

    def tearDown(self) -> None:
        self.temp.cleanup()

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
        log_dir = self.root / "custom-logs"
        env = {"PATH": os.environ.get("PATH", ""), "CIAO_GUI_LOG_DIR": str(log_dir)}
        output = io.BytesIO()
        with patch.object(helper.sys, "platform", "linux"), patch.object(helper.shutil, "which", return_value="/usr/bin/cargo"), patch.object(helper.subprocess, "Popen") as popen, patch.object(helper.sys, "stdout") as stdout:
            stdout.buffer = output
            stdout.write = lambda value: output.write(value.encode())
            stdout.flush = lambda: None
            process = popen.return_value
            process.stdout.read1.side_effect = [b"compiling crate\n", b""]
            process.wait.return_value = 0
            result = helper.run(["build", "--locked"], script_path=self.script, env=env)
        self.assertEqual(result, 0)
        self.assertIn(b"compiling crate", output.getvalue())
        log = (log_dir / "cargo-build.log").read_text(encoding="utf-8")
        self.assertIn("cargo build --locked", log)
        self.assertIn("compiling crate", log)
        self.assertIn("Esito Cargo: OK", log)
        popen.assert_called_once()
        self.assertEqual(popen.call_args.args[0], ["/usr/bin/cargo", "build", "--locked"])
        self.assertNotIn("cwd", popen.call_args.kwargs)

    def test_default_log_dir_uses_release_profile(self) -> None:
        env = {"PATH": os.environ.get("PATH", "")}
        with patch.object(helper.sys, "platform", "linux"), patch.object(helper.shutil, "which", return_value="/usr/bin/cargo"), patch.object(helper.subprocess, "Popen") as popen, patch.object(helper.sys, "stdout") as stdout:
            stdout.buffer = io.BytesIO()
            stdout.write = lambda value: None
            stdout.flush = lambda: None
            popen.return_value.stdout.read1.side_effect = [b""]
            popen.return_value.wait.return_value = 0
            self.assertEqual(helper.run(["build", "--release"], script_path=self.script, env=env), 0)
        self.assertTrue((self.root / "build/linux/native/logs/release/cargo-build.log").is_file())

    def test_cargo_exit_code_takes_priority(self) -> None:
        env = {"PATH": os.environ.get("PATH", ""), "CIAO_GUI_LOG_DIR": str(self.root / "logs")}
        with patch.object(helper.sys, "platform", "linux"), patch.object(helper.shutil, "which", return_value="/usr/bin/cargo"), patch.object(helper.subprocess, "Popen") as popen, patch.object(helper.sys, "stdout") as stdout:
            stdout.buffer = io.BytesIO()
            stdout.write = lambda value: None
            stdout.flush = lambda: None
            popen.return_value.stdout.read1.side_effect = [b"failed\n", b""]
            popen.return_value.wait.return_value = 17
            self.assertEqual(helper.run(["build"], script_path=self.script, env=env), 17)

    def test_log_directory_creation_error_is_reported(self) -> None:
        env = {"PATH": os.environ.get("PATH", ""), "CIAO_GUI_LOG_DIR": str(self.root / "file" / "child")}
        (self.root / "file").write_text("not a directory")
        with patch.object(helper.sys, "platform", "linux"), patch.object(helper.shutil, "which", return_value="/usr/bin/cargo"):
            with self.assertRaisesRegex(helper.CargoHelperError, "Impossibile preparare o scrivere il log"):
                helper.run(["build"], script_path=self.script, env=env)


if __name__ == "__main__":
    unittest.main()
