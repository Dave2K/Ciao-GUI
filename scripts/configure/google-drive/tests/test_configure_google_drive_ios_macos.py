from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "configure-google-drive-ios-macos.py"
SPEC = importlib.util.spec_from_file_location("configure_google_drive_ios_macos", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ConfigureGoogleDriveIOSMacOSTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_config_directory_uses_expected_application_support_path(self):
        self.assertEqual(
            MODULE.config_directory(self.home),
            self.home / "Library/Application Support/com.Dave2K.Ciao-GUI",
        )

    def test_read_existing_removes_carriage_returns_and_newlines(self):
        path = self.home / "client-id"
        path.write_text("abc\r\ndef\n", encoding="utf-8")
        self.assertEqual(MODULE.read_existing(path), "abcdef")
        self.assertEqual(MODULE.read_existing(self.home / "missing"), "")

    def test_validation_rejects_empty_value(self):
        with self.assertRaises(MODULE.ConfigurationError):
            MODULE.validate_client_id("")

    def test_validation_rejects_whitespace(self):
        for value in ("has space.apps.googleusercontent.com", "id\nvalue.apps.googleusercontent.com"):
            with self.subTest(value=value), self.assertRaises(MODULE.ConfigurationError):
                MODULE.validate_client_id(value)

    def test_validation_rejects_non_google_suffix(self):
        with self.assertRaises(MODULE.ConfigurationError):
            MODULE.validate_client_id("client-id.example.com")

    def test_validation_accepts_google_client_id(self):
        value = "123456.apps.googleusercontent.com"
        self.assertEqual(MODULE.validate_client_id(value), value)

    def test_save_creates_private_directory_and_file(self):
        directory = self.home / "Library/Application Support/com.Dave2K.Ciao-GUI"
        path = MODULE.save_client_id(directory, "123.apps.googleusercontent.com")
        self.assertEqual(path.read_text(encoding="utf-8"), "123.apps.googleusercontent.com\n")
        self.assertEqual(stat.S_IMODE(directory.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_save_replaces_existing_file(self):
        directory = self.home / "config"
        directory.mkdir()
        path = directory / MODULE.CLIENT_ID_NAME
        path.write_text("old.apps.googleusercontent.com", encoding="utf-8")
        MODULE.save_client_id(directory, "new.apps.googleusercontent.com")
        self.assertEqual(path.read_text(encoding="utf-8"), "new.apps.googleusercontent.com\n")

    def test_save_leaves_no_temporary_files(self):
        directory = self.home / "config"
        MODULE.save_client_id(directory, "id.apps.googleusercontent.com")
        self.assertEqual([p.name for p in directory.iterdir()], [MODULE.CLIENT_ID_NAME])

    def test_configure_rejects_non_macos(self):
        with self.assertRaises(MODULE.ConfigurationError):
            MODULE.configure(home=self.home, system="Linux")

    def test_configure_saves_entered_client_id(self):
        with patch("builtins.print"):
            path = MODULE.configure(
                home=self.home,
                input_fn=lambda _prompt: "123.apps.googleusercontent.com",
                system="Darwin",
            )
        self.assertEqual(path.read_text(encoding="utf-8"), "123.apps.googleusercontent.com\n")

    def test_configure_keeps_existing_client_id_on_empty_input(self):
        directory = MODULE.config_directory(self.home)
        directory.mkdir(parents=True)
        path = directory / MODULE.CLIENT_ID_NAME
        path.write_text("existing.apps.googleusercontent.com", encoding="utf-8")
        with patch("builtins.print"):
            MODULE.configure(home=self.home, input_fn=lambda _prompt: "", system="Darwin")
        self.assertEqual(path.read_text(encoding="utf-8"), "existing.apps.googleusercontent.com\n")

    def test_invalid_input_does_not_replace_existing_file(self):
        directory = MODULE.config_directory(self.home)
        directory.mkdir(parents=True)
        path = directory / MODULE.CLIENT_ID_NAME
        path.write_text("existing.apps.googleusercontent.com", encoding="utf-8")
        with patch("builtins.print"), self.assertRaises(MODULE.ConfigurationError):
            MODULE.configure(
                home=self.home,
                input_fn=lambda _prompt: "invalid client id",
                system="Darwin",
            )
        self.assertEqual(path.read_text(encoding="utf-8"), "existing.apps.googleusercontent.com")

    def test_home_environment_is_used_when_home_argument_is_omitted(self):
        with patch.dict(os.environ, {"HOME": str(self.home)}):
            self.assertEqual(
                MODULE.config_directory(),
                self.home / "Library/Application Support/com.Dave2K.Ciao-GUI",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
