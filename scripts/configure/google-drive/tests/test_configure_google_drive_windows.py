from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

SCRIPT = Path(__file__).resolve().parents[1] / "configure-google-drive-windows.py"
spec = importlib.util.spec_from_file_location("configure_google_drive_windows", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)


class ConfigureGoogleDriveWindowsTests(unittest.TestCase):
    def test_config_directory_uses_appdata_layout(self):
        self.assertEqual(
            module.config_directory(r"C:\Users\Tester\AppData\Roaming"),
            Path(r"C:\Users\Tester\AppData\Roaming") / "Dave2K/Ciao-GUI/config",
        )

    def test_missing_appdata_rejected(self):
        for value in (None, "", "  "):
            with self.subTest(value=value), self.assertRaises(module.ConfigurationError):
                module.config_directory(value)

    def test_read_existing_and_missing_file(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "credential"
            path.write_text("abc\r\n", encoding="utf-8")
            self.assertEqual(module.read_existing(path), "abc")
            self.assertEqual(module.read_existing(path.with_name("missing")), "")

    def test_validation_rejects_empty_and_whitespace(self):
        for value in ("", "client id", "secret\nvalue", "secret\tvalue"):
            with self.subTest(value=value), self.assertRaises(module.ConfigurationError):
                module.validate_credential("Credenziale", value)

    def test_current_user_sid_parses_whoami_csv(self):
        runner = Mock(return_value=Mock(returncode=0, stdout='"USER","S-1-5-21-1-2-3-1001"\n', stderr=""))
        self.assertEqual(module.current_user_sid(runner=runner), "S-1-5-21-1-2-3-1001")
        self.assertEqual(runner.call_args.args[0][0], "whoami.exe")

    def test_current_user_sid_rejects_bad_output(self):
        runner = Mock(return_value=Mock(returncode=0, stdout="unexpected\n", stderr=""))
        with self.assertRaises(module.ConfigurationError):
            module.current_user_sid(runner=runner)

    def test_current_user_sid_reports_command_failure(self):
        runner = Mock(return_value=Mock(returncode=1, stdout="", stderr="denied"))
        with self.assertRaisesRegex(module.ConfigurationError, "denied"):
            module.current_user_sid(runner=runner)

    def test_acl_command_grants_only_expected_sids(self):
        runner = Mock(return_value=Mock(returncode=0, stdout="processed", stderr=""))
        module.set_private_file_permissions(Path("secret"), "S-1-5-21-1", runner=runner)
        args = runner.call_args.args[0]
        self.assertEqual(args[0], "icacls.exe")
        self.assertIn("/inheritance:r", args)
        self.assertIn("*S-1-5-21-1:(F)", args)
        self.assertIn("*S-1-5-18:(F)", args)
        self.assertIn("*S-1-5-32-544:(F)", args)

    def test_acl_failure_is_reported(self):
        runner = Mock(return_value=Mock(returncode=1, stdout="", stderr="access denied"))
        with self.assertRaisesRegex(module.ConfigurationError, "access denied"):
            module.set_private_file_permissions(Path("secret"), "S-1-5-21-1", runner=runner)

    def test_save_credentials_and_apply_acl_to_both_files(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = Path(temp) / "config"
            runner = Mock(return_value=Mock(returncode=0, stdout="", stderr=""))
            id_path, secret_path = module.save_credentials(app_dir, "client-id", "client-secret", "S-1-5-21-1", runner=runner)
            self.assertEqual(id_path.read_text(encoding="utf-8"), "client-id\n")
            self.assertEqual(secret_path.read_text(encoding="utf-8"), "client-secret\n")
            self.assertEqual(runner.call_count, 2)
            self.assertEqual(sorted(p.name for p in app_dir.iterdir()), sorted([module.CLIENT_ID_NAME, module.CLIENT_SECRET_NAME]))

    def test_save_replaces_existing_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = Path(temp) / "config"
            app_dir.mkdir()
            (app_dir / module.CLIENT_ID_NAME).write_text("old-id\n")
            (app_dir / module.CLIENT_SECRET_NAME).write_text("old-secret\n")
            runner = Mock(return_value=Mock(returncode=0, stdout="", stderr=""))
            module.save_credentials(app_dir, "new-id", "new-secret", "S-1-5-21-1", runner=runner)
            self.assertEqual((app_dir / module.CLIENT_ID_NAME).read_text(), "new-id\n")
            self.assertEqual((app_dir / module.CLIENT_SECRET_NAME).read_text(), "new-secret\n")

    def test_configure_keeps_existing_values_and_hides_secret(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = module.config_directory(temp)
            app_dir.mkdir(parents=True)
            (app_dir / module.CLIENT_ID_NAME).write_text("existing-id\n")
            (app_dir / module.CLIENT_SECRET_NAME).write_text("existing-secret\n")
            runner = Mock(return_value=Mock(returncode=0, stdout='"USER","S-1-5-21-1"\n', stderr=""))
            with patch("builtins.print") as output:
                id_path, secret_path = module.configure(
                    appdata=temp, input_fn=lambda _: "", secret_fn=lambda _: "", system="Windows", runner=runner
                )
            self.assertEqual(id_path.read_text().strip(), "existing-id")
            self.assertEqual(secret_path.read_text().strip(), "existing-secret")
            self.assertNotIn("existing-secret", " ".join(str(x) for x in output.call_args_list))

    def test_configure_rejects_non_windows(self):
        with self.assertRaises(module.ConfigurationError):
            module.configure(appdata="unused", system="Linux")

    def test_invalid_secret_does_not_replace_existing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = module.config_directory(temp)
            app_dir.mkdir(parents=True)
            id_path = app_dir / module.CLIENT_ID_NAME
            secret_path = app_dir / module.CLIENT_SECRET_NAME
            id_path.write_text("old-id\n")
            secret_path.write_text("old-secret\n")
            with self.assertRaises(module.ConfigurationError):
                module.configure(
                    appdata=temp, input_fn=lambda _: "new-id", secret_fn=lambda _: "bad secret",
                    system="Windows",
                )
            self.assertEqual(id_path.read_text(), "old-id\n")
            self.assertEqual(secret_path.read_text(), "old-secret\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
