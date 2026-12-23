import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).parents[1] / "configure_google_drive_web_linux.py"
spec = importlib.util.spec_from_file_location("configure_google_drive_web_linux", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ConfigureWebOAuthTests(unittest.TestCase):
    def test_xdg_absolute_and_fallback(self):
        home = Path("/home/test")
        self.assertEqual(module.config_home(home, "/tmp/config"), Path("/tmp/config"))
        self.assertEqual(module.config_home(home, "relative"), home / ".config")
        self.assertEqual(module.config_home(home, None), home / ".config")

    def test_validate_client_id(self):
        module.validate_client_id("abc.apps.googleusercontent.com")
        for value in ("", "abc", "a b.apps.googleusercontent.com"):
            with self.assertRaises(ValueError):
                module.validate_client_id(value)

    def test_secret_validation(self):
        module.validate_value("secret-value", "secret")
        for value in ("", "secret value", "secret\nvalue"):
            with self.assertRaises(ValueError):
                module.validate_value(value, "secret")

    def test_write_private_and_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "credential"
            module.write_private(path, "abc")
            self.assertEqual(module.read_existing(path), "abc")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_configure_create_and_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = []
            id_path, secret_path = module.configure(Path(tmp), None,
                input_fn=lambda _: "id.apps.googleusercontent.com",
                secret_fn=lambda _: "secret-value", output=outputs.append)
            self.assertEqual(id_path.read_text().strip(), "id.apps.googleusercontent.com")
            self.assertEqual(secret_path.read_text().strip(), "secret-value")
            self.assertEqual(id_path.parent.stat().st_mode & 0o777, 0o700)
            self.assertEqual(id_path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(secret_path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("secret-value", "\n".join(outputs))

    def test_keep_existing_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / ".config" / "ciao-gui"
            app.mkdir(parents=True)
            (app / module.CLIENT_ID_NAME).write_text("old.apps.googleusercontent.com")
            (app / module.CLIENT_SECRET_NAME).write_text("old-secret")
            calls = []
            module.configure(Path(tmp), None, input_fn=lambda p: calls.append(p) or "",
                secret_fn=lambda p: calls.append(p) or "", output=lambda _: None)
            self.assertEqual((app / module.CLIENT_ID_NAME).read_text().strip(), "old.apps.googleusercontent.com")
            self.assertEqual((app / module.CLIENT_SECRET_NAME).read_text().strip(), "old-secret")
            self.assertEqual(len(calls), 2)

    def test_invalid_id_does_not_replace_credentials(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = Path(tmp) / ".config" / "ciao-gui"
            app.mkdir(parents=True)
            id_path = app / module.CLIENT_ID_NAME
            secret_path = app / module.CLIENT_SECRET_NAME
            id_path.write_text("existing.apps.googleusercontent.com")
            secret_path.write_text("existing-secret")
            with self.assertRaises(ValueError):
                module.configure(Path(tmp), None, input_fn=lambda _: "invalid", secret_fn=lambda _: "new-secret", output=lambda _: None)
            self.assertEqual(id_path.read_text(), "existing.apps.googleusercontent.com")
            self.assertEqual(secret_path.read_text(), "existing-secret")

    def test_secret_not_echoed(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = []
            module.configure(Path(tmp), None, input_fn=lambda _: "id.apps.googleusercontent.com",
                secret_fn=lambda _: "top-secret", output=outputs.append)
            self.assertNotIn("top-secret", "\n".join(outputs))


if __name__ == "__main__":
    unittest.main()
