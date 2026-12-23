from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "configure-google-drive-linux.py"
SPEC = importlib.util.spec_from_file_location("configure_google_drive_linux", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ConfigureGoogleDriveLinuxTests(unittest.TestCase):
    def test_xdg_config_home_used_only_when_absolute(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / "home"
            self.assertEqual(MODULE.config_directory(home, "/custom/config"), Path("/custom/config"))
            self.assertEqual(MODULE.config_directory(home, "relative"), home / ".config")
            self.assertEqual(MODULE.config_directory(home, None), home / ".config")

    def test_read_existing_removes_cr_and_lf(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "credential"
            path.write_text("abc\r\ndef\n", encoding="utf-8")
            self.assertEqual(MODULE.read_existing(path), "abcdef")
            self.assertEqual(MODULE.read_existing(path.with_name("missing")), "")

    def test_validation_rejects_empty_and_whitespace(self):
        for value in ("", "client id", "secret\nvalue", "secret\tvalue"):
            with self.subTest(value=value), self.assertRaises(MODULE.ConfigurationError):
                MODULE.validate_credential("Credenziale", value)

    def test_save_creates_private_directory_and_files(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = Path(temp) / "config" / "ciao-gui"
            id_path, secret_path = MODULE.save_credentials(app_dir, "client-id", "client-secret")
            self.assertEqual(id_path.read_text(), "client-id\n")
            self.assertEqual(secret_path.read_text(), "client-secret\n")
            self.assertEqual(app_dir.stat().st_mode & 0o777, 0o700)
            self.assertEqual(id_path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(secret_path.stat().st_mode & 0o777, 0o600)

    def test_configure_respects_absolute_xdg_and_hides_secret_from_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prompts = iter(["client-id"])
            secrets = iter(["client-secret-value"])
            with patch("builtins.print") as output:
                id_path, secret_path = MODULE.configure(
                    home=root / "home",
                    xdg_config_home=str(root / "xdg"),
                    input_fn=lambda _: next(prompts),
                    secret_fn=lambda _: next(secrets),
                    system="Linux",
                )
            self.assertEqual(id_path, root / "xdg" / "ciao-gui" / MODULE.CLIENT_ID_NAME)
            self.assertEqual(secret_path.read_text(), "client-secret-value\n")
            rendered = " ".join(str(call) for call in output.call_args_list)
            self.assertNotIn("client-secret-value", rendered)

    def test_configure_reads_xdg_config_home_from_environment(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            prompts = iter(["client-id"])
            secrets = iter(["client-secret"])
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": str(root / "xdg")}):
                id_path, _ = MODULE.configure(
                    home=root / "home",
                    input_fn=lambda _: next(prompts),
                    secret_fn=lambda _: next(secrets),
                    system="Linux",
                )
            self.assertEqual(id_path, root / "xdg" / "ciao-gui" / MODULE.CLIENT_ID_NAME)

    def test_empty_input_keeps_existing_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = Path(temp) / ".config" / "ciao-gui"
            app_dir.mkdir(parents=True)
            (app_dir / MODULE.CLIENT_ID_NAME).write_text("old-id\n")
            (app_dir / MODULE.CLIENT_SECRET_NAME).write_text("old-secret\n")
            id_path, secret_path = MODULE.configure(
                home=Path(temp),
                xdg_config_home="",
                input_fn=lambda _: "",
                secret_fn=lambda _: "",
                system="Linux",
            )
            self.assertEqual(id_path.read_text(), "old-id\n")
            self.assertEqual(secret_path.read_text(), "old-secret\n")

    def test_invalid_second_credential_does_not_replace_existing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = Path(temp) / ".config" / "ciao-gui"
            app_dir.mkdir(parents=True)
            id_path = app_dir / MODULE.CLIENT_ID_NAME
            secret_path = app_dir / MODULE.CLIENT_SECRET_NAME
            id_path.write_text("old-id\n")
            secret_path.write_text("old-secret\n")
            with self.assertRaises(MODULE.ConfigurationError):
                MODULE.configure(
                    home=Path(temp),
                    xdg_config_home="",
                    input_fn=lambda _: "new-id",
                    secret_fn=lambda _: "bad secret",
                    system="Linux",
                )
            self.assertEqual(id_path.read_text(), "old-id\n")
            self.assertEqual(secret_path.read_text(), "old-secret\n")

    def test_rejects_non_linux(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(MODULE.ConfigurationError):
                MODULE.configure(home=Path(temp), system="Darwin")

    def test_no_temporary_files_left_after_success(self):
        with tempfile.TemporaryDirectory() as temp:
            app_dir = Path(temp) / ".config" / "ciao-gui"
            MODULE.save_credentials(app_dir, "id", "secret")
            self.assertEqual(sorted(p.name for p in app_dir.iterdir()), sorted([
                MODULE.CLIENT_ID_NAME, MODULE.CLIENT_SECRET_NAME
            ]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
