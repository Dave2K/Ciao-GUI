from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "webOS-run.py"
spec = importlib.util.spec_from_file_location("web_os_windows", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


class FakeProcess:
    def __init__(self, returncode=None):
        self.returncode = returncode
        self.terminated = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15

    def wait(self, timeout=None):
        return self.returncode or 0

    def kill(self):
        self.returncode = -9


class WebWindowsTests(unittest.TestCase):
    def make_repo(self, temp):
        root = Path(temp) / "Ciao-GUI"
        script = root / "scripts/run/webOS-run.py"
        web = root / "sources/apps/web"
        script.parent.mkdir(parents=True)
        web.mkdir(parents=True)
        (root / "Cargo.lock").touch()
        (root / "build/windows/web/cargo").mkdir(parents=True)
        (root / "build/windows/web/artifacts/dist").mkdir(parents=True)
        return root, script, web

    def test_repository_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            root, script, web = self.make_repo(temp)
            self.assertEqual(module.repository_paths(script), (root, web))

    def test_rejects_wrong_repository_name(self):
        with tempfile.TemporaryDirectory() as temp:
            script = Path(temp) / "wrong/scripts/run/webOS-run.py"
            script.parent.mkdir(parents=True)
            with self.assertRaises(module.LauncherError):
                module.repository_paths(script)

    def test_accepts_installed_trunk_versions_without_exact_pin(self):
        for version in ("0.22.2", "0.23.0", "1.0.0"):
            with self.subTest(version=version):
                module.check_trunk_version(f"trunk {version}")

    def test_rejects_unrecognized_trunk_version_output(self):
        with self.assertRaisesRegex(module.LauncherError, "non riconosciuto"):
            module.check_trunk_version("unexpected output")

    def test_prepare_paths_and_profile_logs(self):
        with tempfile.TemporaryDirectory() as temp:
            root, _, _ = self.make_repo(temp)
            paths = module.prepare_paths(root, "Debug")
            self.assertTrue(paths["profile_logs"].is_dir())
            self.assertTrue(paths["backend_logs"].is_dir())
            self.assertEqual(paths["backend"].name, "ciao-gui-web-server.exe")

    def test_missing_build_dir_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            root.mkdir()
            with self.assertRaisesRegex(module.LauncherError, "Directory Web"):
                module.prepare_paths(root, "Release")

    def test_missing_lockfile_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root, _, _ = self.make_repo(temp)
            (root / "Cargo.lock").unlink()
            with self.assertRaisesRegex(module.LauncherError, "Cargo.lock"):
                module.prepare_paths(root, "Release")

    def test_health_check_status(self):
        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *args): return False
        self.assertTrue(module.health_check(opener=lambda *a, **k: Response()))
        def fail(*a, **k): raise OSError("offline")
        self.assertFalse(module.health_check(opener=fail))

    def test_terminate_backend(self):
        proc = FakeProcess()
        module.terminate_backend(proc)
        self.assertTrue(proc.terminated)
        ended = FakeProcess(0)
        module.terminate_backend(ended)
        self.assertFalse(ended.terminated)

    def test_start_backend_waits_for_health(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            binary = root / "server.exe"
            binary.touch()
            proc = FakeProcess()
            health = Mock(side_effect=[False, True])
            result = module.start_backend(binary, root, root / "out.log", root / "err.log",
                                          popen=Mock(return_value=proc), check_health=health,
                                          sleep=lambda _: None)
            self.assertIs(result, proc)

    def test_start_backend_failure_cleans_process(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            binary = root / "server.exe"
            binary.touch()
            proc = FakeProcess()
            with self.assertRaises(module.LauncherError):
                module.start_backend(binary, root, root / "out.log", root / "err.log",
                                     popen=Mock(return_value=proc), check_health=lambda: False,
                                     sleep=lambda _: None)
            self.assertTrue(proc.terminated)

    def test_stream_trunk_logs_and_propagates_exit(self):
        class Proc:
            stdout = iter(["line one\n", "line two\n"])
            def wait(self): return 9
        with tempfile.TemporaryDirectory() as temp:
            log = Path(temp) / "trunk.log"
            code = module.stream_trunk(["trunk"], cwd=Path(temp), env={}, log_path=log,
                                       popen=Mock(return_value=Proc()))
            self.assertEqual(code, 9)
            self.assertEqual(log.read_text(), "line one\nline two\n")

    def test_rejects_non_windows_host(self):
        with tempfile.TemporaryDirectory() as temp:
            _, script, _ = self.make_repo(temp)
            self.assertEqual(module.main([], script_file=script, environ={"OS": "Linux"}), 1)

    @patch.object(module, "require_command")
    def test_main_existing_backend_runs_trunk(self, _mock_require_command):
        with tempfile.TemporaryDirectory() as temp:
            root, script, web = self.make_repo(temp)
            runner = Mock(side_effect=[
                Mock(returncode=0, stdout="trunk 0.22.2", stderr=""),
                Mock(returncode=0, stdout="wasm32-unknown-unknown", stderr="")
            ])
            trunk = Mock(return_value=0)
            code = module.main(["--profile", "Debug"], script_file=script,
                               environ={"OS": "Windows_NT"}, runner=runner,
                               check_health=lambda: True, trunk_runner=trunk)
            self.assertEqual(code, 0)
            args, kwargs = trunk.call_args
            self.assertEqual(args[0], ["trunk", "--config", "Trunk.debug.toml", "serve"])
            self.assertEqual(kwargs["cwd"], web)

    @patch.object(module, "require_command")
    def test_main_builds_backend_and_cleans_up(self, _mock_require_command):
        with tempfile.TemporaryDirectory() as temp:
            root, script, _ = self.make_repo(temp)
            binary = root / "build/windows/web/cargo/debug/ciao-gui-web-server.exe"
            binary.parent.mkdir(parents=True, exist_ok=True)
            binary.touch()
            runner = Mock(side_effect=[
                Mock(returncode=0, stdout="trunk 0.22.2", stderr=""),
                Mock(returncode=0, stdout="wasm32-unknown-unknown", stderr=""),
                Mock(returncode=0, stdout="", stderr="")
            ])
            backend = FakeProcess()
            trunk = Mock(return_value=0)
            code = module.main([], script_file=script, environ={"OS": "Windows_NT"},
                               runner=runner, popen=Mock(return_value=backend),
                               check_health=Mock(side_effect=[False, True]), trunk_runner=trunk)
            self.assertEqual(code, 0)
            self.assertTrue(backend.terminated)
            self.assertEqual(runner.call_args_list[2].args[0],
                             ["cargo", "build", "--locked", "--package", "ciao-gui-web-server"])

    @patch.object(module, "require_command")
    def test_main_propagates_trunk_exit_code(self, _mock_require_command):
        with tempfile.TemporaryDirectory() as temp:
            _, script, _ = self.make_repo(temp)
            runner = Mock(side_effect=[
                Mock(returncode=0, stdout="trunk 0.22.2", stderr=""),
                Mock(returncode=0, stdout="wasm32-unknown-unknown", stderr="")
            ])
            code = module.main([], script_file=script, environ={"OS": "Windows_NT"},
                               runner=runner, check_health=lambda: True,
                               trunk_runner=Mock(return_value=23))
            self.assertEqual(code, 23)


if __name__ == "__main__":
    unittest.main()
