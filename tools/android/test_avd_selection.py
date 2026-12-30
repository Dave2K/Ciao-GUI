"""Test unitari per la scoperta e la selezione degli AVD."""

from __future__ import annotations

import subprocess
import unittest
from unittest import mock

import avd_selection as AVD


def completed(stdout: str = "", returncode: int = 0) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], returncode, stdout, "")


class AvailableAvdTests(unittest.TestCase):
    def test_lists_installed_avds_without_duplicates(self):
        with mock.patch.object(AVD.subprocess, "run", return_value=completed("Pixel_8\nTablet\nPixel_8\n")) as run:
            self.assertEqual(AVD.list_available_avds("/sdk/emulator"), ["Pixel_8", "Tablet"])
        run.assert_called_once_with(
            ["/sdk/emulator", "-list-avds"],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            check=False,
        )

    def test_empty_avd_list_is_returned_as_empty(self):
        with mock.patch.object(AVD.subprocess, "run", return_value=completed()):
            self.assertEqual(AVD.list_available_avds("emulator"), [])

    def test_list_failure_is_reported(self):
        with mock.patch.object(AVD.subprocess, "run", return_value=completed("SDK error", 1)):
            with self.assertRaisesRegex(AVD.AvdSelectionError, "SDK error"):
                AVD.list_available_avds("emulator")

    def test_missing_avd_list_stops_without_prompt_or_creation(self):
        output: list[str] = []
        with (
            mock.patch.object(AVD, "list_available_avds", return_value=[]),
            mock.patch.object(AVD, "choose_value", side_effect=AssertionError("non deve chiedere una scelta")),
        ):
            with self.assertRaisesRegex(
                AVD.AvdSelectionError,
                "Nessun AVD installato. Esecuzione interrotta; nessun AVD viene creato automaticamente.",
            ):
                AVD.choose_avd("emulator", interactive=True, output_fn=output.append)
        self.assertEqual(output, [])

    def test_installed_avd_selection_shows_list_and_uses_numeric_choice(self):
        output: list[str] = []
        with (
            mock.patch.object(AVD, "list_available_avds", return_value=["Pixel_8", "Tablet"]),
            mock.patch.object(AVD, "running_avds", return_value={}),
        ):
            selected = AVD.choose_avd(
                "emulator", interactive=True,
                input_fn=lambda _prompt: "2", output_fn=output.append,
            )
        self.assertEqual(selected, "Tablet")
        self.assertIn("  1) Pixel_8", output)
        self.assertIn("  2) Tablet", output)

    def test_single_installed_avd_is_selected_without_prompt(self):
        output: list[str] = []
        with (
            mock.patch.object(AVD, "list_available_avds", return_value=["Pixel_8"]),
            mock.patch.object(AVD, "running_avds", return_value={}),
        ):
            selected = AVD.choose_avd(
                "emulator", interactive=True,
                input_fn=lambda _prompt: self.fail("non deve chiedere una scelta"),
                output_fn=output.append,
            )
        self.assertEqual(selected, "Pixel_8")
        self.assertTrue(any("verrà avviato Pixel_8" in line for line in output))

    def test_single_running_avd_is_selected_without_prompt(self):
        output: list[str] = []
        with (
            mock.patch.object(AVD, "list_available_avds", return_value=["Pixel_8", "Tablet"]),
            mock.patch.object(AVD, "running_avds", return_value={"Tablet": "emulator-5556"}),
        ):
            selected = AVD.choose_avd(
                "emulator", interactive=True,
                input_fn=lambda _prompt: self.fail("non deve chiedere una scelta"),
                output_fn=output.append,
            )
        self.assertEqual(selected, "Tablet")
        self.assertTrue(any("emulator-5556" in line for line in output))

    def test_multiple_running_avds_prompt_only_for_running_devices(self):
        output: list[str] = []
        with (
            mock.patch.object(AVD, "list_available_avds", return_value=["Pixel_8", "Tablet", "Fold"]),
            mock.patch.object(
                AVD, "running_avds",
                return_value={"Pixel_8": "emulator-5554", "Tablet": "emulator-5556"},
            ),
        ):
            selected = AVD.choose_avd(
                "emulator", interactive=True,
                input_fn=lambda _prompt: "2", output_fn=output.append,
            )
        self.assertEqual(selected, "Tablet")
        self.assertIn("  1) Pixel_8", output)
        self.assertIn("  2) Tablet", output)
        self.assertNotIn("  3) Fold", output)

    def test_explicit_selection_must_be_in_installed_list(self):
        with mock.patch.object(AVD, "list_available_avds", return_value=["Pixel_8"]):
            with self.assertRaisesRegex(AVD.AvdSelectionError, "non installato"):
                AVD.choose_avd("emulator", selected="Missing", interactive=False)

    def test_non_interactive_selection_requires_an_explicit_value(self):
        with (
            mock.patch.object(AVD, "list_available_avds", return_value=["Pixel_8", "Tablet"]),
            mock.patch.object(AVD, "running_avds", return_value={}),
        ):
            with self.assertRaisesRegex(AVD.AvdSelectionError, "Scelta obbligatoria"):
                AVD.choose_avd("emulator", interactive=False)


