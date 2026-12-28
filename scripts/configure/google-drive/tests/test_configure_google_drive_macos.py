from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "configure-google-drive-macos.py"
spec = importlib.util.spec_from_file_location("configure_google_drive_macos", SCRIPT)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


class TestConfigureGoogleDriveMacOS(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_config_directory(self):
        self.assertEqual(
            module.config_directory(self.home),
            self.home / "Library/Application Support/com.Dave2K.Ciao-GUI",
        )

    def test_read_existing_returns_empty_when_missing(self):
        self.assertEqual(module.read_existing(self.home / "missing"), "")

    def test_read_existing_preserves_whitespace_and_bom(self):
        path = self.home / "credential"
        path.write_text("\ufeff  value  \n\n", encoding="utf-8")
        self.assertEqual(module.read_existing(path), "\ufeff  value  ")

    def test_validate_rejects_empty_value(self):
        with self.assertRaises(module.ConfigurationError):
            module.validate_credential("Client ID", "")

    def test_validate_rejects_whitespace(self):
        with self.assertRaises(module.ConfigurationError):
            module.validate_credential("Client Secret", "has space")

    def test_validate_accepts_nonempty_value(self):
        self.assertEqual(module.validate_credential("Client ID", "fake-id"), "fake-id")

    def test_stage_file_writes_private_file(self):
        directory = self.home / "config"
        directory.mkdir()
        staged = module.stage_file(directory, "credential", "secret-value")
        self.assertEqual(staged.read_text(encoding="utf-8"), "secret-value\n")
        self.assertEqual(stat.S_IMODE(staged.stat().st_mode), 0o600)

    def test_save_credentials_creates_private_directory_and_files(self):
        directory = self.home / "config"
        id_path, secret_path = module.save_credentials(directory, "fake-id", "fake-secret")
        self.assertEqual(id_path.read_text(encoding="utf-8"), "fake-id\n")
        self.assertEqual(secret_path.read_text(encoding="utf-8"), "fake-secret\n")
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(id_path.stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(secret_path.stat().st_mode), 0o600)

    def test_save_credentials_replaces_existing_values(self):
        directory = self.home / "config"
        directory.mkdir()
        (directory / module.CLIENT_ID_NAME).write_text("old-id", encoding="utf-8")
        (directory / module.CLIENT_SECRET_NAME).write_text("old-secret", encoding="utf-8")
        id_path, secret_path = module.save_credentials(directory, "new-id", "new-secret")
        self.assertEqual(id_path.read_text(encoding="utf-8"), "new-id\n")
        self.assertEqual(secret_path.read_text(encoding="utf-8"), "new-secret\n")

    def test_save_credentials_leaves_no_staging_files(self):
        directory = self.home / "config"
        module.save_credentials(directory, "fake-id", "fake-secret")
        self.assertEqual(sorted(p.name for p in directory.iterdir()), [
            module.CLIENT_ID_NAME, module.CLIENT_SECRET_NAME,
        ])

    def test_configure_rejects_non_macos(self):
        with self.assertRaises(module.ConfigurationError):
            module.configure(home=self.home, system="Linux")

    def test_configure_creates_private_directory_before_requesting_credentials(self):
        directory = module.config_directory(self.home)

        def invalid_id(_prompt):
            self.assertTrue(directory.is_dir())
            self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
            return "invalid id"

        with patch("builtins.print"), self.assertRaises(module.ConfigurationError):
            module.configure(
                home=self.home, system="Darwin",
                input_fn=invalid_id,
                secret_fn=lambda _prompt: "unused-secret",
            )

        self.assertTrue(directory.is_dir())
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        self.assertFalse((directory / module.CLIENT_ID_NAME).exists())
        self.assertFalse((directory / module.CLIENT_SECRET_NAME).exists())

    def test_configure_saves_entered_values(self):
        answers = iter(["fake-client-id"])
        secrets = iter(["fake-client-secret"])
        with patch("builtins.print"):
            id_path, secret_path = module.configure(
                home=self.home, system="Darwin",
                input_fn=lambda _prompt: next(answers),
                secret_fn=lambda _prompt: next(secrets),
            )
        self.assertEqual(id_path.read_text(encoding="utf-8"), "fake-client-id\n")
        self.assertEqual(secret_path.read_text(encoding="utf-8"), "fake-client-secret\n")

    def test_configure_keeps_existing_values_on_empty_input(self):
        directory = module.config_directory(self.home)
        directory.mkdir(parents=True)
        (directory / module.CLIENT_ID_NAME).write_text("existing-id", encoding="utf-8")
        (directory / module.CLIENT_SECRET_NAME).write_text("existing-secret", encoding="utf-8")
        with patch("builtins.print"):
            id_path, secret_path = module.configure(
                home=self.home, system="Darwin",
                input_fn=lambda _prompt: "",
                secret_fn=lambda _prompt: "",
            )
        self.assertEqual(id_path.read_text(encoding="utf-8"), "existing-id\n")
        self.assertEqual(secret_path.read_text(encoding="utf-8"), "existing-secret\n")

    def test_configure_rejects_invalid_input_without_changing_existing_files(self):
        directory = module.config_directory(self.home)
        directory.mkdir(parents=True)
        id_path = directory / module.CLIENT_ID_NAME
        secret_path = directory / module.CLIENT_SECRET_NAME
        id_path.write_text("existing-id", encoding="utf-8")
        secret_path.write_text("existing-secret", encoding="utf-8")
        with patch("builtins.print"), self.assertRaises(module.ConfigurationError):
            module.configure(
                home=self.home, system="Darwin",
                input_fn=lambda _prompt: "invalid id",
                secret_fn=lambda _prompt: "new-secret",
            )
        self.assertEqual(id_path.read_text(encoding="utf-8"), "existing-id")
        self.assertEqual(secret_path.read_text(encoding="utf-8"), "existing-secret")


if __name__ == "__main__":
    unittest.main()
