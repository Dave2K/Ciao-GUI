import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "run-webOS.py"
spec = importlib.util.spec_from_file_location("run_web_os", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FakeProcess:
    def __init__(self, returncode=None):
        self.returncode = returncode
        self.terminated = False
        self.killed = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = -15

    def wait(self, timeout=None):
        return self.returncode or 0

    def kill(self):
        self.killed = True
        self.returncode = -9


class RunWebTests(unittest.TestCase):
    def test_detect_host(self):
        self.assertEqual(module.detect_host("Linux"), "linux")
        self.assertEqual(module.detect_host("Darwin"), "macos")
        with self.assertRaisesRegex(module.LauncherError, "non supportato"):
            module.detect_host("Windows")

    def test_repository_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve() / "Ciao-GUI"
            script = repo / "scripts" / "run" / "run-webOS.py"
            script.parent.mkdir(parents=True)
            _, web = module.repository_paths(script)
            self.assertEqual(web, repo / "sources/apps/web")

    def test_repository_name_must_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "wrong" / "scripts" / "run" / "run-webOS.py"
            script.parent.mkdir(parents=True)
            with self.assertRaisesRegex(module.LauncherError, "Root repository inattesa"):
                module.repository_paths(script)

    def test_trunk_version_parse_and_minimum(self):
        self.assertEqual(module.parse_trunk_version("trunk 0.22.2"), (0, 22, 2))
        self.assertEqual(module.check_trunk_version("trunk 0.25.1", "0.22.2"), "0.25.1")
        with self.assertRaisesRegex(module.LauncherError, "Trunk >=0.22.2"):
            module.check_trunk_version("trunk 0.22.1", "0.22.2")
        with self.assertRaisesRegex(module.LauncherError, "interpretare"):
            module.parse_trunk_version("trunk nightly")

    def test_profile_release_default_and_debug(self):
        self.assertEqual(module.choose_profile([], lambda _: ""), "release")
        self.assertEqual(module.choose_profile([], lambda _: "1"), "release")
        self.assertEqual(module.choose_profile([], lambda _: "2"), "debug")
        self.assertEqual(module.choose_profile(["--release"]), "release")
        self.assertEqual(module.choose_profile(["debug"]), "debug")

    def test_profile_invalid_eof_and_extra_arguments(self):
        with self.assertRaisesRegex(module.LauncherError, "Scelta non valida"):
            module.choose_profile([], lambda _: "3")
        with self.assertRaisesRegex(module.LauncherError, "EOF"):
            module.choose_profile([], lambda _: (_ for _ in ()).throw(EOFError()))
        with self.assertRaisesRegex(module.LauncherError, "Parametro non valido"):
            module.choose_profile(["--debug", "extra"])

    def test_health_check_success_and_failure(self):
        response = Mock(status=200)
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        with patch.object(module.urllib.request, "urlopen", return_value=response):
            self.assertTrue(module.health_check())
        with patch.object(module.urllib.request, "urlopen", side_effect=OSError("offline")):
            self.assertFalse(module.health_check())

    def test_terminate_backend_only_when_running(self):
        process = FakeProcess()
        module.terminate_backend(process)
        self.assertTrue(process.terminated)
        finished = FakeProcess(0)
        module.terminate_backend(finished)
        self.assertFalse(finished.terminated)

    def test_start_backend_waits_until_healthy(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "server"
            binary.touch()
            process = FakeProcess()
            popen = Mock(return_value=process)
            health = Mock(side_effect=[False, True])
            started = module.start_backend(binary, Path(tmp) / "logs/server.log",
                                           popen=popen, check_health=health, sleep=lambda _: None)
            self.assertIs(started, process)
            self.assertEqual(popen.call_args.args[0], [str(binary)])

    def test_start_backend_failure_terminates_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            binary = Path(tmp) / "server"
            binary.touch()
            process = FakeProcess()
            with self.assertRaisesRegex(module.LauncherError, "non si è avviato"):
                module.start_backend(binary, Path(tmp) / "logs/server.log",
                                     popen=Mock(return_value=process), check_health=lambda: False,
                                     sleep=lambda _: None)
            self.assertTrue(process.terminated)

    def test_stream_trunk_writes_output_and_returns_exit_code(self):
        class StreamProcess:
            def __init__(self, *args, **kwargs):
                self.stdout = io.BytesIO(b"one\ntwo\n")

            def wait(self):
                return 7

        fake_stdout = type("Stdout", (), {"buffer": io.BytesIO()})()
        fake_sys = type("FakeSys", (), {"stdout": fake_stdout})()
        with tempfile.TemporaryDirectory() as tmp, patch.object(module, "sys", fake_sys):
            code = module.stream_trunk(["trunk"], cwd=Path(tmp), env={},
                                       log_path=Path(tmp) / "trunk.log", popen=StreamProcess)
            self.assertEqual(code, 7)
            self.assertEqual((Path(tmp) / "trunk.log").read_text(), "one\ntwo\n")

    def _make_repo(self, root, host="linux"):
        repo = Path(root).resolve() / "Ciao-GUI"
        script = repo / "scripts/run/run-webOS.py"
        web = repo / "sources/apps/web"
        (repo / "Cargo.lock").parent.mkdir(parents=True)
        (repo / "Cargo.lock").touch()
        (repo / f"build/{host}/web/cargo").mkdir(parents=True)
        (repo / f"build/{host}/web/artifacts/dist").mkdir(parents=True)
        (repo / f"build/{host}/web/logs/debug").mkdir(parents=True)
        (repo / f"build/{host}/web/logs/release").mkdir(parents=True)
        web.mkdir(parents=True)
        (repo / f"build/{host}/web/cargo/debug").mkdir(parents=True)
        server = repo / f"build/{host}/web/cargo/debug/ciao-gui-web-server"
        server.touch()
        server.chmod(0o755)
        host_id = "host.linux" if host == "linux" else "host.macos"
        platform_id = "linux" if host == "linux" else "macos"
        project = {
            "schema_version": 2,
            "execution": {
                "build_layout": [{
                    "host": host_id,
                    "target": "target.web-browser",
                    "directories": [
                        f"{host}/web/cargo/debug",
                        f"{host}/web/cargo/release",
                        f"{host}/web/artifacts/dist",
                        f"{host}/web/logs/debug",
                        f"{host}/web/logs/release",
                    ],
                }],
                "environment": {
                    "platform": {
                        platform_id: {
                            "targets": {
                                "web": {
                                    "modules": {
                                        "cargo": {
                                            "trunk": {"minimum_version": "0.22.2"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
            },
        }
        import json
        (repo / "project.json").write_text(json.dumps(project), encoding="utf-8")
        return repo, script, server


    def test_web_paths_and_minimum_trunk_version_come_from_project_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo, _, _ = self._make_repo(tmp)
            project_path = repo / "project.json"
            project = json.loads(project_path.read_text(encoding="utf-8"))
            layout = project["execution"]["build_layout"][0]["directories"]
            project["execution"]["build_layout"][0]["directories"] = [
                "custom-host/" + value.split("/", 1)[1]
                for value in layout
            ]
            project["execution"]["environment"]["platform"]["linux"]["targets"]["web"]["modules"]["cargo"]["trunk"]["minimum_version"] = "0.24.0"
            project_path.write_text(json.dumps(project), encoding="utf-8")
            configured = module.load_web_configuration(repo, "linux")
            self.assertEqual(configured["minimum_trunk_version"], "0.24.0")
            self.assertEqual(configured["cargo_target_dir"], repo / "build/custom-host/web/cargo")
            self.assertEqual(configured["trunk_build_dist"], repo / "build/custom-host/web/artifacts/dist")
            self.assertEqual(configured["web_log_root"], repo / "build/custom-host/web/logs")

    @patch.object(module, "require_command")
    @patch.object(module.subprocess, "run")
    def test_main_linux_builds_and_starts_backend_then_trunk(self, run_mock, require_mock):
        run_mock.side_effect = [Mock(stdout="trunk 0.22.2\n", returncode=0),
                               Mock(stdout="wasm32-unknown-unknown\n", returncode=0)]
        backend = FakeProcess()
        command_runner = Mock()
        backend_starter = Mock(return_value=backend)
        trunk_runner = Mock(return_value=0)
        with tempfile.TemporaryDirectory() as tmp:
            repo, script, _ = self._make_repo(tmp)
            result = module.main(["--debug"], script_file=script, system="Linux",
                                 command_runner=command_runner, backend_starter=backend_starter,
                                 trunk_runner=trunk_runner, check_health=lambda: False)
            self.assertEqual(result, 0)
            command_runner.assert_called_once()
            self.assertEqual(command_runner.call_args.args[0],
                             ["cargo", "build", "--locked", "--package", "ciao-gui-web-server"])
            backend_starter.assert_called_once()
            args, kwargs = trunk_runner.call_args
            self.assertEqual(args[0], ["trunk", "--config", "Trunk.debug.toml", "serve"])
            self.assertEqual(kwargs["cwd"], repo / "sources/apps/web")
            self.assertEqual(kwargs["env"]["CARGO_TARGET_DIR"], str(repo / "build/linux/web/cargo"))
            self.assertEqual(kwargs["env"]["TRUNK_BUILD_DIST"], str(repo / "build/linux/web/artifacts/dist"))
            self.assertEqual(kwargs["env"]["CIAO_GUI_LOG_DIR"], str(repo / "build/linux/web/logs/debug"))
            self.assertTrue(backend.terminated)

    @patch.object(module, "require_command")
    @patch.object(module.subprocess, "run")
    def test_main_linux_reuses_existing_backend(self, run_mock, require_mock):
        run_mock.side_effect = [Mock(stdout="trunk 0.23.0\n", returncode=0),
                               Mock(stdout="wasm32-unknown-unknown\n", returncode=0)]
        trunk_runner = Mock(return_value=0)
        backend_starter = Mock()
        with tempfile.TemporaryDirectory() as tmp:
            _, script, _ = self._make_repo(tmp)
            result = module.main(["release"], script_file=script, system="Linux",
                                 backend_starter=backend_starter, trunk_runner=trunk_runner,
                                 check_health=lambda: True)
            self.assertEqual(result, 0)
            backend_starter.assert_not_called()
            self.assertEqual(trunk_runner.call_args.args[0],
                             ["trunk", "--config", "Trunk.toml", "serve", "--release"])

    @patch.object(module, "require_command")
    @patch.object(module.subprocess, "run")
    def test_main_macos_skips_local_backend(self, run_mock, require_mock):
        run_mock.side_effect = [Mock(stdout="trunk 0.23.0\n", returncode=0),
                               Mock(stdout="wasm32-unknown-unknown\n", returncode=0)]
        trunk_runner = Mock(return_value=0)
        backend_starter = Mock()
        with tempfile.TemporaryDirectory() as tmp:
            repo, script, _ = self._make_repo(tmp, host="macos")
            result = module.main(["--release"], script_file=script, system="Darwin",
                                 backend_starter=backend_starter, trunk_runner=trunk_runner)
            self.assertEqual(result, 0)
            backend_starter.assert_not_called()
            args, kwargs = trunk_runner.call_args
            self.assertEqual(args[0], ["trunk", "--config", "Trunk.toml", "serve", "--release"])
            self.assertEqual(kwargs["cwd"], repo / "sources/apps/web")
            self.assertEqual(kwargs["env"]["CARGO_TARGET_DIR"], str(repo / "build/macos/web/cargo"))
            self.assertEqual(kwargs["env"]["TRUNK_BUILD_DIST"], str(repo / "build/macos/web/artifacts/dist"))
            self.assertEqual(kwargs["env"]["CIAO_GUI_LOG_DIR"], str(repo / "build/macos/web/logs/release"))

    @patch.object(module, "require_command")
    @patch.object(module.subprocess, "run")
    def test_main_missing_build_directories_stops_before_tools(self, run_mock, require_mock):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve() / "Ciao-GUI"
            script = repo / "scripts/run/run-webOS.py"
            script.parent.mkdir(parents=True)
            (repo / "sources/apps/web").mkdir(parents=True)
            (repo / "Cargo.lock").touch()
            result = module.main(["--debug"], script_file=script, system="Linux")
            self.assertEqual(result, 1)
            run_mock.assert_not_called()
            require_mock.assert_not_called()

    @patch.object(module, "require_command")
    @patch.object(module.subprocess, "run")
    def test_main_missing_wasm_target_fails(self, run_mock, require_mock):
        run_mock.side_effect = [Mock(stdout="trunk 0.23.0\n", returncode=0),
                               Mock(stdout="x86_64-unknown-linux-gnu\n", returncode=0)]
        with tempfile.TemporaryDirectory() as tmp:
            _, script, _ = self._make_repo(tmp)
            result = module.main(["--debug"], script_file=script, system="Linux")
            self.assertEqual(result, 1)

    @patch.object(module, "require_command")
    @patch.object(module.subprocess, "run")
    def test_main_propagates_trunk_failure(self, run_mock, require_mock):
        run_mock.side_effect = [Mock(stdout="trunk 0.23.0\n", returncode=0),
                               Mock(stdout="wasm32-unknown-unknown\n", returncode=0)]
        trunk_runner = Mock(return_value=19)
        with tempfile.TemporaryDirectory() as tmp:
            _, script, _ = self._make_repo(tmp)
            result = module.main(["--debug"], script_file=script, system="Linux",
                                 trunk_runner=trunk_runner, check_health=lambda: True)
            self.assertEqual(result, 19)


if __name__ == "__main__":
    unittest.main()