class RunningAvdTests(unittest.TestCase):
    def test_running_avd_menu_selects_by_name_and_returns_serial(self):
        outputs = [
            completed("Pixel_8\nTablet\n"),
            completed("List of devices attached\nemulator-5554 device\nemulator-5556 device\n"),
            completed("Pixel_8\n"),
            completed("Tablet\n"),
        ]
        output: list[str] = []
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            serial = AVD.choose_running_avd(
                "adb", "emulator", interactive=True,
                input_fn=lambda _prompt: "2", output_fn=output.append,
            )
        self.assertEqual(serial, "emulator-5556")
        self.assertIn("  1) Pixel_8", output)
        self.assertIn("  2) Tablet", output)

    def test_single_running_avd_is_selected_without_prompt(self):
        outputs = [
            completed("Pixel_8\n"),
            completed("List of devices attached\nemulator-5554 device\n"),
            completed("Pixel_8\n"),
        ]
        output: list[str] = []
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            serial = AVD.choose_running_avd(
                "adb", "emulator", interactive=True,
                input_fn=lambda _prompt: self.fail("non deve chiedere una scelta"),
                output_fn=output.append,
            )
        self.assertEqual(serial, "emulator-5554")
        self.assertTrue(any("selezione automatica" in line for line in output))

    def test_requested_serial_must_be_a_connected_installed_avd(self):
        outputs = [
            completed("Pixel_8\n"),
            completed("List of devices attached\nemulator-5554 device\n"),
            completed("Pixel_8\n"),
        ]
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            self.assertEqual(
                AVD.choose_running_avd("adb", "emulator", requested_serial="emulator-5554"),
                "emulator-5554",
            )
        outputs = [
            completed("Pixel_8\n"),
            completed("List of devices attached\nR58M123456 device\n"),
        ]
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            with self.assertRaisesRegex(AVD.AvdSelectionError, "non corrisponde a un AVD"):
                AVD.choose_running_avd("adb", "emulator", requested_serial="R58M123456")

    def test_requested_avd_name_selects_matching_running_device_without_prompt(self):
        outputs = [
            completed("Pixel_8\nTablet\n"),
            completed("List of devices attached\nemulator-5554 device\nemulator-5556 device\n"),
            completed("Pixel_8\n"),
            completed("Tablet\n"),
        ]
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            self.assertEqual(
                AVD.choose_running_avd(
                    "adb", "emulator", requested_avd_name="Tablet",
                    input_fn=lambda _prompt: self.fail("non deve chiedere una scelta"),
                ),
                "emulator-5556",
            )

    def test_no_running_avd_is_reported(self):
        outputs = [
            completed("Pixel_8\n"),
            completed("List of devices attached\n"),
        ]
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            with self.assertRaisesRegex(AVD.AvdSelectionError, "Nessun AVD è attualmente avviato"):
                AVD.choose_running_avd("adb", "emulator", interactive=True)

    def test_serial_is_resolved_to_installed_avd_name(self):
        outputs = [
            completed("Pixel_8\n"),
            completed("List of devices attached\nemulator-5554 device\n"),
            completed("Pixel_8\n"),
        ]
        with mock.patch.object(AVD.subprocess, "run", side_effect=outputs):
            self.assertEqual(
                AVD.avd_name_for_serial("adb", "emulator", "emulator-5554"),
                "Pixel_8",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
