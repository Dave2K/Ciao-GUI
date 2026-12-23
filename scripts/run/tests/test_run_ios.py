#!/usr/bin/env python3
"""Unit tests for the iOS launcher; external Apple tools are never invoked."""
from __future__ import annotations

import datetime as dt
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "run-iOS.py"
SPEC = importlib.util.spec_from_file_location("run_ios", SCRIPT)
ios = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(ios)


class IOSLauncherTests(unittest.TestCase):
    def test_repository_root_is_derived_two_levels_up(self):
        root = ios.repository_root(SCRIPT)
        self.assertEqual(root.name, "Ciao-GUI")

    def test_configuration_release(self):
        self.assertEqual(ios.validate_configuration("Release"), "Release")

    def test_configuration_debug(self):
        self.assertEqual(ios.validate_configuration("Debug"), "Debug")

    def test_configuration_rejects_unknown(self):
        with self.assertRaises(ios.LauncherError):
            ios.validate_configuration("Profile")

    def test_choice_defaults_to_first(self):
        self.assertEqual(ios.validate_choice("", 3, "device"), 0)

    def test_choice_converts_to_zero_based_index(self):
        self.assertEqual(ios.validate_choice("2", 3, "device"), 1)

    def test_choice_rejects_non_numeric(self):
        with self.assertRaises(ios.LauncherError):
            ios.validate_choice("x", 2, "device")

    def test_choice_rejects_out_of_range(self):
        with self.assertRaises(ios.LauncherError):
            ios.validate_choice("3", 2, "device")

    def test_available_simulators_filters_unavailable(self):
        payload = {"devices": {"runtime": [
            {"udid": "a", "isAvailable": True},
            {"udid": "b", "isAvailable": False},
            {"udid": "c"},
        ]}}
        self.assertEqual([x["udid"] for x in ios.available_simulators(payload)], ["a", "c"])

    def test_available_iphones_filters_simulators(self):
        payload = [
            {"identifier": "sim", "simulator": True, "available": True,
             "platform": "com.apple.platform.iphoneos"},
            {"identifier": "phone", "available": True,
             "platform": "com.apple.platform.iphoneos"},
            {"identifier": "offline", "available": False,
             "platform": "com.apple.platform.iphoneos"},
        ]
        self.assertEqual([x["identifier"] for x in ios.available_iphones(payload)], ["phone"])

    def test_available_iphones_accepts_wrapped_payload(self):
        payload = {"devices": [{"identifier": "phone", "available": True,
                                "platform": "com.apple.platform.iphoneos"}]}
        self.assertEqual(len(ios.available_iphones(payload)), 1)

    def test_device_identifier_normalization(self):
        self.assertEqual(ios.normalize_device_id("AB-CD"), "abcd")

    def valid_profile(self):
        return {
            "TeamIdentifier": ["ABCDEFGHIJ"],
            "ProvisionedDevices": ["aa-bb"],
            "ApplicationIdentifierPrefix": ["ABCDEFGHIJ"],
            "Entitlements": {"application-identifier": "ABCDEFGHIJ.com.dave2k.*"},
            "ExpirationDate": dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1),
        }

    def test_profile_matches_device_bundle_and_team(self):
        self.assertTrue(ios.provisioning_profile_matches(
            self.valid_profile(), "AABB", "com.dave2k.ciaogui", "ABCDEFGHIJ"
        ))

    def test_profile_rejects_other_device(self):
        self.assertFalse(ios.provisioning_profile_matches(
            self.valid_profile(), "1122", "com.dave2k.ciaogui"
        ))

    def test_profile_rejects_other_team(self):
        self.assertFalse(ios.provisioning_profile_matches(
            self.valid_profile(), "AABB", "com.dave2k.ciaogui", "KLMNOPQRST"
        ))

    def test_profile_rejects_bundle_mismatch(self):
        self.assertFalse(ios.provisioning_profile_matches(
            self.valid_profile(), "AABB", "org.example.app"
        ))

    def test_profile_rejects_expired_profile(self):
        profile = self.valid_profile()
        profile["ExpirationDate"] = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
        self.assertFalse(ios.provisioning_profile_matches(
            profile, "AABB", "com.dave2k.ciaogui"
        ))

    def test_profile_rejects_missing_device_entitlement(self):
        profile = self.valid_profile()
        profile.pop("ProvisionedDevices")
        self.assertFalse(ios.provisioning_profile_matches(
            profile, "AABB", "com.dave2k.ciaogui"
        ))

    def test_team_id_validation(self):
        self.assertTrue(ios.valid_team_id("ABCDEFGHIJ"))
        self.assertFalse(ios.valid_team_id("short"))

    def test_select_device_rejects_empty_list(self):
        with self.assertRaises(ios.LauncherError):
            ios.select_device([], "simulator", input_fn=lambda _: "")

    def test_select_device_uses_default_first(self):
        devices = [{"name": "First"}, {"name": "Second"}]
        selected = ios.select_device(devices, "simulator", input_fn=lambda _: "")
        self.assertEqual(selected["name"], "First")

    def test_select_device_selects_requested_entry(self):
        devices = [{"name": "First"}, {"name": "Second"}]
        selected = ios.select_device(devices, "simulator", input_fn=lambda _: "2")
        self.assertEqual(selected["name"], "Second")

    def test_copy_tree_replaces_existing_destination(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source"
            destination = root / "destination"
            source.mkdir()
            destination.mkdir()
            (source / "new.txt").write_text("new", encoding="utf-8")
            (destination / "old.txt").write_text("old", encoding="utf-8")
            ios.copy_tree(source, destination)
            self.assertTrue((destination / "new.txt").is_file())
            self.assertFalse((destination / "old.txt").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
