"""Test unitari per selezione, diagnostica e dispatch di update-environment."""

from __future__ import annotations

import contextlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import ANY, MagicMock, call, patch

SCRIPT = Path(__file__).resolve().parents[1] / "update-environment.py"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "params.test.json"

SPEC = importlib.util.spec_from_file_location("update_environment", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class UpdateEnvironmentTests(unittest.TestCase):
    def setUp(self) -> None:
        MODULE.SILENT = False
        MODULE.apply_shared_settings(MODULE.load_project_config(MODULE.ROOT))

    def fixture_config(self) -> dict:
        return json.loads(FIXTURE.read_text(encoding="utf-8"))

    def example_config(self) -> dict:
        return json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))["execution"]["environment"]

    def write_config(self, config: dict) -> Path:
        temporary = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".json", delete=False)
        if isinstance(config, dict) and "platform" in config:
            project_document = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
            project_document["execution"]["environment"] = config
            config = project_document
        json.dump(config, temporary)
        temporary.close()
        self.addCleanup(Path(temporary.name).unlink, missing_ok=True)
        return Path(temporary.name)

    def invoke_main(self, config: dict, *targets: str, extra: tuple[str, ...] = ()):
        path = self.write_config(config)
        arguments = ["--platform", "linux", "--target", *targets, "-c", str(path), *extra]
        output = __import__("io").StringIO()
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_environment", return_value=True) as diagnostic, \
             patch.object(MODULE, "apply_selected") as apply, \
             contextlib.redirect_stdout(output):
            code = MODULE.main(arguments)
        return code, output.getvalue(), diagnostic, apply

    def test_shared_project_settings_do_not_pin_toolchain_releases(self):
        project = MODULE.load_project_config(MODULE.ROOT)
        MODULE.apply_shared_settings(project)
        self.assertEqual(MODULE.EXTENSIONS, MODULE.load_vscode_extensions(MODULE.ROOT))
        shared = project["execution"]["environment"]["shared"]
        self.assertNotIn("vscode_extensions", shared)
        self.assertEqual(shared["android_min_sdk"], "26")
        self.assertNotIn("android_ndk_version", shared)
        self.assertNotIn("android_platform", shared)
        self.assertNotIn("android_build_tools_version", shared)
        self.assertNotIn("gradle_version", shared)
        self.assertNotIn("gradle_sha256", shared)

    def test_alternate_config_loads_without_canonical_project_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "Ciao-GUI"
            root.mkdir()
            (root / ".git").mkdir()
            vscode_dir = root / ".vscode"
            vscode_dir.mkdir()
            (vscode_dir / "extensions.json").write_text(
                json.dumps({"recommendations": ["publisher.test"]}),
                encoding="utf-8",
            )
            project = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))
            alternate = root / "project-test.json"
            alternate.write_text(json.dumps(project), encoding="utf-8")
            output = __import__("io").StringIO()
            with patch.object(MODULE, "ROOT", root), \
                 patch.object(MODULE.platform, "system", return_value="Linux"), \
                 patch.object(MODULE, "check_environment", return_value=True), \
                 patch.object(MODULE, "apply_selected"), \
                 contextlib.redirect_stdout(output):
                code = MODULE.main([
                    "--platform", "linux", "--target", "desktop", "-c", str(alternate)
                ])
            self.assertEqual(code, 0)
            self.assertNotIn("Traceback", output.getvalue())

    def test_cli_uses_c_and_rejects_legacy_path(self):
        args = MODULE.parse_arguments([
            "--platform", "linux", "--target", "desktop", "-c", "project-test.json"
        ])
        self.assertEqual(args.config_path, "project-test.json")
        with self.assertRaises(SystemExit):
            MODULE.parse_arguments([
                "--platform", "linux", "--target", "desktop", "-path", "params.json"
            ])

    def test_order_automatico(self):
        order = MODULE.resolve_target_order(self.example_config()["platform"]["linux"]["targets"])
        self.assertEqual(order, ("common", "desktop", "web", "android"))

    def test_order_esplicito(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["orders"] = ["common", "android", "desktop", "web"]
        order = MODULE.resolve_target_order(config["platform"]["linux"]["targets"])
        self.assertEqual(order, ("common", "android", "desktop", "web"))

    def test_rifiuta_orders_non_oggetto(self):
        with self.assertRaises(MODULE.ConfigError):
            MODULE.resolve_target_order(None)

    def test_rifiuta_orders_non_lista(self):
        targets = self.example_config()["platform"]["linux"]["targets"]
        targets["orders"] = "common"
        with self.assertRaisesRegex(MODULE.ConfigError, "deve essere un elenco"):
            MODULE.resolve_target_order(targets)

    def test_rifiuta_ordine_con_duplicati(self):
        targets = self.example_config()["platform"]["linux"]["targets"]
        targets["orders"] = ["common", "desktop", "desktop", "web", "android"]
        with self.assertRaisesRegex(MODULE.ConfigError, "duplicati"):
            MODULE.resolve_target_order(targets)

    def test_rifiuta_gruppo_non_riconosciuto(self):
        targets = self.example_config()["platform"]["linux"]["targets"]
        targets["orders"] = ["common", "desktop", "web", "android", "mobile"]
        with self.assertRaisesRegex(MODULE.ConfigError, "non riconosciuti"):
            MODULE.resolve_target_order(targets)

    def test_rifiuta_gruppo_omesso_dall_ordine(self):
        targets = self.example_config()["platform"]["linux"]["targets"]
        targets["orders"] = ["common", "desktop"]
        with self.assertRaisesRegex(MODULE.ConfigError, "non inclusi"):
            MODULE.resolve_target_order(targets)

    def test_rifiuta_common_non_primo(self):
        targets = self.example_config()["platform"]["linux"]["targets"]
        targets["orders"] = ["desktop", "common", "web", "android"]
        with self.assertRaisesRegex(MODULE.ConfigError, "common.*primo"):
            MODULE.resolve_target_order(targets)

    def test_rifiuta_configurazione_senza_linux(self):
        with self.assertRaisesRegex(MODULE.ConfigError, "platform.linux"):
            MODULE.validate_config({"platform": {"macos": {}}})

    def test_rifiuta_gruppo_target_non_oggetto(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["desktop"] = "invalid"
        with self.assertRaisesRegex(MODULE.ConfigError, "deve essere un oggetto"):
            MODULE.validate_config(config)

    def test_rifiuta_modulo_non_oggetto(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["desktop"]["modules"]["apt"] = "invalid"
        with self.assertRaisesRegex(MODULE.ConfigError, "deve essere un oggetto"):
            MODULE.validate_config(config)

    def test_rifiuta_enabled_non_booleano(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["common"]["modules"]["apt"]["enabled"] = "yes"
        with self.assertRaisesRegex(MODULE.ConfigError, "deve essere true oppure false"):
            MODULE.validate_config(config)

    def test_rifiuta_enabled_annidato_non_booleano(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["common"]["modules"]["executables"]["rust"]["enabled"] = "yes"
        with self.assertRaisesRegex(MODULE.ConfigError, "deve essere true oppure false"):
            MODULE.validate_config(config)

    def test_rifiuta_modulo_non_elencato(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["common"]["modules"]["orders"].append("missing")
        with self.assertRaisesRegex(MODULE.ConfigError, "Moduli non riconosciuti"):
            MODULE.validate_config(config)

    def test_rifiuta_target_sconosciuto(self):
        config = self.example_config()
        order = MODULE.validate_config(config)
        with self.assertRaisesRegex(MODULE.ConfigError, "Target non riconosciuto"):
            MODULE.select_modules(config, order, ["missing"])

    def test_rifiuta_target_duplicato(self):
        config = self.example_config()
        order = MODULE.validate_config(config)
        with self.assertRaisesRegex(MODULE.ConfigError, "duplicati"):
            MODULE.select_modules(config, order, ["desktop", "desktop"])

    def test_common_incluso_una_sola_volta_prima_dei_target(self):
        config = self.example_config()
        order = MODULE.validate_config(config)
        selected = MODULE.select_modules(config, order, ["desktop", "web", "android"])
        names = [(group, name) for group, name, _ in selected]
        self.assertEqual(names[:4], [
            ("common", "apt"), ("common", "executables"),
            ("common", "components"), ("common", "vscode"),
        ])
        self.assertEqual(names.count(("common", "apt")), 1)
        self.assertEqual(names[4:], [
            ("desktop", "apt"), ("web", "rust"), ("web", "cargo"),
            ("web", "python"), ("android", "apt"), ("android", "rust"),
            ("android", "sdk"), ("android", "gradle"),
        ])

    def test_target_disabilitato_non_seleziona_common(self):
        config = self.fixture_config()
        order = MODULE.validate_config(config)
        selected = MODULE.select_modules(config, order, ["web"])
        self.assertEqual(selected, [])

    def test_piattaforma_disabilitata_non_seleziona_moduli(self):
        config = self.example_config()
        config["platform"]["linux"]["enabled"] = False
        order = MODULE.validate_config(config)
        self.assertEqual(MODULE.select_modules(config, order, ["desktop"]), [])

    def test_modulo_disabilitato_escluso(self):
        config = self.example_config()
        config["platform"]["linux"]["targets"]["common"]["modules"]["apt"]["enabled"] = False
        order = MODULE.validate_config(config)
        selected = MODULE.select_modules(config, order, ["desktop"])
        self.assertNotIn(("common", "apt"), [(g, n) for g, n, _ in selected])

    def test_main_esegue_diagnostica_iniziale_e_finale_e_dispatch(self):
        code, output, diagnostic, apply = self.invoke_main(self.example_config(), "desktop", "web", "android")
        self.assertEqual(code, 0)
        self.assertIn("Piattaforma: linux", output)
        self.assertIn("Target: desktop, web, android", output)
        expected_packages = [
            "build-essential", "pkg-config", "git", "curl", "python3", "python3-pip",
            "libx11-xcb-dev", "xinput", "libxcursor-dev", "libxkbcommon-x11-dev",
            "libx11-dev", "libwayland-dev", "libxkbcommon-dev", "libfontconfig-dev",
            "default-jdk", "unzip",
        ]
        self.assertEqual(diagnostic.call_args_list, [
            call(strict=False, selected_targets={"desktop", "web", "android"}, apt_packages=expected_packages, selected_modules=ANY),
            call(strict=True, selected_targets={"desktop", "web", "android"}, apt_packages=expected_packages, selected_modules=ANY),
        ])
        selected = apply.call_args.args[0]
        self.assertEqual([name for group, name, _ in selected].count("apt"), 3)

    def test_main_check_only_non_esegue_aggiornamenti(self):
        code, _, diagnostic, apply = self.invoke_main(
            self.example_config(), "desktop", extra=("--check-only",)
        )
        self.assertEqual(code, 0)
        diagnostic.assert_called_once_with(
            strict=True,
            selected_targets={"desktop"},
            apt_packages=[
                "build-essential", "pkg-config", "git", "curl", "python3", "python3-pip",
                "libx11-xcb-dev", "xinput", "libxcursor-dev", "libxkbcommon-x11-dev",
                "libx11-dev", "libwayland-dev", "libxkbcommon-dev", "libfontconfig-dev",
            ],
            selected_modules=ANY,
        )
        apply.assert_not_called()

    def test_main_silent_sopprime_output_ordinario(self):
        code, output, _, _ = self.invoke_main(
            self.example_config(), "desktop", extra=("--silent",)
        )
        self.assertEqual(code, 0)
        self.assertEqual(output, "")

    def test_main_ctrl_c_restituisce_130_senza_traceback(self):
        path = self.write_config(self.example_config())
        output = __import__("io").StringIO()
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_environment", return_value=True), \
             patch.object(MODULE, "apply_selected", side_effect=KeyboardInterrupt), \
             contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = MODULE.main([
                "--platform", "linux", "--target", "desktop", "-c", str(path)
            ])
        self.assertEqual(code, 130)
        self.assertIn("Ctrl+C", output.getvalue())
        self.assertNotIn("Traceback", output.getvalue())

    def test_main_rifiuta_target_sconosciuto(self):
        path = self.write_config(self.example_config())
        output = __import__("io").StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = MODULE.main(["--platform", "linux", "--target", "missing", "-c", str(path)])
        self.assertEqual(code, 2)
        self.assertIn("Target non riconosciuto", output.getvalue())

    def test_main_rifiuta_radice_json_non_oggetto(self):
        path = self.write_config([])
        output = __import__("io").StringIO()
        with contextlib.redirect_stderr(output):
            code = MODULE.main(["--platform", "linux", "--target", "desktop", "-c", str(path)])
        self.assertEqual(code, 2)
        self.assertIn("radice", output.getvalue())

    def test_diagnostics_respect_nested_enabled_flags(self):
        selected = [
            ("common", "executables", {"python": {"minimum_version": "3.11.0"}}),
            ("common", "components", {"rust": {
                "enabled": False, "toolchain": "stable", "items": ["rustfmt", "clippy"],
            }}),
            ("common", "vscode", {}),
            ("web", "cargo", {"trunk": {"enabled": False}}),
            ("web", "python", {"playwright": {"enabled": False}}),
            ("android", "gradle", {}),
        ]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python", return_value=(3, 11, 0)), \
             patch.object(MODULE, "check_linux", return_value=True) as linux, \
             patch.object(MODULE, "check_rust", return_value=True) as rust, \
             patch.object(MODULE, "check_playwright") as playwright:
            result = MODULE.check_environment(
                strict=True,
                selected_targets={"web", "android"},
                apt_packages=[],
                selected_modules=selected,
            )
        self.assertTrue(result)
        linux.assert_called_once_with(
            strict=True,
            selected_targets={"web", "android"},
            apt_packages=[],
            check_android_sdk=False,
            check_gradle=True,
            gradle_module={},
            jdk_minimum_major=None,
        )
        rust.assert_called_once_with(
            strict=True,
            check_components=False,
            check_trunk=False,
            check_vscode=True,
            rust_targets=[],
            rust_toolchain="stable",
            rust_components=("rustfmt", "clippy"),
            trunk_minimum_version=None,
        )
        playwright.assert_not_called()

    def test_rustup_toolchain_matches_configured_channel_exactly(self):
        self.assertTrue(MODULE.rustup_toolchain_matches(
            "stable-x86_64-unknown-linux-gnu (default)", "stable"
        ))
        self.assertTrue(MODULE.rustup_toolchain_matches(
            "beta-x86_64-unknown-linux-gnu", "beta"
        ))
        self.assertFalse(MODULE.rustup_toolchain_matches(
            "unstable-x86_64-unknown-linux-gnu", "stable"
        ))
        self.assertFalse(MODULE.rustup_toolchain_matches(
            "stable-x86_64-unknown-linux-gnu", "beta"
        ))

    def test_check_environment_passes_configured_rust_channel_components_and_targets(self):
        selected = [
            ("common", "executables", {"python": {"minimum_version": "3.11.0"}}),
            ("common", "components", {"rust": {
                "enabled": True,
                "toolchain": "beta",
                "update": {"command": "rustup update beta"},
                "items": ["rustfmt", "clippy"],
            }}),
            ("web", "rust", {"targets": ["wasm32-unknown-unknown"]}),
        ]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python", return_value=(3, 12, 0)), \
             patch.object(MODULE, "check_linux", return_value=True), \
             patch.object(MODULE, "check_rust", return_value=True) as rust:
            result = MODULE.check_environment(
                strict=True,
                selected_targets={"web"},
                apt_packages=[],
                selected_modules=selected,
            )
        self.assertTrue(result)
        rust.assert_called_once_with(
            strict=True,
            check_components=True,
            check_trunk=False,
            check_vscode=False,
            rust_targets=["wasm32-unknown-unknown"],
            rust_toolchain="beta",
            rust_components=("rustfmt", "clippy"),
            trunk_minimum_version=None,
        )

    def test_check_rust_uses_configured_toolchain_for_components_and_targets(self):
        calls = []

        def fake_command(arguments, **kwargs):
            arguments = list(arguments)
            calls.append(arguments)
            if arguments == ["rustup", "show", "active-toolchain"]:
                return subprocess.CompletedProcess(arguments, 0, "beta-x86_64-unknown-linux-gnu (default)", "")
            if arguments[:3] == ["rustup", "component", "list"]:
                return subprocess.CompletedProcess(arguments, 0, "rustfmt-x86_64-unknown-linux-gnu\nclippy-x86_64-unknown-linux-gnu\n", "")
            if arguments[:3] == ["rustup", "target", "list"]:
                return subprocess.CompletedProcess(arguments, 0, "wasm32-unknown-unknown\n", "")
            if arguments == ["rustc", "+beta", "--version"]:
                return subprocess.CompletedProcess(arguments, 0, "rustc 1.101.0", "")
            if arguments == ["cargo", "+beta", "--version"]:
                return subprocess.CompletedProcess(arguments, 0, "cargo 1.101.0", "")
            if arguments == ["cargo", "+beta", "metadata", "--locked", "--no-deps", "--format-version", "1"]:
                return subprocess.CompletedProcess(arguments, 0, "{}", "")
            return subprocess.CompletedProcess(arguments, 0, "", "")

        with patch.object(MODULE, "has", return_value=True), \
             patch.object(MODULE, "command", side_effect=fake_command):
            result = MODULE.check_rust(
                strict=True,
                check_components=True,
                check_trunk=False,
                check_vscode=False,
                rust_targets=["wasm32-unknown-unknown"],
                rust_toolchain="beta",
                rust_components=("rustfmt", "clippy"),
            )
        self.assertTrue(result)
        self.assertIn(
            ["rustup", "component", "list", "--toolchain", "beta", "--installed"],
            calls,
        )
        self.assertIn(["rustc", "+beta", "--version"], calls)
        self.assertIn(["cargo", "+beta", "--version"], calls)
        self.assertIn(
            ["cargo", "+beta", "metadata", "--locked", "--no-deps", "--format-version", "1"],
            calls,
        )
        self.assertIn(
            ["rustup", "target", "list", "--toolchain", "beta", "--installed"],
            calls,
        )

    def test_check_python_uses_the_configured_minimum(self):
        with patch.object(MODULE.sys, "version_info", (3, 12, 4)):
            self.assertEqual(MODULE.check_python("3.11.0"), (3, 12, 4))
            self.assertIsNone(MODULE.check_python("3.13.0"))

    def test_check_python_rejects_an_invalid_minimum(self):
        for value in ("", "3", "3.x", "3.11.0-beta"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(MODULE.ConfigError, "minimum_version"):
                    MODULE.check_python(value)

    def test_check_environment_reads_python_minimum_from_common_executables(self):
        selected = [
            ("common", "executables", {"python": {"minimum_version": "3.12.0"}}),
        ]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python", return_value=(3, 12, 0)) as python, \
             patch.object(MODULE, "check_linux", return_value=True), \
             patch.object(MODULE, "check_rust", return_value=True):
            result = MODULE.check_environment(
                strict=True,
                selected_targets={"desktop"},
                apt_packages=[],
                selected_modules=selected,
            )
        self.assertTrue(result)
        python.assert_called_once_with("3.12.0")

    def test_check_environment_rejects_a_missing_python_minimum(self):
        selected = [("common", "executables", {"python": {}})]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python") as python:
            with self.assertRaisesRegex(MODULE.ConfigError, "minimum_version"):
                MODULE.check_environment(
                    strict=True,
                    selected_targets={"desktop"},
                    apt_packages=[],
                    selected_modules=selected,
                )
        python.assert_not_called()

    def test_cargo_minimum_rust_version_reports_missing_tomllib(self):
        with patch.object(MODULE, "tomllib", None):
            with self.assertRaisesRegex(MODULE.ConfigError, "tomllib"):
                MODULE.cargo_minimum_rust_version()

    def test_jdk_versions_compatible_uses_the_declared_minimum(self):
        self.assertTrue(MODULE.jdk_versions_compatible(21, 21, 17))
        self.assertFalse(MODULE.jdk_versions_compatible(17, 17, 21))
        self.assertFalse(MODULE.jdk_versions_compatible(21, 17, 17))

    def test_android_sdk_jdk_minimum_is_read_from_project_config(self):
        selected = [
            ("common", "executables", {"python": {"minimum_version": "3.11.0"}}),
            ("android", "sdk", {"jdk": {"minimum_major_version": 21}}),
        ]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python", return_value=(3, 11, 0)), \
             patch.object(MODULE, "check_linux", return_value=True) as linux, \
             patch.object(MODULE, "check_rust", return_value=True):
            result = MODULE.check_environment(
                strict=True,
                selected_targets={"android"},
                apt_packages=[],
                selected_modules=selected,
            )
        self.assertTrue(result)
        linux.assert_called_once_with(
            strict=True,
            selected_targets={"android"},
            apt_packages=[],
            check_android_sdk=True,
            check_gradle=False,
            gradle_module=None,
            jdk_minimum_major=21,
        )

    def test_android_sdk_requires_a_positive_integer_jdk_minimum(self):
        for value in (None, True, 0, "17"):
            with self.subTest(value=value):
                selected = [
                    ("common", "executables", {"python": {"minimum_version": "3.11.0"}}),
                    ("android", "sdk", {"jdk": {"minimum_major_version": value}}),
                ]
                with patch.object(MODULE.platform, "system", return_value="Linux"), \
                     patch.object(MODULE, "check_python", return_value=(3, 11, 0)), \
                     patch.object(MODULE, "check_linux") as linux:
                    with self.assertRaisesRegex(MODULE.ConfigError, "minimum_major_version"):
                        MODULE.check_environment(
                            strict=True,
                            selected_targets={"android"},
                            apt_packages=[],
                            selected_modules=selected,
                        )
                linux.assert_not_called()

    def test_gradle_paths_honor_custom_install_and_archive_directories(self):
        project = MODULE.load_project_config(MODULE.ROOT)
        MODULE.apply_shared_settings(project)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "Ciao-GUI"
            root.mkdir()
            project_document = dict(project)
            with patch.object(MODULE, "ROOT", root), patch.object(MODULE, "ACTIVE_PROJECT_DOCUMENT", project_document):
                install_root, archive_directory = MODULE.gradle_installation_paths({
                    "install_directory": "build/android/cache/custom-gradle",
                    "archive_directory": "build/android/cache/downloads",
                })
                self.assertEqual(install_root, root / "build/android/cache/custom-gradle")
                self.assertEqual(archive_directory, root / "build/android/cache/downloads")
                with self.assertRaises(MODULE.ConfigError):
                    MODULE.gradle_installation_paths({"install_directory": "../../outside", "archive_directory": "build/android/cache/downloads"})
                with self.assertRaises(MODULE.ConfigError):
                    MODULE.gradle_installation_paths({"install_directory": "build/android/cache/custom-gradle", "archive_directory": "../../outside"})
                with self.assertRaises(MODULE.ConfigError):
                    MODULE.gradle_installation_paths({"install_directory": "build/android/cache/custom-gradle"})

    def test_trunk_update_uses_configured_install_command(self):
        with patch.object(MODULE, "command") as run:
            MODULE.update_trunk({"install": {"command": "cargo +stable install --locked trunk"}})
        run.assert_called_once_with(["cargo", "+stable", "install", "--locked", "trunk"], capture=False)

    def _playwright_config(self):
        return {
            "python_minimum": "3.11",
            "packages": ["playwright"],
            "browsers": ["chromium"],
            "install_commands": [
                "python3 -m pip install --user --break-system-packages --upgrade playwright",
                "python3 -m playwright install --with-deps chromium",
            ],
        }

    def test_playwright_pip_inventory_separates_stderr_from_json(self):
        python = Path("/usr/bin/python3")
        installed_json = '[{"name":"pip","version":"26.1"},{"name":"playwright","version":"1"}]'
        outdated_json = '[{"name":"playwright","version":"1","latest_version":"2"}]'
        outputs = [
            subprocess.CompletedProcess([], 0, installed_json, "WARNING: pip diagnostic"),
            subprocess.CompletedProcess([], 0, outdated_json, "[notice] pip update available"),
        ]
        with patch.object(MODULE, "command", side_effect=outputs) as run:
            installed, outdated = MODULE._playwright_pip_inventory(python)
        self.assertEqual(installed, {"pip", "playwright"})
        self.assertEqual(outdated, {"playwright"})
        self.assertEqual(run.call_count, 2)
        self.assertTrue(all(call.kwargs.get("capture_stderr") is True for call in run.call_args_list))

    def test_playwright_reuses_global_python_without_reinstalling(self):
        outputs = [
            subprocess.CompletedProcess([], 0, '[{"name":"pip","version":"25"},{"name":"playwright","version":"1"}]'),
            subprocess.CompletedProcess([], 0, "[]"),
            subprocess.CompletedProcess([], 0, '[{"name":"pip","version":"25"},{"name":"playwright","version":"1"}]'),
            subprocess.CompletedProcess([], 0, "[]"),
        ]
        with patch.object(MODULE.sys, "executable", "/usr/bin/python3"), \
             patch.object(MODULE, "command", side_effect=outputs) as run, \
             patch.object(MODULE, "check_playwright", return_value=True) as check:
            MODULE.update_playwright(self._playwright_config())
        self.assertEqual(run.call_count, 4)
        self.assertEqual(
            {str(call.args[0][0]) for call in run.call_args_list},
            {"/usr/bin/python3"},
        )
        self.assertFalse(any("venv" in str(call.args[0]) for call in run.call_args_list))
        check.assert_called_once_with(self._playwright_config())

    def test_playwright_updates_only_outdated_package_with_global_pip(self):
        calls = []

        def runner(args, **kwargs):
            calls.append(args)
            if "--outdated" in args:
                return subprocess.CompletedProcess(args, 0, '[{"name":"playwright","version":"1","latest_version":"2"}]')
            if args[-1] == "--format=json":
                return subprocess.CompletedProcess(args, 0, '[{"name":"pip","version":"25"},{"name":"playwright","version":"1"}]')
            return subprocess.CompletedProcess(args, 0, "")

        with patch.object(MODULE.sys, "executable", "/usr/bin/python3"), \
             patch.object(MODULE, "command", side_effect=runner), \
             patch.object(MODULE, "check_playwright", return_value=True):
            MODULE.update_playwright(self._playwright_config())

        self.assertIn([
            "/usr/bin/python3", "-m", "pip", "install",
            "--user", "--break-system-packages", "--upgrade", "playwright",
        ], calls)

    def test_playwright_installs_missing_package_and_browser_with_global_python(self):
        calls = []
        inventory_count = 0

        def runner(args, **kwargs):
            nonlocal inventory_count
            calls.append(args)
            if "--outdated" in args:
                return subprocess.CompletedProcess(args, 0, "[]")
            if args[-1] == "--format=json":
                inventory_count += 1
                installed = "[]" if inventory_count == 1 else (
                    '[{"name":"pip","version":"25"},{"name":"playwright","version":"1"}]'
                )
                return subprocess.CompletedProcess(args, 0, installed)
            return subprocess.CompletedProcess(args, 0, "")

        with patch.object(MODULE.sys, "executable", "/usr/bin/python3"), \
             patch.object(MODULE, "command", side_effect=runner), \
             patch.object(MODULE, "check_playwright", side_effect=[False, True]):
            MODULE.update_playwright(self._playwright_config())

        self.assertIn([
            "/usr/bin/python3", "-m", "pip", "install",
            "--user", "--break-system-packages", "--upgrade", "playwright",
        ], calls)
        self.assertIn([
            "/usr/bin/python3", "-m", "playwright", "install",
            "--with-deps", "chromium",
        ], calls)
        self.assertFalse(any("venv" in call for call in calls))

    def test_diagnostics_use_configured_trunk_playwright_and_gradle(self):
        playwright_config = {
            "enabled": True,
            "python_minimum": "3.11",
            "packages": ["playwright"],
            "browsers": ["firefox"],
        }
        selected = [
            ("common", "executables", {"python": {"minimum_version": "3.11.0"}}),
            ("web", "cargo", {"trunk": {"enabled": True, "minimum_version": "0.23.0"}}),
            ("web", "python", {"playwright": playwright_config}),
        ]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python", return_value=(3, 14, 8)), \
             patch.object(MODULE, "check_linux", return_value=True) as linux, \
             patch.object(MODULE, "check_rust", return_value=True) as rust, \
             patch.object(MODULE, "check_playwright", return_value=True) as playwright:
            result = MODULE.check_environment(
                strict=True, selected_targets={"web"}, apt_packages=[], selected_modules=selected
            )
        self.assertTrue(result)
        linux.assert_called_once_with(
            strict=True, selected_targets={"web"}, apt_packages=[],
            check_android_sdk=False, check_gradle=False, gradle_module=None,
            jdk_minimum_major=None,
        )
        rust.assert_called_once_with(
            strict=True, check_components=False, check_trunk=True, check_vscode=False,
            rust_targets=[], rust_toolchain=None, rust_components=(),
            trunk_minimum_version="0.23.0",
        )
        playwright.assert_called_once_with(playwright_config)


    def test_command_suppresses_captured_output_in_verbose_mode_when_requested(self):
        stdout = __import__("io").StringIO()
        stderr = __import__("io").StringIO()
        completed = subprocess.CompletedProcess(
            ["sample-tool"], 0, "machine-output\n", "captured-diagnostic\n"
        )
        with patch.object(MODULE, "VERBOSE", True), \
             patch.object(MODULE, "SILENT", False), \
             patch.object(MODULE.subprocess, "run", return_value=completed), \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = MODULE.command(
                ["sample-tool"], capture_stderr=True, display_captured_output=False
            )
        self.assertEqual(result.stdout, "machine-output\n")
        self.assertEqual(result.stderr, "captured-diagnostic\n")
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "")

    def test_check_linux_uses_noninteractive_sudo_without_unprivileged_attempt(self):
        def available(name):
            return name in {"apt-get", "sudo"}

        with patch.object(MODULE, "has", side_effect=available), \
             patch.object(MODULE.os, "geteuid", return_value=1000), \
             patch.object(MODULE, "command", return_value=subprocess.CompletedProcess([], 0, "", "")) as run:
            result = MODULE.check_linux(
                strict=True,
                selected_targets=set(),
                apt_packages=[],
                check_android_sdk=False,
                check_gradle=False,
            )
        self.assertTrue(result)
        run.assert_called_once_with(["sudo", "-n", "apt-get", "check"], check=False)

    def test_check_playwright_requires_package_configuration(self):
        with self.assertRaisesRegex(MODULE.ConfigError, "packages"):
            MODULE.check_playwright({"python_minimum": "3.11", "browsers": ["chromium"]})


    def test_check_playwright_is_blocked_when_global_python_has_no_pip(self):
        with patch.object(
            MODULE, "command",
            return_value=subprocess.CompletedProcess([], 1, "", "No module named pip"),
        ) as run:
            result = MODULE.check_playwright(self._playwright_config())
        self.assertIsNone(result)
        self.assertEqual(
            run.call_args.args[0],
            [Path(MODULE.sys.executable), "-m", "pip", "--version"],
        )
        self.assertFalse(run.call_args.kwargs["display_captured_output"])

    def test_check_environment_records_playwright_as_blocked_without_pip(self):
        selected = [
            ("common", "executables", {"python": {"minimum_version": "3.11.0"}}),
            ("web", "python", {"playwright": {
                "enabled": True,
                "python_minimum": "3.11",
                "packages": ["playwright"],
                "browsers": ["chromium"],
            }}),
        ]
        with patch.object(MODULE.platform, "system", return_value="Linux"), \
             patch.object(MODULE, "check_python", return_value=(3, 14, 8)), \
             patch.object(MODULE, "check_linux", return_value=True), \
             patch.object(MODULE, "check_rust", return_value=True), \
             patch.object(MODULE, "check_playwright", return_value=None):
            result = MODULE.check_environment(
                strict=True,
                selected_targets={"web"},
                apt_packages=[],
                selected_modules=selected,
            )
        self.assertFalse(result)
        playwright = next(
            item for item in MODULE.LAST_CHECK_RESULTS
            if item["name"] == "Playwright e Chromium"
        )
        self.assertEqual(playwright["status"], "BLOCKED")
        self.assertIn("pip non disponibile", playwright["detail"])

    def test_update_playwright_requires_package_and_browser_lists(self):
        with self.assertRaisesRegex(MODULE.ConfigError, "browsers"):
            MODULE.update_playwright({
                "python_minimum": "3.11",
                "packages": ["playwright"],
            })

    def test_cargo_minimum_rust_version_comes_from_workspace_manifest(self):
        self.assertEqual(MODULE.cargo_minimum_rust_version(), (1, 95, 0, 0))


    def test_trunk_diagnostic_requires_minimum_version_from_project_config(self):
        with patch.object(MODULE, "has", return_value=False):
            with self.assertRaises(MODULE.ConfigError):
                MODULE.check_rust(
                    strict=False,
                    check_components=False,
                    check_trunk=True,
                    check_vscode=False,
                    rust_targets=[],
                    trunk_minimum_version=None,
                )

    def test_version_tuple(self):
        self.assertEqual(MODULE.version_tuple("rustc 1.95.0 (abc)"), (1, 95, 0, 0))
        self.assertIsNone(MODULE.version_tuple("version unknown"))

    def test_apt_install_usa_comando_configurato_e_pacchetti_selezionati(self):
        with patch.object(MODULE, "require"), patch.object(MODULE, "command") as run:
            MODULE.apt_install(
                ["pkg-a", "pkg-b"], update_command=("sudo", "apt-get", "update")
            )
        self.assertEqual(run.call_args_list, [
            call(["sudo", "apt-get", "update"], capture=False),
            call(["sudo", "apt-get", "install", "-y", "--no-install-recommends", "pkg-a", "pkg-b"], capture=False),
        ])

    def test_update_vscode_package_non_ripete_refresh_gia_eseguito(self):
        outputs = [
            subprocess.CompletedProcess([], 0, "installed"),
            subprocess.CompletedProcess([], 0, ""),
        ]
        with patch.object(MODULE, "require"), patch.object(MODULE, "command", side_effect=outputs) as run:
            MODULE.update_vscode_package({
                "install": {"commands": ["sudo apt-get install -y code"]},
                "update": {"commands": ["sudo apt-get install --only-upgrade -y code"]},
            }, repository_ready=True,
               apt_update_command=("sudo", "apt-get", "update"),
               refresh_indexes=False)
        self.assertEqual(run.call_args_list, [
            call(["dpkg-query", "-W", "-f=${db:Status-Status}", "code"], check=False),
            call(["sudo", "apt-get", "install", "--only-upgrade", "-y", "code"], capture=False),
        ])

    def test_configured_apt_update_command_rifiuta_azioni_diverse_da_update(self):
        self.assertEqual(
            MODULE.configured_apt_update_command({"update_command": "sudo apt-get update"}),
            ("sudo", "apt-get", "update"),
        )
        for value in ("", "apt-get update", "sudo apt update", "sudo apt-get upgrade"):
            with self.subTest(value=value), self.assertRaises(MODULE.ConfigError):
                MODULE.configured_apt_update_command({"update_command": value})

    def test_common_apt_richiede_update_command_in_project_json(self):
        config = self.example_config()
        del config["platform"]["linux"]["targets"]["common"]["modules"]["apt"]["update_command"]
        with self.assertRaisesRegex(MODULE.ConfigError, "common.modules.apt.update_command"):
            MODULE.validate_config(config)

    def test_vscode_config_non_accetta_upgrade_generale_apt(self):
        with self.assertRaisesRegex(MODULE.ConfigError, "non dichiara alcun pacchetto apt-get install"):
            MODULE.configured_apt_install_packages(
                {"commands": ["sudo apt-get upgrade -y"]}, "vscode.update"
            )

    def test_ensure_vscode_repository_configura_chiave_e_sorgente_ufficiali(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"-----BEGIN PGP PUBLIC KEY BLOCK-----\nkey\n"
        source_text = {}

        def fake_command(args, **kwargs):
            if args[0] == "dpkg":
                return subprocess.CompletedProcess(args, 0, "amd64")
            if args[0] == "gpg":
                output = Path(args[args.index("--output") + 1])
                output.write_bytes(b"dearmored-key")
            if args[0] == "sudo" and args[1] == "install" and str(args[-1]).endswith(".sources"):
                source_text["value"] = Path(args[-2]).read_text(encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, "")

        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(MODULE, "require"), \
             patch.object(MODULE, "has", return_value=True), \
             patch.object(MODULE.urllib.request, "urlopen", return_value=response) as download, \
             patch.object(MODULE, "command", side_effect=fake_command) as run:
            MODULE.ensure_vscode_repository({
                "key_url": "https://packages.microsoft.com/keys/microsoft.asc",
                "keyring": str(Path(temporary) / "microsoft.gpg"),
                "sources_file": str(Path(temporary) / "vscode.sources"),
                "uri": "https://packages.microsoft.com/repos/code",
                "suite": "stable",
                "component": "main",
                "gpg_package": "gpg",
            })

        download.assert_called_once_with("https://packages.microsoft.com/keys/microsoft.asc", timeout=30)
        self.assertIn("URIs: https://packages.microsoft.com/repos/code", source_text["value"])
        self.assertIn("Architectures: amd64", source_text["value"])
        self.assertIn("Signed-By: " + str(Path(temporary) / "microsoft.gpg"), source_text["value"])
        self.assertTrue(any(item.args[0][0] == "gpg" for item in run.call_args_list))

    def test_ensure_vscode_repository_installs_configured_gpg_package_when_missing(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"-----BEGIN PGP PUBLIC KEY BLOCK-----\nkey\n"

        def fake_command(args, **kwargs):
            if args[0] == "dpkg":
                return subprocess.CompletedProcess(args, 0, "amd64")
            if args[0] == "gpg":
                output = Path(args[args.index("--output") + 1])
                output.write_bytes(b"dearmored-key")
            return subprocess.CompletedProcess(args, 0, "")

        with tempfile.TemporaryDirectory() as temporary, \
             patch.object(MODULE, "require"), \
             patch.object(MODULE, "has", return_value=False), \
             patch.object(MODULE, "apt_install") as install_package, \
             patch.object(MODULE.urllib.request, "urlopen", return_value=response), \
             patch.object(MODULE, "command", side_effect=fake_command):
            MODULE.ensure_vscode_repository({
                "key_url": "https://packages.microsoft.com/keys/microsoft.asc",
                "keyring": str(Path(temporary) / "microsoft.gpg"),
                "sources_file": str(Path(temporary) / "vscode.sources"),
                "uri": "https://packages.microsoft.com/repos/code",
                "suite": "stable",
                "component": "main",
                "gpg_package": "declared-gpg-package",
            }, apt_update_command=("sudo", "apt-get", "update"))

        install_package.assert_called_once_with(
            ["declared-gpg-package"], update_command=("sudo", "apt-get", "update")
        )

    def test_ensure_vscode_repository_requires_declared_gpg_package(self):
        with patch.object(MODULE, "require"), patch.object(MODULE, "command") as run:
            with self.assertRaisesRegex(MODULE.ConfigError, "gpg_package"):
                MODULE.ensure_vscode_repository({
                    "key_url": "https://packages.microsoft.com/keys/microsoft.asc",
                    "keyring": "/tmp/microsoft.gpg",
                    "sources_file": "/tmp/vscode.sources",
                    "uri": "https://packages.microsoft.com/repos/code",
                    "suite": "stable",
                    "component": "main",
                })
        run.assert_not_called()

    def test_ensure_vscode_repository_migra_la_vecchia_sorgente_duplicata(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"-----BEGIN PGP PUBLIC KEY BLOCK-----\nkey\n"
        source_text = {}
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        keyring = Path(temporary.name) / "microsoft.gpg"
        keyring.write_bytes(b"existing-keyring")
        sources_file = Path(temporary.name) / "vscode.sources"
        legacy_file = Path(temporary.name) / "vscode.list"
        legacy_file.write_text(
            "deb [arch=amd64,arm64,armhf signed-by=" + str(keyring) +
            "] https://packages.microsoft.com/repos/code stable main\n",
            encoding="utf-8",
        )

        def fake_command(args, **kwargs):
            if args[0] == "dpkg":
                return subprocess.CompletedProcess(args, 0, "amd64")
            if args[0] == "gpg":
                output = Path(args[args.index("--output") + 1])
                output.write_bytes(b"dearmored-key")
            if args[0] == "sudo" and args[1] == "install" and str(args[-1]).endswith(".sources"):
                source_text["value"] = Path(args[-2]).read_text(encoding="utf-8")
            if args[:2] == ["sudo", "rm"]:
                Path(args[-1]).unlink()
            return subprocess.CompletedProcess(args, 0, "")

        with patch.object(MODULE, "require"), \
             patch.object(MODULE, "has", return_value=True), \
             patch.object(MODULE.urllib.request, "urlopen", return_value=response) as download, \
             patch.object(MODULE, "command", side_effect=fake_command) as run:
            MODULE.ensure_vscode_repository({
                "key_url": "https://packages.microsoft.com/keys/microsoft.asc",
                "keyring": str(keyring),
                "sources_file": str(sources_file),
                "uri": "https://packages.microsoft.com/repos/code",
                "suite": "stable",
                "component": "main",
                "gpg_package": "gpg",
            })

        download.assert_called_once_with("https://packages.microsoft.com/keys/microsoft.asc", timeout=30)
        self.assertIn("URIs: https://packages.microsoft.com/repos/code", source_text["value"])
        self.assertIn("Architectures: amd64,arm64,armhf", source_text["value"])
        self.assertIn("Signed-By: " + str(keyring), source_text["value"])
        self.assertFalse(legacy_file.exists())
        self.assertTrue(any(item.args[0][0] == "gpg" for item in run.call_args_list))
        self.assertTrue(any(item.args[0][:2] == ["sudo", "rm"] for item in run.call_args_list))
        calls = [item.args[0] for item in run.call_args_list]
        source_install = next(
            index for index, args in enumerate(calls)
            if args[:2] == ["sudo", "install"] and str(args[-1]).endswith(".sources")
        )
        legacy_remove = next(index for index, args in enumerate(calls) if args[:2] == ["sudo", "rm"])
        gpg_conversion = next(index for index, args in enumerate(calls) if args[0] == "gpg")
        self.assertLess(source_install, legacy_remove)
        self.assertLess(legacy_remove, gpg_conversion)

    def test_apply_selected_migra_vscode_prima_di_apt_update(self):
        events = []
        selected = [
            ("common", "apt", {"packages": ["curl"], "update_command": "sudo apt-get update"}),
            ("common", "executables", {
                "rust": {"enabled": False},
                "vscode": {"enabled": True, "repository": {"uri": "https://packages.microsoft.com/repos/code"}},
            }),
        ]
        with patch.object(MODULE, "ensure_vscode_repository", side_effect=lambda repository, **kwargs: events.append(("repository", kwargs))), \
             patch.object(MODULE, "apt_install", side_effect=lambda packages, **kwargs: events.append(("apt", kwargs))), \
             patch.object(MODULE, "update_vscode_package", side_effect=lambda *args, **kwargs: events.append(("package", kwargs))), \
             patch.object(MODULE, "section"):
            MODULE.apply_selected(selected)
        self.assertEqual(events, [
            ("repository", {"apt_update_command": ("sudo", "apt-get", "update")}),
            ("apt", {
                "update_command": ("sudo", "apt-get", "update"),
            }),
            ("package", {
                "repository_ready": True,
                "apt_update_command": ("sudo", "apt-get", "update"),
                "refresh_indexes": False,
            }),
        ])

    def test_update_vscode_package_aggiorna_pacchetto_installato(self):
        outputs = [
            subprocess.CompletedProcess([], 0, "installed"),
            subprocess.CompletedProcess([], 0, ""),
            subprocess.CompletedProcess([], 0, ""),
        ]
        repository = {
            "key_url": "https://packages.microsoft.com/keys/microsoft.asc",
            "keyring": "/tmp/microsoft.gpg",
            "sources_file": "/tmp/vscode.sources",
            "uri": "https://packages.microsoft.com/repos/code",
            "suite": "stable",
            "component": "main",
                "gpg_package": "gpg",
        }
        with patch.object(MODULE, "require"), \
             patch.object(MODULE, "ensure_vscode_repository") as ensure, \
             patch.object(MODULE, "command", side_effect=outputs) as run:
            MODULE.update_vscode_package({
                "repository": repository,
                "install": {"commands": ["sudo apt-get install -y code"]},
                "update": {"commands": ["sudo apt-get install --only-upgrade -y code"]},
            }, apt_update_command=("sudo", "apt-get", "update"))
        ensure.assert_called_once_with(
            repository, apt_update_command=("sudo", "apt-get", "update")
        )
        self.assertEqual(run.call_args_list, [
            call(["dpkg-query", "-W", "-f=${db:Status-Status}", "code"], check=False),
            call(["sudo", "apt-get", "update"], capture=False),
            call(["sudo", "apt-get", "install", "--only-upgrade", "-y", "code"], capture=False),
        ])

    def test_update_vscode_package_installa_pacchetto_mancante(self):
        repository = {
            "key_url": "https://packages.microsoft.com/keys/microsoft.asc",
            "keyring": "/tmp/microsoft.gpg",
            "sources_file": "/tmp/vscode.sources",
            "uri": "https://packages.microsoft.com/repos/code",
            "suite": "stable",
            "component": "main",
                "gpg_package": "gpg",
        }
        install = {"commands": ["sudo apt-get install -y code"]}
        update = {"commands": ["sudo apt-get install --only-upgrade -y code"]}
        outputs = [
            subprocess.CompletedProcess([], 0, "not-installed"),
            subprocess.CompletedProcess([], 0, ""),
            subprocess.CompletedProcess([], 0, ""),
        ]
        with patch.object(MODULE, "require"), \
             patch.object(MODULE, "ensure_vscode_repository") as ensure, \
             patch.object(MODULE, "command", side_effect=outputs) as run:
            MODULE.update_vscode_package({
                "repository": repository, "install": install, "update": update,
            }, apt_update_command=("sudo", "apt-get", "update"))
        ensure.assert_called_once_with(
            repository, apt_update_command=("sudo", "apt-get", "update")
        )
        self.assertEqual(run.call_args_list, [
            call(["dpkg-query", "-W", '-f=${db:Status-Status}', "code"], check=False),
            call(["sudo", "apt-get", "update"], capture=False),
            call(["sudo", "apt-get", "install", "-y", "code"], capture=False),
        ])

    def test_ensure_rustup_installa_se_assente_e_aggiorna(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"#!/bin/sh\nexit 0\n"
        with patch.object(MODULE, "has", side_effect=[False, True]), \
             patch.object(MODULE.urllib.request, "urlopen", return_value=response) as download, \
             patch.object(MODULE, "command") as run, \
             patch.dict(MODULE.os.environ, {"PATH": "/usr/bin"}):
            MODULE.ensure_rustup({"install": {
                "url": "https://sh.rustup.rs",
                "args": ["-y", "--profile", "minimal", "--default-toolchain", "stable", "--no-modify-path"],
            }, "update": {"command": "rustup self update"}})
        download.assert_called_once_with("https://sh.rustup.rs", timeout=30)
        self.assertEqual(run.call_args_list, [
            call(
                ["sh", "-s", "--", "-y", "--profile", "minimal",
                 "--default-toolchain", "stable", "--no-modify-path"],
                capture=False, input_text="#!/bin/sh\nexit 0\n",
            ),
            call(["rustup", "self", "update"], capture=False),
        ])

    def test_ensure_rustup_non_reinstalla_se_gia_presente(self):
        with patch.object(MODULE, "has", return_value=True), \
             patch.object(MODULE, "command") as run, \
             patch.object(MODULE.urllib.request, "urlopen") as download:
            MODULE.ensure_rustup({"update": {"command": "rustup self update"}})
        download.assert_not_called()
        run.assert_called_once_with(["rustup", "self", "update"], capture=False)

    def test_ensure_android_cli_installa_da_fonte_ufficiale_se_assente(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"#!/bin/bash\necho install\n"
        with patch.object(MODULE, "android_cli_path", side_effect=[None, "/home/test/.local/bin/android"]), \
             patch.object(MODULE.platform, "machine", return_value="x86_64"), \
             patch.object(MODULE.urllib.request, "urlopen", return_value=response) as download, \
             patch.object(MODULE, "command") as run, \
             patch.dict(MODULE.os.environ, {"PATH": "/usr/bin"}):
            result = MODULE.ensure_android_cli({
                "cli": {
                    "install": {"url": "https://dl.google.com/android/cli/latest/linux_x86_64/install.sh"},
                    "update": {"args": ["update"]},
                }
            })
        self.assertEqual(result, "/home/test/.local/bin/android")
        download.assert_called_once_with(
            "https://dl.google.com/android/cli/latest/linux_x86_64/install.sh", timeout=30
        )
        self.assertEqual(run.call_args_list, [
            call(["bash", "-s"], capture=False, input_text="#!/bin/bash\necho install\n"),
            call(["/home/test/.local/bin/android", "update"], capture=False),
        ])

    def test_ensure_android_cli_non_reinstalla_se_gia_presente(self):
        with patch.object(MODULE, "android_cli_path", return_value="/usr/bin/android"), \
             patch.object(MODULE.urllib.request, "urlopen") as download, \
             patch.object(MODULE, "command") as run:
            result = MODULE.ensure_android_cli({"cli": {
                "install": {
                    "url": "https://dl.google.com/android/cli/latest/linux_x86_64/install.sh",
                    "arm64_url": "https://dl.google.com/android/cli/latest/linux_arm64/install.sh",
                },
                "update": {"args": ["update"]},
            }})
        self.assertEqual(result, "/usr/bin/android")
        download.assert_not_called()
        run.assert_called_once_with(["/usr/bin/android", "update"], capture=False)


    def test_rustup_install_requires_configured_url_and_arguments(self):
        with patch.object(MODULE, "has", return_value=False), patch.object(MODULE, "command"):
            with self.assertRaises(MODULE.ConfigError):
                MODULE.ensure_rustup({})

    def test_android_cli_install_requires_configured_installer(self):
        with patch.object(MODULE, "android_cli_path", return_value=None):
            with self.assertRaises(MODULE.ConfigError):
                MODULE.ensure_android_cli({"cli": {"update": {"args": ["update"]}}})

    def test_android_sdk_requires_configured_default_system_image(self):
        with patch.object(MODULE, "ensure_android_cli", return_value="/usr/bin/android"), \
             patch.dict(MODULE.os.environ, {"ANDROID_HOME": "/tmp/android-sdk"}):
            with self.assertRaises(MODULE.ConfigError):
                MODULE.update_android_sdk({
                    "packages": ["cmdline-tools/latest"],
                    "system_image": {"use_avd_config_when_available": False},
                })

    def test_estrazione_gradle_ripristina_permesso_esecuzione_unix(self):
        with tempfile.TemporaryDirectory() as temporary:
            archive = Path(temporary) / "gradle-test.zip"
            destination = Path(temporary) / "extracted"
            executable = MODULE.zipfile.ZipInfo("gradle-test/bin/gradle")
            executable.create_system = 3
            executable.external_attr = (MODULE.stat.S_IFREG | 0o755) << 16
            regular = MODULE.zipfile.ZipInfo("gradle-test/README")
            regular.create_system = 3
            regular.external_attr = (MODULE.stat.S_IFREG | 0o644) << 16
            with MODULE.zipfile.ZipFile(archive, "w") as package:
                package.writestr(executable, "gradle")
                package.writestr(regular, "Gradle test")

            MODULE.extract_zip_preserving_permissions(archive, destination)

            gradle = destination / "gradle-test/bin/gradle"
            readme = destination / "gradle-test/README"
            self.assertTrue(gradle.stat().st_mode & 0o111)
            self.assertEqual(readme.stat().st_mode & 0o777, 0o644)


    def test_latest_sdk_package_selects_highest_stable_version(self):
        output = """Available packages:
  platforms/android-35    2.0    Android SDK Platform 35
  platforms/android-42.2-ext15    3.0    Android SDK Platform 37
  platforms/android-36    2.0    Android SDK Platform 36
"""
        with patch.object(MODULE, "command", return_value=subprocess.CompletedProcess([], 0, output, "")):
            self.assertEqual(
                MODULE.latest_sdk_package("/sdk/android", Path("/tmp/sdk"), "platforms/android-*"),
                "platforms/android-42.2-ext15",
            )

    def test_latest_android_system_image_prefers_latest_stable_google_apis_image(self):
        platforms = """Available packages:
  platforms/android-36  2.0  Android SDK Platform 36
  platforms/android-42.2-ext15  3.0  Android SDK Platform 37
"""
        images = """Available packages:
  system-images/android-36/google_apis/x86_64  1.0  Android 36
  system-images/android-42.2-ext15/google_apis_ps16k/x86_64  1.0  Android 37
  system-images/android-99/google_apis/x86_64  1.0  Unmatched API
  system-images/android-canary-20261209/google_apis_ps16k/x86_64  1.0  Canary
"""
        with patch.object(MODULE, "command", side_effect=[
            subprocess.CompletedProcess([], 0, platforms, ""),
            subprocess.CompletedProcess([], 0, images, ""),
        ]):
            self.assertEqual(
                MODULE.latest_android_system_image("/sdk/android", Path("/tmp/sdk")),
                "system-images/android-42.2-ext15/google_apis_ps16k/x86_64",
            )

    def test_latest_android_system_image_rejects_canary_and_preview_images(self):
        platforms = """Available packages:
  platforms/android-37  2.0  Android SDK Platform 37
"""
        images = """Available packages:
  system-images/android-canary-20261209/google_apis_ps16k/x86_64  1.0  Canary
  system-images/android-37-preview/google_apis/x86_64  1.0  Preview
"""
        with patch.object(MODULE, "command", side_effect=[
            subprocess.CompletedProcess([], 0, platforms, ""),
            subprocess.CompletedProcess([], 0, images, ""),
        ]):
            with self.assertRaisesRegex(MODULE.OperationError, "Nessuna system image stabile"):
                MODULE.latest_android_system_image("/sdk/android", Path("/tmp/sdk"))

    def test_repair_incomplete_android_platform_removes_only_partial_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            sdk = Path(temporary)
            partial = sdk / "platforms/android-37.2-ext25"
            partial.mkdir(parents=True)
            with patch.object(MODULE, "command") as run:
                repaired = MODULE.repair_incomplete_android_platform(
                    "/usr/bin/android", sdk, "platforms/android-37.2-ext25"
                )
            self.assertTrue(repaired)
            run.assert_called_once_with([
                "/usr/bin/android", f"--sdk={sdk}", "sdk", "remove",
                "platforms/android-37.2-ext25",
            ], capture=False)

    def test_repair_incomplete_android_platform_preserves_complete_or_absent_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            sdk = Path(temporary)
            complete = sdk / "platforms/android-37"
            complete.mkdir(parents=True)
            (complete / "android.jar").touch()
            with patch.object(MODULE, "command") as run:
                self.assertFalse(MODULE.repair_incomplete_android_platform(
                    "/usr/bin/android", sdk, "platforms/android-37"
                ))
                self.assertFalse(MODULE.repair_incomplete_android_platform(
                    "/usr/bin/android", sdk, "platforms/android-38"
                ))
            run.assert_not_called()

    def test_verify_android_sdk_installation_requires_real_platform_artifacts(self):
        with tempfile.TemporaryDirectory() as temporary:
            sdk = Path(temporary)
            for relative in (
                "platforms/android-37/android.jar",
                "build-tools/37.0.0/aapt2",
                "ndk/30.0.0/source.properties",
            ):
                artifact = sdk / relative
                artifact.parent.mkdir(parents=True, exist_ok=True)
                artifact.touch()
            MODULE.verify_android_sdk_installation(
                sdk, "platforms/android-37", "build-tools/37.0.0", "ndk/30.0.0"
            )
            (sdk / "platforms/android-37/android.jar").unlink()
            with self.assertRaisesRegex(MODULE.OperationError, "android.jar"):
                MODULE.verify_android_sdk_installation(
                    sdk, "platforms/android-37", "build-tools/37.0.0", "ndk/30.0.0"
                )

    def test_update_android_sdk_installa_release_stabili_correnti(self):
        module = {
            "packages": ["cmdline-tools/latest", "platform-tools"],
            "system_image": {
                "default": "system-images/{latest_android_system_image}",
                "use_avd_config_when_available": False,
            },
        }
        with patch.object(MODULE, "ensure_android_cli", return_value="/home/test/.local/bin/android"), \
             patch.object(MODULE, "latest_sdk_package", side_effect=[
                 "platforms/android-42.2-ext15", "build-tools/42.0.0", "ndk/42.1.2",
             ]), \
             patch.object(MODULE, "latest_android_system_image", return_value="system-images/android-42.2-ext15/google_apis_ps16k/x86_64"), \
             patch.object(MODULE, "verify_android_sdk_installation") as verify, \
             patch.object(MODULE, "command") as run, \
             patch.dict(MODULE.os.environ, {"ANDROID_HOME": "/tmp/android-sdk"}):
            MODULE.update_android_sdk(module)
        run.assert_called_once_with([
            "/home/test/.local/bin/android", "--sdk=/tmp/android-sdk", "sdk", "install",
            "cmdline-tools/latest", "platform-tools",
            "platforms/android-42.2-ext15", "build-tools/42.0.0", "ndk/42.1.2",
            "system-images/android-42.2-ext15/google_apis_ps16k/x86_64",
        ], capture=False)
        verify.assert_called_once_with(
            Path("/tmp/android-sdk"), "platforms/android-42.2-ext15",
            "build-tools/42.0.0", "ndk/42.1.2",
        )

    def test_update_android_sdk_risolve_config_ini_con_path_personalizzato(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sdk = root / "sdk"
            emulator = sdk / "emulator" / "emulator"
            emulator.parent.mkdir(parents=True)
            emulator.touch()
            avd_home = root / "avd"
            custom_avd = root / "custom-avds" / "Custom_Phone.avd"
            custom_avd.mkdir(parents=True)
            (custom_avd / "config.ini").write_text(
                "image.sysdir.1=system-images/android-35/google_apis/x86_64\n",
                encoding="utf-8",
            )
            avd_home.mkdir()
            (avd_home / "Custom_Phone.ini").write_text(
                "path=" + str(custom_avd) + "\n", encoding="utf-8"
            )
            outputs = [
                subprocess.CompletedProcess([], 0, "Custom_Phone\n", ""),
                subprocess.CompletedProcess([], 0, "", ""),
            ]
            module = {
                "packages": ["cmdline-tools/latest", "platform-tools"],
                "system_image": {
                    "default": "system-images/{latest_android_system_image}",
                    "use_avd_config_when_available": True,
                },
            }
            with (
                patch.object(MODULE, "ensure_android_cli", return_value="/home/test/.local/bin/android"),
                patch.object(MODULE, "command", side_effect=outputs) as run,
                patch.object(MODULE, "latest_sdk_package", side_effect=["platforms/android-42.2-ext15", "build-tools/42.0.0", "ndk/42.1.2"]),
                patch.object(MODULE, "latest_android_system_image", return_value="system-images/android-42.2-ext15/google_apis_ps16k/x86_64"),
                patch.object(MODULE, "verify_android_sdk_installation"),
                patch.dict(MODULE.os.environ, {
                    "ANDROID_HOME": str(sdk),
                    "ANDROID_AVD_HOME": str(avd_home),
                }),
            ):
                MODULE.update_android_sdk(module)
            install_args = run.call_args_list[1].args[0]
            self.assertIn("system-images/android-35/google_apis/x86_64", install_args)

    def test_update_android_sdk_installa_tutte_le_system_image_degli_avd(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            sdk = root / "sdk"
            emulator = sdk / "emulator" / "emulator"
            emulator.parent.mkdir(parents=True)
            emulator.touch()
            avd_home = root / "avd"
            for name, image in (
                ("Pixel", "system-images/android-35/google_apis/x86_64"),
                ("Tablet", "system-images/android-36/google_apis_playstore/x86_64"),
            ):
                config = avd_home / f"{name}.avd" / "config.ini"
                config.parent.mkdir(parents=True)
                config.write_text("image.sysdir.1=" + image + chr(10), encoding="utf-8")

            outputs = [
                subprocess.CompletedProcess([], 0, "Pixel" + chr(10) + "Tablet" + chr(10), ""),
                subprocess.CompletedProcess([], 0, "", ""),
            ]
            module = {
                "packages": ["cmdline-tools/latest", "platform-tools"],
                "system_image": {
                    "default": "system-images/{latest_android_system_image}",
                    "use_avd_config_when_available": True,
                },
            }
            with (
                patch.object(MODULE, "ensure_android_cli", return_value="/home/test/.local/bin/android"),
                patch.object(MODULE, "command", side_effect=outputs) as run,
                patch.object(MODULE, "latest_sdk_package", side_effect=["platforms/android-42.2-ext15", "build-tools/42.0.0", "ndk/42.1.2"]),
                patch.object(MODULE, "latest_android_system_image", return_value="system-images/android-42.2-ext15/google_apis_ps16k/x86_64"),
                patch.object(MODULE, "verify_android_sdk_installation"),
                patch.dict(MODULE.os.environ, {
                    "ANDROID_HOME": str(sdk),
                    "ANDROID_AVD_HOME": str(avd_home),
                }),
            ):
                MODULE.update_android_sdk(module)

            self.assertEqual(run.call_args_list[0].args[0], [emulator, "-list-avds"])
            install_args = run.call_args_list[1].args[0]
            self.assertIn("system-images/android-35/google_apis/x86_64", install_args)
            self.assertIn("system-images/android-36/google_apis_playstore/x86_64", install_args)

    def test_update_rust_usa_comandi_componenti_e_target_dichiarati(self):
        outputs = [
            subprocess.CompletedProcess([], 0, ""),
            subprocess.CompletedProcess([], 0, "rustfmt-x86_64-unknown-linux-gnu\n"),
            subprocess.CompletedProcess([], 0, ""),
            subprocess.CompletedProcess([], 0, "wasm32-unknown-unknown\n"),
            subprocess.CompletedProcess([], 0, ""),
        ]
        config = {
            "toolchain": "stable",
            "update": {
                "commands": ["rustup update stable"],
                "components": ["rustfmt", "clippy"],
            },
            "targets": ["aarch64-linux-android"],
        }
        with patch.object(MODULE, "require"), patch.object(MODULE, "command", side_effect=outputs) as run:
            MODULE.update_rust(config)
        self.assertEqual(run.call_args_list, [
            call(["rustup", "update", "stable"], capture=False),
            call(["rustup", "component", "list", "--toolchain", "stable", "--installed"]),
            call(["rustup", "component", "add", "--toolchain", "stable", "clippy"], capture=False),
            call(["rustup", "target", "list", "--toolchain", "stable", "--installed"]),
            call(["rustup", "target", "add", "--toolchain", "stable", "aarch64-linux-android"], capture=False),
        ])


    def test_update_rust_accepts_component_and_target_lists_in_update_module(self):
        outputs = [
            subprocess.CompletedProcess([], 0, "rustfmt-x86_64-unknown-linux-gnu\n"),
            subprocess.CompletedProcess([], 0, "wasm32-unknown-unknown\n"),
        ]
        config = {
            "update": {
                "commands": ["rustup update stable"],
                "components": ["rustfmt"],
                "targets": ["wasm32-unknown-unknown"],
            }
        }
        with patch.object(MODULE, "require"), patch.object(MODULE, "command", side_effect=[
            subprocess.CompletedProcess([], 0, ""),
            *outputs,
        ]) as run:
            MODULE.update_rust(config, default_toolchain="stable")
        self.assertEqual(run.call_args_list[0], call(["rustup", "update", "stable"], capture=False))
        self.assertEqual(run.call_args_list[1], call([
            "rustup", "component", "list", "--toolchain", "stable", "--installed",
        ]))
        self.assertEqual(run.call_args_list[2], call([
            "rustup", "target", "list", "--toolchain", "stable", "--installed",
        ]))

    def test_update_rust_uses_shared_toolchain_for_target_only_module(self):
        with patch.object(MODULE, "require"), patch.object(
            MODULE, "command",
            side_effect=[subprocess.CompletedProcess([], 0, "wasm32-unknown-unknown\n")],
        ) as run:
            MODULE.update_rust({"targets": ["wasm32-unknown-unknown"]}, default_toolchain="stable")
        run.assert_called_once_with(
            ["rustup", "target", "list", "--toolchain", "stable", "--installed"]
        )



if __name__ == "__main__":
    unittest.main()
