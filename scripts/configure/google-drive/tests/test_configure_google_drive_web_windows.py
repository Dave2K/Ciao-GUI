import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "configure-google-drive-web-windows.py"
spec = importlib.util.spec_from_file_location("configure_google_drive_web_windows", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ConfigureWebWindowsTests(unittest.TestCase):
    def test_config_directory(self):
        self.assertEqual(module.config_directory(r"C:\\Users\\Test\\AppData\\Roaming"),
                         Path(r"C:\\Users\\Test\\AppData\\Roaming") / "Dave2K" / "Ciao-GUI" / "config")
        with self.assertRaises(module.ConfigurationError):
            module.config_directory(None)

    def test_validate_client_id(self):
        self.assertEqual(module.validate_client_id("id.apps.googleusercontent.com"), "id.apps.googleusercontent.com")
        for value in ("", "id", "id with spaces.apps.googleusercontent.com"):
            with self.assertRaises(module.ConfigurationError):
                module.validate_client_id(value)

    def test_validate_secret(self):
        self.assertEqual(module.validate_value("secret", "secret"), "secret")
        for value in ("", "secret value", "secret\\nvalue"):
            with self.assertRaises(module.ConfigurationError):
                module.validate_value("secret", value)

    def test_read_existing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "credential"
            self.assertEqual(module.read_existing(path), "")
            path.write_text("value\\n", encoding="utf-8")
            self.assertEqual(module.read_existing(path), "value")

    def test_current_user_sid(self):
        def runner(*args, **kwargs):
            return subprocess.CompletedProcess(args[0], 0, '"DOMAIN\\\\user","S-1-5-21-1-2-3-1001"\\n', "")
        self.assertEqual(module.current_user_sid(runner=runner), "S-1-5-21-1-2-3-1001")

    def test_current_user_sid_failure(self):
        def runner(*args, **kwargs):
            return subprocess.CompletedProcess(args[0], 1, "", "denied")
        with self.assertRaises(module.ConfigurationError):
            module.current_user_sid(runner=runner)

    def test_acl_commands_file_and_directory(self):
        calls = []
        def runner(args, **kwargs):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "", "")
        module.set_private_permissions(Path("credential"), "S-1-5-21-1", directory=False, runner=runner)
        module.set_private_permissions(Path("config"), "S-1-5-21-1", directory=True, runner=runner)
        self.assertIn("*S-1-5-21-1:(F)", calls[0])
        self.assertIn("*S-1-5-21-1:(OI)(CI)(F)", calls[1])
        self.assertIn("*S-1-5-18:(F)", calls[0])
        self.assertIn("*S-1-5-32-544:(F)", calls[0])

    def test_acl_failure(self):
        def runner(args, **kwargs):
            return subprocess.CompletedProcess(args, 1, "", "denied")
        with self.assertRaises(module.ConfigurationError):
            module.set_private_permissions(Path("credential"), "S-1-5-21-1", directory=False, runner=runner)

    def test_stage_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = module.stage_file(Path(tmp), "secret", "value")
            self.assertEqual(path.read_text(encoding="utf-8"), "value\\n")
            path.unlink()

    def test_save_credentials_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = []
            def runner(args, **kwargs):
                calls.append(args)
                return subprocess.CompletedProcess(args, 0, "", "")
            directory = Path(tmp) / "config"
            id_path, secret_path = module.save_credentials(directory, "id.apps.googleusercontent.com", "secret", "S-1-5-21-1", runner=runner)
            self.assertEqual(id_path.read_text(), "id.apps.googleusercontent.com\\n")
            self.assertEqual(secret_path.read_text(), "secret\\n")
            self.assertEqual(len(calls), 3)
            self.assertEqual(sorted(p.name for p in directory.iterdir()),
                             sorted([module.CLIENT_ID_NAME, module.CLIENT_SECRET_NAME]))

    def test_keep_existing_values_and_hide_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "Dave2K" / "Ciao-GUI" / "config"
            directory.mkdir(parents=True)
            (directory / module.CLIENT_ID_NAME).write_text("old.apps.googleusercontent.com")
            (directory / module.CLIENT_SECRET_NAME).write_text("old-secret")
            prompts, outputs, calls = [], [], []
            def runner(args, **kwargs):
                calls.append(args)
                return subprocess.CompletedProcess(args, 0, '"DOMAIN\\\\user","S-1-5-21-1"\\n', "")
            module.configure(appdata=tmp, input_fn=lambda p: prompts.append(p) or "",
                             secret_fn=lambda p: prompts.append(p) or "", system="Windows",
                             runner=runner, output=outputs.append)
            self.assertEqual(len(prompts), 2)
            self.assertNotIn("old-secret", "\\n".join(outputs))
            self.assertEqual(len(calls), 4)

    def test_invalid_id_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "Dave2K" / "Ciao-GUI" / "config"
            directory.mkdir(parents=True)
            id_path = directory / module.CLIENT_ID_NAME
            secret_path = directory / module.CLIENT_SECRET_NAME
            id_path.write_text("old.apps.googleusercontent.com")
            secret_path.write_text("old-secret")
            with self.assertRaises(module.ConfigurationError):
                module.configure(appdata=tmp, input_fn=lambda _: "invalid",
                                 secret_fn=lambda _: "new-secret", system="Windows",
                                 runner=lambda *a, **k: None, output=lambda _: None)
            self.assertEqual(id_path.read_text(), "old.apps.googleusercontent.com")
            self.assertEqual(secret_path.read_text(), "old-secret")

    def test_reject_non_windows(self):
        with self.assertRaises(module.ConfigurationError):
            module.configure(appdata="x", system="Linux", output=lambda _: None)


if __name__ == "__main__":
    unittest.main()
