#!/usr/bin/env python3
"""Test unitari del caricamento e della validazione params.json."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from config import (
    ConfigError,
    parse_params_path,
    load_params,
    resolve_params_path,
    validate_boolean,
    validate_choice,
    validate_number,
)


class ParamsLoadingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.script_dir = self.root / "tool"
        self.script_dir.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def write(self, name="params.json", content='{"mode":"start"}'):
        target = self.script_dir / name
        target.write_text(content, encoding="utf-8")
        return target

    def test_default_path_is_next_to_tool(self):
        self.write()
        self.assertEqual(resolve_params_path(self.script_dir), self.script_dir / "params.json")
        self.assertEqual(load_params(self.script_dir), {"mode": "start"})

    def test_explicit_absolute_path(self):
        other = self.root / "custom.json"
        other.write_text('{"mode":"stop"}', encoding="utf-8")
        self.assertEqual(load_params(self.script_dir, other), {"mode": "stop"})

    def test_missing_file_reports_searched_path(self):
        with self.assertRaisesRegex(ConfigError, str(self.script_dir / "params.json")):
            load_params(self.script_dir)

    def test_invalid_json_reports_location(self):
        self.write(content='{"mode": }')
        with self.assertRaisesRegex(ConfigError, r"riga 1, colonna"):
            load_params(self.script_dir)

    def test_json_root_must_be_object(self):
        self.write(content='["start"]')
        with self.assertRaisesRegex(ConfigError, "oggetto JSON"):
            load_params(self.script_dir)

    def test_duplicate_keys_are_rejected(self):
        self.write(content='{"mode":"start","mode":"stop"}')
        with self.assertRaisesRegex(ConfigError, "duplicata"):
            load_params(self.script_dir)

    def test_unknown_keys_are_rejected(self):
        self.write(content='{"mode":"start","extra":true}')
        with self.assertRaisesRegex(ConfigError, "extra"):
            load_params(self.script_dir, allowed_keys={"mode"})

    def test_required_keys_are_checked(self):
        self.write(content='{"mode":"start"}')
        with self.assertRaisesRegex(ConfigError, "serial"):
            load_params(self.script_dir, required_keys={"mode", "serial"})

    def test_utf8_bom_is_accepted(self):
        self.write(content='\ufeff{"mode":"start"}')
        self.assertEqual(load_params(self.script_dir)["mode"], "start")

    def test_only_path_argument_is_accepted(self):
        self.assertEqual(parse_params_path(["-path", "custom.json"]), "custom.json")
        self.assertEqual(parse_params_path([]), None)
        with self.assertRaises(SystemExit):
            parse_params_path(["--serial", "emulator-5554"])
        with self.assertRaises(SystemExit):
            parse_params_path(["--dry-run"])


class ParamValidationTests(unittest.TestCase):
    def test_choice(self):
        self.assertEqual(validate_choice({"mode": "start"}, "mode", ("start", "stop")), "start")
        with self.assertRaises(ConfigError):
            validate_choice({"mode": "restart"}, "mode", ("start", "stop"))

    def test_boolean_is_strict(self):
        self.assertTrue(validate_boolean({"enabled": True}, "enabled"))
        with self.assertRaises(ConfigError):
            validate_boolean({"enabled": "true"}, "enabled")

    def test_number_limits(self):
        self.assertEqual(validate_number({"timeout": 5}, "timeout", minimum=0), 5.0)
        self.assertEqual(validate_number({"wait": 0}, "wait", minimum=0, allow_zero=True), 0.0)
        with self.assertRaises(ConfigError):
            validate_number({"timeout": 0}, "timeout", minimum=0)
        with self.assertRaises(ConfigError):
            validate_number({"timeout": True}, "timeout", minimum=0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
