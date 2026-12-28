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

MODULE_PATH = Path(__file__).resolve().parents[1] / "linux-nativeOS-run.py"
SPEC = importlib.util.spec_from_file_location("linux_native_os_run", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class ExecCaptured(Exception):
    pass


class LinuxNativeOsRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name) / "Ciao-GUI"
        self.script = self.repo / "scripts/run/linux-nativeOS-run.py"
        self.script.parent.mkdir(parents=True)
        self.script.touch()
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

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_profile_argument_debug(self) -> None:
        self.assertEqual(runner.resolve_profile(["debug"]), "debug")

    def test_profile_argument_case_variants(self) -> None:
        for value in ("debug", "Debug", "DEBUG"):
            with self.subTest(value=value):
                self.assertEqual(runner.resolve_profile([value]), "debug")
        for value in ("release", "Release", "RELEASE"):
            with self.subTest(value=value):
                self.assertEqual(runner.resolve_profile([value]), "release")

    def test_interactive_debug(self) -> None:
        output, error = io.StringIO(), io.StringIO()
        self.assertEqual(
            runner.resolve_profile([], input_fn=lambda: "1", stdout=output, stderr=error),
            "debug",
        )
        self.assertIn("1) Debug", output.getvalue())
        self.assertIn("Scelta [1-2]: ", error.getvalue())

    def test_interactive_release(self) -> None:
        self.assertEqual(runner.resolve_profile([], input_fn=lambda: "2"), "release")

    def test_interactive_accepts_named_profiles(self) -> None:
        for value, expected in (("DEBUG", "debug"), ("Release", "release")):
            with self.subTest(value=value):
                self.assertEqual(runner.resolve_profile([], input_fn=lambda: value), expected)

    def test_invalid_interactive_choice(self) -> None:
        with self.assertRaisesRegex(runner.RunnerError, "Scelta non valida: x"):
            runner.resolve_profile([], input_fn=lambda: "x")

    def test_eof_is_invalid_choice(self) -> None:
        def eof() -> str:
            raise EOFError
        with self.assertRaisesRegex(runner.RunnerError, "Scelta non valida:"):
            runner.resolve_profile([], input_fn=eof)

    def test_invalid_profile(self) -> None:
        with self.assertRaisesRegex(runner.RunnerError, "Profilo non valido: test"):
            runner.resolve_profile(["test"])

    def test_rejects_multiple_arguments(self) -> None:
        with self.assertRaisesRegex(runner.RunnerError, r"Uso: .*\[debug\|release\]"):
            runner.resolve_profile(["debug", "release"])

    def test_repository_root_is_resolved_from_script_location(self) -> None:
        self.assertEqual(runner.resolve_repository(self.script), self.repo)

    def test_rejects_unexpected_repository_name(self) -> None:
        other = Path(self.temp.name) / "other" / "scripts/run/runner.py"
        other.parent.mkdir(parents=True)
        other.touch()
        with self.assertRaisesRegex(runner.RunnerError, "Root repository inattesa"):
            runner.resolve_repository(other)

    def test_debug_invocation_and_environment(self) -> None:
        command, env = runner.build_invocation(self.repo, "debug")
        self.assertEqual(
            command,
            [os.sys.executable, str(self.repo / "scripts/build/linux-native-cargo.py"), "run", "--locked", "--package", "ciao-gui-native", "--bin", "ciao-gui"],
        )
        self.assertEqual(env["CARGO_TARGET_DIR"], str(self.repo / "build/linux/native/cargo"))
        self.assertEqual(env["CIAO_GUI_LOG_DIR"], str(self.repo / "build/linux/native/logs/debug"))

    def test_release_invocation_and_environment(self) -> None:
        command, env = runner.build_invocation(self.repo, "release")
        self.assertEqual(
            command,
            [os.sys.executable, str(self.repo / "scripts/build/linux-native-cargo.py"), "run", "--locked", "--release", "--package", "ciao-gui-native", "--bin", "ciao-gui"],
        )
        self.assertEqual(env["CIAO_GUI_LOG_DIR"], str(self.repo / "build/linux/native/logs/release"))

    def test_preserves_other_environment_variables(self) -> None:
        with patch.dict(os.environ, {"RUNNER_TEST_VALUE": "preserved"}):
            _, env = runner.build_invocation(self.repo, "debug")
        self.assertEqual(env["RUNNER_TEST_VALUE"], "preserved")

    def test_cli_delegates_to_helper_and_propagates_exit_code(self) -> None:
        helper = self.repo / "scripts/build/linux-native-cargo.py"
        helper.parent.mkdir(parents=True)
        helper.write_text(
            "import os, sys\n"
            "print(os.environ['CARGO_TARGET_DIR'])\n"
            "print(os.environ['CIAO_GUI_LOG_DIR'])\n"
            "print(' '.join(sys.argv[1:]))\n"
            "raise SystemExit(23)\n",
            encoding="utf-8",
        )
        self.script.write_bytes(MODULE_PATH.read_bytes())
        env = os.environ.copy()
        env["PYTHONPATH"] = str(MODULE_PATH.parents[2])
        result = subprocess.run(
            [os.sys.executable, str(self.script), "release"],
            cwd=self.temp.name,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 23, result.stderr)
        self.assertIn(str(self.repo / "build/linux/native/cargo"), result.stdout)
        self.assertIn(str(self.repo / "build/linux/native/logs/release"), result.stdout)
        self.assertIn("run --locked --release --package ciao-gui-native --bin ciao-gui", result.stdout)

    def test_run_replaces_process_with_helper(self) -> None:
        captured = {}

        def fake_exec(file: str, argv: list[str], env: dict[str, str]) -> None:
            captured.update(file=file, argv=argv, env=env)
            raise ExecCaptured

        original_cwd = Path.cwd()
        try:
            with self.assertRaises(ExecCaptured):
                runner.run(["Release"], script_path=self.script, exec_fn=fake_exec)
        finally:
            os.chdir(original_cwd)
        self.assertEqual(captured["file"], os.sys.executable)
        self.assertEqual(captured["argv"][2:5], ["run", "--locked", "--release"])
        self.assertEqual(captured["env"]["CIAO_GUI_LOG_DIR"], str(self.repo / "build/linux/native/logs/release"))


if __name__ == "__main__":
    unittest.main()
