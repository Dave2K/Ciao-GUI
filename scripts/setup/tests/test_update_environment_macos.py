from __future__ import annotations

import json
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "update-environment-macos.py"
SPEC = importlib.util.spec_from_file_location("update_environment_macos", MODULE_PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class UpdateEnvironmentMacOSTests(unittest.TestCase):
    def test_repository_root_is_derived_from_script(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve() / "Ciao-GUI"
            (root / "scripts" / "setup").mkdir(parents=True)
            (root / "Cargo.toml").write_text("[workspace]\n", encoding="utf-8")
            (root / "Cargo.lock").write_text("version = 4\n", encoding="utf-8")
            script = root / "scripts" / "setup" / "update-environment-macos.py"
            script.touch()

            def runner(command, **kwargs):
                self.assertEqual(Path(command[0]).name, "git")
                self.assertEqual(command[1:3], ["-C", str(root)])
                return subprocess.CompletedProcess(command, 0, str(root) + "\n", "")

            self.assertEqual(
                module.repository_root(script, which=lambda name: "/usr/bin/git", runner=runner),
                root,
            )

    def test_repository_root_requires_cargo_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "Ciao-GUI"
            (root / "scripts" / "setup").mkdir(parents=True)
            script = root / "scripts" / "setup" / "update-environment-macos.py"
            script.touch()
            with self.assertRaisesRegex(module.UpdateEnvironmentError, "Cargo.toml o Cargo.lock"):
                module.repository_root(script, which=lambda name: "/usr/bin/git")

    def test_repository_root_requires_git(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "Ciao-GUI"
            (root / "scripts" / "setup").mkdir(parents=True)
            (root / "Cargo.toml").touch()
            (root / "Cargo.lock").touch()
            script = root / "scripts" / "setup" / "update-environment-macos.py"
            script.touch()
            with self.assertRaisesRegex(module.UpdateEnvironmentError, "Git non è installato"):
                module.repository_root(script, which=lambda name: None)

    def test_repository_root_rejects_a_different_git_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "Ciao-GUI"
            other = Path(temporary) / "Other"
            (root / "scripts" / "setup").mkdir(parents=True)
            other.mkdir()
            (root / "Cargo.toml").touch()
            (root / "Cargo.lock").touch()
            script = root / "scripts" / "setup" / "update-environment-macos.py"
            script.touch()

            def runner(command, **kwargs):
                return subprocess.CompletedProcess(command, 0, str(other) + "\n", "")

            with self.assertRaisesRegex(module.UpdateEnvironmentError, "non coincide"):
                module.repository_root(
                    script, which=lambda name: "/usr/bin/git", runner=runner
                )

    def test_rejects_non_macos_before_running_commands(self):
        with patch.object(module.platform, "system", return_value="Linux"):
            with patch.object(module.subprocess, "run") as runner:
                self.assertEqual(module.main([], script_file=MODULE_PATH), 1)
        runner.assert_not_called()


    def test_main_requires_rustup_before_running_commands(self):
        with patch.object(module.platform, "system", return_value="Darwin"):
            with patch.object(module.shutil, "which", return_value=None):
                with patch.object(module.subprocess, "run") as runner:
                    self.assertEqual(module.main([], script_file=MODULE_PATH), 1)
        runner.assert_not_called()

    def test_main_requires_cargo_before_running_commands(self):
        def which(name):
            return "/usr/bin/rustup" if name == "rustup" else None

        with patch.object(module.platform, "system", return_value="Darwin"):
            with patch.object(module.shutil, "which", side_effect=which):
                with patch.object(module.subprocess, "run") as runner:
                    self.assertEqual(module.main([], script_file=MODULE_PATH), 1)
        runner.assert_not_called()

    def test_ios_targets_for_apple_silicon(self):
        self.assertEqual(
            module.ios_rust_targets("arm64", {"device": "aarch64-apple-ios", "simulator": {"aarch64": "aarch64-apple-ios-sim", "x86_64": "x86_64-apple-ios"}}),
            ("aarch64-apple-ios-sim", "aarch64-apple-ios"),
        )

    def test_ios_targets_for_intel(self):
        self.assertEqual(
            module.ios_rust_targets("x86_64", {"device": "aarch64-apple-ios", "simulator": {"aarch64": "aarch64-apple-ios-sim", "x86_64": "x86_64-apple-ios"}}),
            ("x86_64-apple-ios", "aarch64-apple-ios"),
        )

    def test_rejects_unknown_mac_architecture(self):
        with self.assertRaisesRegex(module.UpdateEnvironmentError, "Architettura macOS non supportata"):
            module.ios_rust_targets("i386", {"device": "aarch64-apple-ios", "simulator": {"aarch64": "aarch64-apple-ios-sim", "x86_64": "x86_64-apple-ios"}})

    def test_bash_homebrew_formula_uses_source_on_intel(self):
        self.assertEqual(
            module.brew_formula_command("bash", installed=False, architecture="x86_64", formula_policy={"build_from_source_on": "x86_64"}),
            ["brew", "install", "--build-from-source", "--formula", "bash"],
        )
        self.assertEqual(
            module.brew_formula_command("bash", installed=True, architecture="x86_64", formula_policy={"build_from_source_on": "x86_64"}),
            ["brew", "upgrade", "--build-from-source", "--formula", "bash"],
        )

    def test_workspace_rust_minimum_reads_cargo_workspace_manifest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Cargo.toml").write_text(
                '[workspace.package]\nversion = "0.1.0"\nrust-version = "1.95"\n',
                encoding="utf-8",
            )
            self.assertEqual(module.workspace_rust_minimum(root), "1.95.0")

    def test_workspace_rust_minimum_rejects_missing_requirement(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Cargo.toml").write_text('[workspace]\n', encoding="utf-8")
            with self.assertRaisesRegex(module.UpdateEnvironmentError, "rust-version non dichiarata"):
                module.workspace_rust_minimum(root)
    def test_macos_environment_settings_read_formulas_and_policies_from_project_json(self):
        project = module.load_project_config(Path(__file__).resolve().parents[3])
        settings = module.macos_environment_settings(project, "x86_64")
        self.assertIn("bash", settings["formulas"])
        self.assertIn("python", settings["formulas"])
        self.assertIn("xcodegen", settings["formulas"])
        self.assertIn("ios-deploy", settings["formulas"])
        self.assertIn("openssl@3", settings["formulas"])
        self.assertIn("python@3.14", settings["formulas"])
        self.assertEqual(settings["formulas"]["bash"]["build_from_source_on"], "x86_64")
        self.assertEqual(settings["formulas"]["python@3.14"], {})
        self.assertIn("wasm32-unknown-unknown", settings["rust_targets"])
        self.assertIn("aarch64-apple-ios", settings["rust_targets"])
        self.assertEqual(settings["rust_toolchain"], "stable")
        self.assertTrue(settings["xcode_required"])
        self.assertEqual(settings["xcode_validation_command"], "xcode-select -p")
        self.assertIn("openai.chatgpt", settings["extensions"])
        self.assertEqual(settings["extensions"], module.load_vscode_extensions(module.REPOSITORY_ROOT))
        self.assertEqual(settings["trunk_install_command"], "cargo +stable install --locked trunk")
    def test_active_toolchain_matches_exact_configured_channel(self):
        self.assertTrue(module.active_toolchain_matches("stable-aarch64-apple-darwin (default)", "stable"))
        self.assertTrue(module.active_toolchain_matches("beta-x86_64-apple-darwin", "beta"))
        self.assertFalse(module.active_toolchain_matches("unstable-x86_64-apple-darwin", "stable"))
        self.assertFalse(module.active_toolchain_matches("stable-x86_64-apple-darwin", "beta"))

    def test_update_rust_toolchain_uses_configured_channel_for_all_rustup_operations(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            settings = {
                "rust_commands": ("rustup update beta",),
                "rust_components": ("rustfmt", "clippy"),
                "rust_targets": ("wasm32-unknown-unknown",),
                "rust_toolchain": "beta",
                "trunk_install_command": "cargo +beta install --locked trunk",
            }
            calls = []

            def configured_command(arguments, **kwargs):
                arguments = list(arguments)
                calls.append(arguments)
                if arguments[1:3] == ["component", "list"]:
                    return subprocess.CompletedProcess(arguments, 0, "rustfmt-x86_64-apple-darwin\n", "")
                if arguments[1:3] == ["target", "list"]:
                    return subprocess.CompletedProcess(arguments, 0, "", "")
                return subprocess.CompletedProcess(arguments, 0, "", "")

            with patch.object(module, "macos_environment_settings", return_value=settings), \
                 patch.object(module, "run_required_command", side_effect=configured_command):
                module.update_rust_toolchain(
                    root,
                    "x86_64",
                    project_document={},
                    which=lambda name: {"rustup": "/usr/bin/rustup", "cargo": "/usr/bin/cargo"}.get(name),
                    runner=None,
                    reporter=module.Reporter(output=lambda message: None),
                )

            self.assertIn(["/usr/bin/rustup", "update", "beta"], calls)
            self.assertIn(["/usr/bin/rustup", "component", "list", "--toolchain", "beta", "--installed"], calls)
            self.assertIn(["/usr/bin/rustup", "component", "add", "--toolchain", "beta", "clippy"], calls)
            self.assertIn(["/usr/bin/rustup", "target", "list", "--toolchain", "beta", "--installed"], calls)
            self.assertIn(["/usr/bin/rustup", "target", "add", "--toolchain", "beta", "wasm32-unknown-unknown"], calls)
            self.assertIn(["/usr/bin/cargo", "+beta", "install", "--locked", "trunk"], calls)
            self.assertNotIn("stable", [item for call_args in calls for item in call_args])

    def test_check_rust_and_workspace_uses_configured_toolchain_for_all_checks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Cargo.toml").write_text(
                '[workspace.package]\\nrust-version = "1.95"\\n',
                encoding="utf-8",
            )
            (root / "Cargo.lock").write_text("version = 4\\n", encoding="utf-8")
            calls = []
            settings = {
                "rust_toolchain": "beta",
                "rust_components": ("rustfmt", "clippy"),
                "rust_targets": ("wasm32-unknown-unknown", "aarch64-apple-ios"),
                "formulas": {},
                "xcode_required": False,
                "xcode_validation_command": None,
                "trunk": {"minimum_version": "0.22.2"},
                "playwright": None,
                "extensions": (),
            }

            def runner(arguments, **kwargs):
                arguments = list(arguments)
                calls.append(arguments)
                if arguments[1:3] == ["rev-parse", "--show-prefix"]:
                    return subprocess.CompletedProcess(arguments, 0, "", "")
                if arguments[0].endswith("/rustc") and arguments[1:] == ["+beta", "--version"]:
                    return subprocess.CompletedProcess(arguments, 0, "rustc 1.101.0", "")
                if arguments[0].endswith("/cargo") and arguments[1:] == ["+beta", "--version"]:
                    return subprocess.CompletedProcess(arguments, 0, "cargo 1.101.0", "")
                if arguments[0].endswith("/cargo") and arguments[1:3] == ["+beta", "metadata"]:
                    return subprocess.CompletedProcess(arguments, 0, "{}", "")
                if arguments[1:] == ["show", "active-toolchain"]:
                    return subprocess.CompletedProcess(arguments, 0, "beta-aarch64-apple-darwin (default)", "")
                if arguments[1:] == ["check"]:
                    return subprocess.CompletedProcess(arguments, 0, "", "")
                if arguments[1:4] == ["component", "list", "--toolchain"]:
                    return subprocess.CompletedProcess(arguments, 0, "rustfmt-aarch64-apple-darwin\\nclippy-aarch64-apple-darwin\\n", "")
                if arguments[1:4] == ["target", "list", "--toolchain"]:
                    return subprocess.CompletedProcess(arguments, 0, "wasm32-unknown-unknown\\naarch64-apple-ios\\n", "")
                if arguments == ["trunk", "--version"]:
                    return subprocess.CompletedProcess(arguments, 0, "trunk 0.22.3", "")
                return subprocess.CompletedProcess(arguments, 0, "", "")

            with patch.object(module, "macos_environment_settings", return_value=settings), \\
                 patch.object(module, "_command_check"), \\
                 patch.object(module, "run_optional_command", side_effect=lambda command, **kwargs: runner(command, **kwargs)):
                reporter = module.Reporter(output=lambda message: None)
                module.check_rust_and_workspace(
                    root,
                    reporter,
                    project_document={},
                    architecture="arm64",
                    which=lambda name: {
                        "git": "/usr/bin/git", "rustc": "/usr/bin/rustc",
                        "cargo": "/usr/bin/cargo", "rustup": "/usr/bin/rustup",
                        "trunk": "/usr/local/bin/trunk",
                    }.get(name),
                    runner=runner,
                )

            self.assertIn(["/usr/bin/rustc", "+beta", "--version"], calls)
            self.assertIn(["/usr/bin/cargo", "+beta", "--version"], calls)
            self.assertIn([
                "/usr/bin/cargo", "+beta", "metadata", "--locked",
                "--no-deps", "--format-version", "1",
            ], calls)
            self.assertIn([
                "/usr/bin/rustup", "target", "list", "--toolchain", "beta", "--installed",
            ], calls)
            self.assertEqual(reporter.errors, 0)

    def test_check_macos_resolves_python_and_openssl_from_homebrew_formulas(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            python = root / "opt" / "python" / "bin" / "python3"
            openssl = root / "opt" / "openssl@3" / "bin" / "openssl"
            python.parent.mkdir(parents=True)
            openssl.parent.mkdir(parents=True)
            python.touch()
            openssl.touch()
            python.chmod(0o755)
            openssl.chmod(0o755)
            calls = []

            def runner(arguments, **kwargs):
                arguments = list(arguments)
                calls.append(arguments)
                if arguments == ["/opt/homebrew/bin/brew", "--prefix", "python"]:
                    return subprocess.CompletedProcess(arguments, 0, str(python.parent.parent), "")
                if arguments == ["/opt/homebrew/bin/brew", "--prefix", "openssl@3"]:
                    return subprocess.CompletedProcess(arguments, 0, str(openssl.parent.parent), "")
                if arguments == [str(python), "--version"]:
                    return subprocess.CompletedProcess(arguments, 0, "Python 3.14.2", "")
                if arguments == [str(openssl), "version"]:
                    return subprocess.CompletedProcess(arguments, 0, "OpenSSL 3.5.0", "")
                return subprocess.CompletedProcess(arguments, 0, "", "")

            settings = {
                "formulas": {"python": {}, "openssl@3": {}},
                "xcode_required": False,
                "xcode_validation_command": None,
                "playwright": None,
                "rust_targets": [],
            }
            with patch.object(module, "macos_environment_settings", return_value=settings):
                reporter = module.Reporter(output=lambda message: None)
                module.check_macos(
                    root,
                    "arm64",
                    reporter,
                    project_document={},
                    which=lambda name: "/opt/homebrew/bin/brew" if name == "brew" else None,
                    runner=runner,
                )

            self.assertIn(["/opt/homebrew/bin/brew", "--prefix", "python"], calls)
            self.assertIn(["/opt/homebrew/bin/brew", "--prefix", "openssl@3"], calls)
            self.assertIn([str(python), "--version"], calls)
            self.assertIn([str(openssl), "version"], calls)
            self.assertEqual(reporter.errors, 0)

    def test_check_macos_uses_declared_xcode_validation_command(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            developer_dir = root / "Xcode.app" / "Contents" / "Developer"
            executable = developer_dir / "usr" / "bin" / "xcodebuild"
            executable.parent.mkdir(parents=True)
            executable.touch()
            calls = []
            settings = {
                "formulas": {},
                "xcode_required": True,
                "xcode_validation_command": "custom-xcode-select --developer-dir",
                "playwright": None,
                "rust_targets": [],
            }

            def runner(arguments, **kwargs):
                calls.append(arguments)
                return subprocess.CompletedProcess(arguments, 0, str(developer_dir), "")

            with patch.object(module, "macos_environment_settings", return_value=settings):
                module.check_macos(
                    root,
                    "x86_64",
                    module.Reporter(output=lambda message: None),
                    project_document={},
                    which=lambda name: "/opt/tools/custom-xcode-select" if name == "custom-xcode-select" else None,
                    runner=runner,
                )

            self.assertEqual(calls, [["/opt/tools/custom-xcode-select", "--developer-dir"]])

    def test_check_macos_skips_xcode_when_configuration_does_not_require_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            settings = {
                "formulas": {},
                "xcode_required": False,
                "xcode_validation_command": None,
                "playwright": None,
                "rust_targets": [],
            }
            with patch.object(module, "macos_environment_settings", return_value=settings), \
                 patch.object(module, "run_optional_command") as runner:
                reporter = module.Reporter(output=lambda message: None)
                module.check_macos(
                    Path(temporary),
                    "x86_64",
                    reporter,
                    project_document={},
                    which=lambda name: None,
                    runner=None,
                )
            runner.assert_not_called()
            self.assertEqual(reporter.errors, 0)

    def test_python_314_formula_uses_bottle_on_intel_when_no_policy_declared(self):
        self.assertEqual(
            module.brew_formula_command(
                "python@3.14", installed=False, architecture="x86_64", formula_policy={}
            ),
            ["brew", "install", "--formula", "python@3.14"],
        )

    def test_macos_playwright_settings_resolve_dedicated_virtualenv(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = {
                "schema_version": 2,
                "execution": {
                    "environment": {
                        "platform": {
                            "macos": {
                                "targets": {
                                    "web": {
                                        "modules": {
                                            "playwright": {
                                                "enabled": True,
                                                "python_minimum": "3.14.0",
                                                "python_formula": "python@3.14",
                                                "python_executable": "python3.14",
                                                "virtualenv": "build/macos/web-e2e-venv",
                                                "packages": ["playwright"],
                                                "browsers": ["chromium"],
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            (root / "project.json").write_text(json.dumps(project), encoding="utf-8")
            settings = module.macos_playwright_settings(root)
            self.assertIsNotNone(settings)
            self.assertEqual(
                settings["virtualenv"], root / "build/macos/web-e2e-venv"
            )
            self.assertEqual(settings["python_executable"], "python3.14")

    def test_macos_playwright_settings_reject_virtualenv_outside_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = {
                "schema_version": 2,
                "execution": {
                    "environment": {
                        "platform": {
                            "macos": {
                                "targets": {
                                    "web": {
                                        "modules": {
                                            "playwright": {
                                                "enabled": True,
                                                "python_minimum": "3.14.0",
                                                "python_formula": "python@3.14",
                                                "python_executable": "python3.14",
                                                "virtualenv": "../outside",
                                                "packages": ["playwright"],
                                                "browsers": ["chromium"],
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            (root / "project.json").write_text(json.dumps(project), encoding="utf-8")
            with self.assertRaisesRegex(module.UpdateEnvironmentError, "rimanere nella repository"):
                module.macos_playwright_settings(root)

    def _playwright_project(self, root: Path) -> dict:
        return {
            "schema_version": 2,
            "execution": {
                "environment": {
                    "platform": {
                        "macos": {
                            "targets": {
                                "web": {
                                    "modules": {
                                        "playwright": {
                                            "enabled": True,
                                            "python_minimum": "3.14.0",
                                            "python_formula": "python@3.14",
                                            "python_executable": "python3.14",
                                            "virtualenv": "build/macos/web-e2e-venv",
                                            "packages": ["playwright"],
                                            "browsers": ["chromium"],
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            },
        }

    def test_update_playwright_creates_missing_virtualenv_and_installs_missing_browser(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = self._playwright_project(root)
            python = root / "homebrew" / "bin" / "python3.14"
            python.parent.mkdir(parents=True)
            python.touch()
            virtualenv_python = root / "build/macos/web-e2e-venv/bin/python"
            commands = []

            def successful_command(command, **kwargs):
                commands.append(command)
                if command[:3] == ["/opt/homebrew/bin/brew", "--prefix", "python@3.14"]:
                    return subprocess.CompletedProcess(command, 0, str(python.parent.parent), "")
                if "-m" in command and "venv" in command:
                    virtualenv_python.parent.mkdir(parents=True, exist_ok=True)
                    virtualenv_python.touch()
                if "pip" in command and "list" in command and "--outdated" in command:
                    return subprocess.CompletedProcess(command, 0, "[]", "")
                if "pip" in command and "list" in command:
                    return subprocess.CompletedProcess(
                        command, 0,
                        '[{"name":"playwright","version":"1.0"},{"name":"pip","version":"25.0"}]',
                        "",
                    )
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch.object(module, "_python_version_at_least", return_value=True):
                with patch.object(module, "run_required_command", side_effect=successful_command) as run:
                    with patch.object(module, "check_playwright", side_effect=[False, True]):
                        module.update_playwright(
                            root,
                            which=lambda name: "/opt/homebrew/bin/brew",
                            runner=None,
                            reporter=module.Reporter(output=lambda message: None),
                            project_document=project,
                        )

            calls = [call.args[0] for call in run.call_args_list]
            self.assertIn([
                str(python), "-m", "venv", "--clear",
                str(root / "build/macos/web-e2e-venv"),
            ], calls)
            self.assertFalse(any(
                call[0] == str(virtualenv_python) and "-m" in call and "pip" in call and "install" in call
                for call in calls
            ))
            self.assertIn([
                str(virtualenv_python), "-m", "playwright", "install", "chromium",
            ], calls)

    def test_update_playwright_reuses_compliant_environment_without_reinstalling(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = self._playwright_project(root)
            python = root / "homebrew" / "bin" / "python3.14"
            python.parent.mkdir(parents=True)
            python.touch()
            virtualenv_python = root / "build/macos/web-e2e-venv/bin/python"
            virtualenv_python.parent.mkdir(parents=True)
            virtualenv_python.touch()
            base_prefix = "/opt/homebrew/Cellar/python@3.14/3.14.2/Frameworks/Python.framework/Versions/3.14"
            optional_calls = []

            def optional(command, **kwargs):
                optional_calls.append(command)
                if command[0] == str(virtualenv_python):
                    return subprocess.CompletedProcess(command, 0, base_prefix + "\n", "")
                if command[0] == str(python):
                    return subprocess.CompletedProcess(command, 0, base_prefix + "\n", "")
                return subprocess.CompletedProcess(command, 0, "", "")

            required_calls = []
            def required(command, **kwargs):
                required_calls.append(command)
                if command[:3] == ["/opt/homebrew/bin/brew", "--prefix", "python@3.14"]:
                    return subprocess.CompletedProcess(command, 0, str(python.parent.parent), "")
                if command[0] == str(python) and "-c" in command:
                    return subprocess.CompletedProcess(command, 0, base_prefix + "\n", "")
                if "pip" in command and "list" in command and "--outdated" in command:
                    return subprocess.CompletedProcess(command, 0, "[]", "")
                if "pip" in command and "list" in command:
                    return subprocess.CompletedProcess(
                        command, 0,
                        '[{"name":"playwright","version":"1.0"},{"name":"pip","version":"25.0"}]',
                        "",
                    )
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch.object(module, "_python_version_at_least", return_value=True):
                with patch.object(module, "run_optional_command", side_effect=optional):
                    with patch.object(module, "run_required_command", side_effect=required):
                        with patch.object(module, "check_playwright", return_value=True) as check:
                            module.update_playwright(
                                root,
                                which=lambda name: "/opt/homebrew/bin/brew",
                                runner=None,
                                reporter=module.Reporter(output=lambda message: None),
                                project_document=project,
                            )

            self.assertEqual(len(check.call_args_list), 1)
            self.assertEqual(len(required_calls), 4)
            self.assertFalse(any("venv" in command for command in required_calls))
            self.assertFalse(any("install" in command for command in required_calls))
            self.assertTrue(any("pip" in command and "list" in command for command in required_calls + optional_calls))

    def test_playwright_package_inventory_updates_only_missing_or_outdated_packages(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            python = root / "venv/bin/python"
            calls = []
            def required(command, **kwargs):
                calls.append(command)
                if "--outdated" in command:
                    return subprocess.CompletedProcess(command, 0, '[{"name":"playwright","version":"1","latest_version":"2"}]', "")
                return subprocess.CompletedProcess(command, 0, '[{"name":"playwright","version":"1"},{"name":"pip","version":"1"}]', "")
            with patch.object(module, "run_required_command", side_effect=required):
                selected = module._playwright_packages_to_update(
                    python, ["playwright", "other-package"], root=root, runner=None
                )
            self.assertEqual(selected, ("playwright", "other-package"))
            self.assertEqual(len(calls), 2)

    def test_other_formulas_use_homebrew_bottles(self):
        self.assertEqual(
            module.brew_formula_command("python", installed=False, architecture="x86_64"),
            ["brew", "install", "--formula", "python"],
        )
        self.assertEqual(
            module.brew_formula_command("bash", installed=False, architecture="arm64"),
            ["brew", "install", "--formula", "bash"],
        )

    def test_parses_rust_and_bash_version_strings(self):
        self.assertEqual(module.parse_version("rustc 1.95.0 (abc123)"), (1, 95, 0))
        self.assertEqual(module.parse_version("GNU bash, version 5.2.37(1)-release"), (5, 2, 37))
        self.assertIsNone(module.parse_version("version unknown"))

    def test_compares_versions_numerically(self):
        self.assertTrue(module.version_at_least("5.2.0", "4.0.0"))
        self.assertFalse(module.version_at_least("5.9.0", "5.10.0"))
        self.assertTrue(module.version_at_least("1.10.0", "1.9.9"))

    def test_extension_command_installs_missing_extension_at_marketplace_version(self):
        self.assertEqual(
            module.extension_install_command("openai.chatgpt", None, "1.2.3"),
            ["code", "--install-extension", "openai.chatgpt@1.2.3"],
        )

    def test_extension_command_installs_missing_extension_without_marketplace_version(self):
        self.assertEqual(
            module.extension_install_command("openai.chatgpt", None, None),
            ["code", "--install-extension", "openai.chatgpt"],
        )

    def test_extension_command_updates_only_outdated_extension(self):
        self.assertEqual(
            module.extension_install_command("openai.chatgpt", "1.2.2", "1.2.3"),
            ["code", "--install-extension", "openai.chatgpt@1.2.3"],
        )
        self.assertIsNone(
            module.extension_install_command("openai.chatgpt", "1.2.3", "1.2.3")
        )
        self.assertIsNone(
            module.extension_install_command("openai.chatgpt", "1.2.4", "1.2.3")
        )

    def test_extension_with_unverifiable_marketplace_version_is_left_unchanged(self):
        self.assertIsNone(
            module.extension_install_command("openai.chatgpt", "1.2.3", None)
        )

    def test_run_required_command_raises_with_output_on_failure(self):
        def runner(command, **kwargs):
            return subprocess.CompletedProcess(command, 7, "", "brew unavailable")

        with self.assertRaisesRegex(module.UpdateEnvironmentError, "brew unavailable"):
            module.run_required_command(
                ["brew", "update"],
                cwd=Path("/tmp/Ciao-GUI"),
                runner=runner,
                label="Aggiornamento Homebrew",
            )

    def test_run_required_command_returns_completed_result(self):
        expected = subprocess.CompletedProcess(["git", "--version"], 0, "git version 2.0", "")

        def runner(command, **kwargs):
            return expected

        self.assertIs(
            module.run_required_command(
                ["git", "--version"],
                cwd=Path("/tmp/Ciao-GUI"),
                runner=runner,
                label="Git",
            ),
            expected,
        )


if __name__ == "__main__":
    unittest.main()
