#!/usr/bin/env python3
"""Test isolati per il launcher Native Linux di compatibilità."""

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

SCRIPT = Path(__file__).resolve().parents[1] / "linuxOS-run.py"
SPEC = importlib.util.spec_from_file_location("linux_os_run", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
launcher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(launcher)


class LinuxOSRunTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "Ciao-GUI"
        self.root.mkdir()
        (self.root / "Cargo.lock").write_text("", encoding="utf-8")
        self.script = self.root / "scripts" / "run" / "linuxOS-run.py"
        self.script.parent.mkdir(parents=True)
        self.script.touch()
        helper = self.root / "scripts" / "build" / "linux-native-cargo.py"
        helper.parent.mkdir(parents=True)
        helper.touch()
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
        (self.root / "project.json").write_text(json.dumps(project), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_resolves_repository_and_requires_lockfile(self):
        self.assertEqual(launcher.resolve_repository(self.script), self.root)
        (self.root / "Cargo.lock").unlink()
        with self.assertRaisesRegex(launcher.LauncherError, "Cargo.lock non trovato"):
            launcher.resolve_repository(self.script)

    def test_rejects_wrong_repository_name(self):
        other = Path(self.temp.name) / "Other" / "scripts" / "run" / "linuxOS-run.py"
        other.parent.mkdir(parents=True)
        other.touch()
        with self.assertRaisesRegex(launcher.LauncherError, "Root repository inattesa"):
            launcher.resolve_repository(other)

    def test_default_profile_is_release(self):
        output = io.StringIO()
        self.assertEqual(launcher.resolve_profile(input_fn=lambda _: "", stdout=output), "release")
        self.assertIn("1) Release (predefinito)", output.getvalue())

    def test_profile_choices(self):
        self.assertEqual(launcher.resolve_profile("1"), "release")
        self.assertEqual(launcher.resolve_profile("2"), "debug")
        with self.assertRaisesRegex(launcher.LauncherError, "Scelta non valida"):
            launcher.resolve_profile("  ")

    def test_interactive_profile_input(self):
        self.assertEqual(launcher.resolve_profile(input_fn=lambda _: "2"), "debug")

    def test_eof_is_reported(self):
        def eof(_):
            raise EOFError
        with self.assertRaisesRegex(launcher.LauncherError, "Impossibile leggere"):
            launcher.resolve_profile(input_fn=eof)

    def test_invalid_profile_is_rejected(self):
        with self.assertRaisesRegex(launcher.LauncherError, "Scelta non valida"):
            launcher.resolve_profile("3")

    def test_build_invocation_debug(self):
        command, env = launcher.build_invocation(self.root, "debug")
        self.assertEqual(command[-6:], ["run", "--locked", "--package", "ciao-gui-native", "--bin", "ciao-gui"])
        self.assertEqual(env["CARGO_TARGET_DIR"], str(self.root / "build/linux/native/cargo"))
        self.assertEqual(env["CIAO_GUI_LOG_DIR"], str(self.root / "build/linux/native/logs/debug"))

    def test_build_invocation_release(self):
        command, env = launcher.build_invocation(self.root, "release")
        self.assertEqual(command[-7:], ["run", "--locked", "--release", "--package", "ciao-gui-native", "--bin", "ciao-gui"])
        self.assertEqual(env["CIAO_GUI_LOG_DIR"], str(self.root / "build/linux/native/logs/release"))

    def test_missing_python_helper_is_rejected(self):
        (self.root / "scripts/build/linux-native-cargo.py").unlink()
        with self.assertRaisesRegex(launcher.LauncherError, "Helper Cargo Python non trovato"):
            launcher.build_invocation(self.root, "debug")

    @patch.object(launcher.sys, "platform", "win32")
    def test_rejects_non_linux_host(self):
        with self.assertRaisesRegex(launcher.LauncherError, "Kubuntu/Linux"):
            launcher.run(script_path=self.script)

    def test_propagates_helper_exit_code_and_invocation(self):
        calls = []
        def fake_run(command, **kwargs):
            calls.append((command, kwargs))
            return subprocess.CompletedProcess(command, 17)
        result = launcher.run(
            script_path=self.script,
            choice="2",
            run_process=fake_run,
        )
        self.assertEqual(result, 17)
        command, kwargs = calls[0]
        self.assertEqual(command[1], str(self.root / "scripts/build/linux-native-cargo.py"))
        self.assertIn("--package", command)
        self.assertEqual(kwargs["cwd"], self.root)
        self.assertEqual(kwargs["env"]["CIAO_GUI_LOG_DIR"], str(self.root / "build/linux/native/logs/debug"))

    def test_reports_process_start_failure(self):
        def failed(*args, **kwargs):
            raise OSError("spawn failed")
        with self.assertRaisesRegex(launcher.LauncherError, "spawn failed"):
            launcher.run(script_path=self.script, choice="1", run_process=failed)

    def test_preserves_environment(self):
        with patch.dict(os.environ, {"KEEP_TEST_VALUE": "yes"}):
            _, env = launcher.build_invocation(self.root, "debug")
        self.assertEqual(env["KEEP_TEST_VALUE"], "yes")


if __name__ == "__main__":
    unittest.main(verbosity=2)
