from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "read-environment-config.py"
SPEC = importlib.util.spec_from_file_location("read_environment_config", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class WindowsEnvironmentConfigTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((MODULE.ROOT / "project.json").read_text(encoding="utf-8"))

    def test_selects_windows_and_shared_sections(self):
        selected = MODULE.select_windows_environment(self.document)
        windows = selected["platform"]
        self.assertTrue(windows["enabled"])
        self.assertEqual(
            windows["targets"]["common"]["modules"]["rust"]["minimum_version"],
            "1.95.0",
        )
        self.assertEqual(
            windows["targets"]["web"]["modules"]["trunk"]["minimum_version"],
            "0.22.2",
        )
        self.assertEqual(len(selected["shared"]["vscode_extensions"]), 5)

    def test_rejects_missing_windows_platform(self):
        document = json.loads(json.dumps(self.document))
        del document["execution"]["environment"]["platform"]["windows"]
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "platform.windows"):
            MODULE.select_windows_environment(document)

    def test_rejects_missing_windows_module(self):
        document = json.loads(json.dumps(self.document))
        del document["execution"]["environment"]["platform"]["windows"]["targets"]["common"]["modules"]["rust"]
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "rust"):
            MODULE.select_windows_environment(document)

    def test_rejects_invalid_rust_update_commands(self):
        document = json.loads(json.dumps(self.document))
        document["execution"]["environment"]["platform"]["windows"]["targets"]["common"]["modules"]["rust"]["update"]["commands"] = []
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "commands"):
            MODULE.select_windows_environment(document)

    def test_rejects_missing_windows_requirements(self):
        document = json.loads(json.dumps(self.document))
        del document["execution"]["environment"]["platform"]["windows"]["targets"]["common"]["modules"]["requirements"]
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "requirements"):
            MODULE.select_windows_environment(document)

    def test_rejects_invalid_shared_extensions(self):
        document = json.loads(json.dumps(self.document))
        document["execution"]["environment"]["shared"]["vscode_extensions"] = "openai.chatgpt"
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "vscode_extensions"):
            MODULE.select_windows_environment(document)

    def test_rejects_invalid_playwright_revision_policy(self):
        document = json.loads(json.dumps(self.document))
        document["execution"]["environment"]["platform"]["windows"]["targets"]["web"]["modules"]["playwright"]["verify_installed_revisions"] = "yes"
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "verify_installed_revisions"):
            MODULE.select_windows_environment(document)

    def test_cli_exports_canonical_configuration(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=MODULE.ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        selected = json.loads(result.stdout)
        self.assertEqual(selected, MODULE.select_windows_environment(self.document))

    def test_cli_honors_alternate_project_config(self):
        alternate_document = json.loads(json.dumps(self.document))
        alternate_document["execution"]["environment"]["platform"]["windows"]["targets"]["common"]["modules"]["rust"]["minimum_version"] = "1.96.0"
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "project-test.json"
            config_path.write_text(json.dumps(alternate_document), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "-c", str(config_path)],
                cwd=MODULE.ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        selected = json.loads(result.stdout)
        self.assertEqual(
            selected["platform"]["targets"]["common"]["modules"]["rust"]["minimum_version"],
            "1.96.0",
        )


    def test_rejects_non_winget_python_package_manager(self):
        document = json.loads(json.dumps(self.document))
        document["execution"]["environment"]["platform"]["windows"]["targets"]["common"]["modules"]["python"]["package_manager"] = "pip"
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "package_manager"):
            MODULE.select_windows_environment(document)

    def test_rejects_malformed_rust_minimum_version(self):
        document = json.loads(json.dumps(self.document))
        document["execution"]["environment"]["platform"]["windows"]["targets"]["common"]["modules"]["rust"]["minimum_version"] = "stable"
        with self.assertRaisesRegex(MODULE.EnvironmentConfigError, "MAJOR.MINOR.PATCH"):
            MODULE.select_windows_environment(document)

    def test_powershell_updater_uses_common_reader_and_alternate_config(self):
        powershell = (SCRIPT.parent / "update-environment.ps1").read_text(encoding="utf-8")
        self.assertIn("read-environment-config.py", powershell)
        self.assertIn("readerArguments += @('-c', $ConfigPath)", powershell)
        self.assertIn("WindowsShared.vscode_extensions", powershell)
        self.assertIn("PlaywrightConfig.update_commands", powershell)
        self.assertIn("RequirementsConfig.cargo_validation_command", powershell)
        self.assertNotIn("Python.Python.3.11", powershell)
        self.assertNotIn("Git.Git", powershell)
        self.assertNotIn("1.95.0", powershell)
        self.assertNotIn("3.11.0", powershell)
        self.assertNotIn("wasm32-unknown-unknown", powershell)

    def test_powershell_updater_has_one_complete_main_sequence(self):
        powershell = (SCRIPT.parent / "update-environment.ps1").read_text(encoding="utf-8")
        self.assertEqual(powershell.count("Write-Host '==== Verifica iniziale ambiente"), 1)
        self.assertEqual(powershell.count("Write-Host '==== Verifica finale ambiente"), 1)
        self.assertTrue(powershell.rstrip().endswith("Read-Host 'Premi INVIO per chiudere'"))

    def test_cli_rejects_invalid_project_without_traceback(self):
        with tempfile.TemporaryDirectory() as temporary:
            config_path = Path(temporary) / "invalid.json"
            config_path.write_text('{"schema_version": 1, "execution": {}}', encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "-c", str(config_path)],
                cwd=MODULE.ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("FAIL:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
