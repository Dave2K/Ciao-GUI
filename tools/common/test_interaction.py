#!/usr/bin/env python3
"""Test unitari delle primitive interattive condivise."""

from __future__ import annotations

import io
import unittest

from interaction import (
    InteractionError,
    choose_value,
    confirm_value,
    interactive_mode,
    require_value,
)


class InteractionModeTests(unittest.TestCase):
    def test_explicit_mode_overrides_tty(self):
        self.assertTrue(interactive_mode(True, stdin=io.StringIO()))
        self.assertFalse(interactive_mode(False, stdin=io.StringIO()))

    def test_automatic_mode_uses_tty(self):
        self.assertFalse(interactive_mode(None, stdin=io.StringIO()))
        class Terminal:
            def isatty(self):
                return True
        self.assertTrue(interactive_mode(None, stdin=Terminal()))


class RequiredValueTests(unittest.TestCase):
    def test_existing_value_is_preserved(self):
        self.assertEqual(require_value("  emulator-5554 ", "Seriale", interactive=False), "emulator-5554")

    def test_missing_value_fails_non_interactively(self):
        with self.assertRaisesRegex(InteractionError, "Parametro obbligatorio"):
            require_value(None, "Seriale", interactive=False)

    def test_missing_value_is_prompted(self):
        self.assertEqual(
            require_value(None, "Seriale", interactive=True, input_fn=lambda _: "emulator-5554"),
            "emulator-5554",
        )


class ChoiceTests(unittest.TestCase):
    def test_valid_value_is_preserved(self):
        self.assertEqual(
            choose_value("Profilo", ("Debug", "Release"), value="Debug", interactive=False),
            "Debug",
        )

    def test_missing_choice_fails_non_interactively(self):
        with self.assertRaisesRegex(InteractionError, "Scelta obbligatoria"):
            choose_value("Profilo", ("Debug", "Release"), interactive=False)

    def test_choice_prompts_and_retries(self):
        answers = iter(("x", "2"))
        messages = []
        selected = choose_value(
            "Profilo", {"1": "Debug", "2": "Release"},
            interactive=True, input_fn=lambda _: next(answers), output_fn=messages.append,
        )
        self.assertEqual(selected, "Release")
        self.assertTrue(any("non valida" in message for message in messages))


class ConfirmationTests(unittest.TestCase):
    def test_explicit_confirmation(self):
        self.assertTrue(confirm_value("Lasciare acceso", value=True, interactive=False))
        self.assertFalse(confirm_value("Lasciare acceso", value=False, interactive=False))

    def test_missing_confirmation_fails_non_interactively(self):
        with self.assertRaisesRegex(InteractionError, "Conferma obbligatoria"):
            confirm_value("Lasciare acceso", interactive=False)

    def test_confirmation_prompts(self):
        self.assertTrue(confirm_value("Lasciare acceso", interactive=True, input_fn=lambda _: "sì"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
