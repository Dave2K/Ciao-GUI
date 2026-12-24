import importlib.util
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).parents[1] / "cleanup-macos-metadata.py"
spec = importlib.util.spec_from_file_location("cleanup_macos_metadata", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CleanupMacOSMetadataTests(unittest.TestCase):
    def test_removes_only_appledouble_and_ds_store(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "._resource").write_text("x")
            (root / ".DS_Store").write_text("x")
            (root / "ordinary.txt").write_text("x")
            sub = root / "nested"
            sub.mkdir()
            (sub / "._nested").write_text("x")
            self.assertEqual(module.cleanup(root, output=lambda _: None), 3)
            self.assertFalse((root / "._resource").exists())
            self.assertFalse((root / ".DS_Store").exists())
            self.assertFalse((sub / "._nested").exists())
            self.assertTrue((root / "ordinary.txt").exists())

    def test_excludes_git_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = root / ".git"
            git.mkdir()
            (git / ".DS_Store").write_text("x")
            (root / ".DS_Store").write_text("x")
            self.assertEqual(module.cleanup(root, output=lambda _: None), 1)
            self.assertTrue((git / ".DS_Store").exists())

    def test_excludes_nested_git_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            nested_git = root / "nested" / ".git"
            nested_git.mkdir(parents=True)
            protected = nested_git / ".DS_Store"
            protected.write_text("x")
            ordinary = root / "nested" / "._ordinary"
            ordinary.write_text("x")

            self.assertEqual(module.cleanup(root, output=lambda _: None), 1)
            self.assertTrue(protected.exists())
            self.assertFalse(ordinary.exists())

    def test_skips_symbolic_links(self):
        if not hasattr(os, "symlink"):
            self.skipTest("symlink non disponibile")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repository"
            root.mkdir()
            with tempfile.TemporaryDirectory() as external_tmp:
                protected = Path(external_tmp) / ".DS_Store"
                protected.write_text("x")
                link = root / "._linked"
                try:
                    link.symlink_to(protected)
                except (OSError, NotImplementedError):
                    self.skipTest("creazione symlink non consentita")
                self.assertEqual(module.cleanup(root, output=lambda _: None), 0)
                self.assertTrue(protected.exists())
                self.assertTrue(link.is_symlink())

    def test_resolve_explicit_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(module.resolve_target(tmp, __file__), Path(tmp).resolve())

    def test_rejects_missing_explicit_path(self):
        with self.assertRaises(module.CleanupError):
            module.resolve_target("/path/that/does/not/exist", __file__)

    def test_repository_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "scripts" / "setup" / "cleanup.py"
            script.parent.mkdir(parents=True)
            script.touch()
            calls = []
            def runner(args, **kwargs):
                calls.append(args)
                return subprocess.CompletedProcess(args, 0, str(Path(tmp) / "Ciao-GUI") + "\n", "")
            self.assertEqual(module.repository_root(script, runner=runner), Path(tmp) / "Ciao-GUI")
            self.assertEqual(calls[0][0:2], ["git", "-C"])

    def test_rejects_non_repository(self):
        def runner(args, **kwargs):
            return subprocess.CompletedProcess(args, 128, "", "not a git repository")
        with self.assertRaises(module.CleanupError):
            module.repository_root(__file__, runner=runner)

    def test_argument_parser(self):
        args = module.parse_arguments(["-path", "/tmp"])
        self.assertEqual(args.path, "/tmp")
        self.assertIsNone(module.parse_arguments([]).path)

    def test_wait_for_close_prompts_on_interactive_terminal(self):
        class InteractiveInput:
            @staticmethod
            def isatty():
                return True

        with patch.object(module.sys, "stdin", InteractiveInput()):
            with patch("builtins.input") as prompt:
                module.wait_for_close()
        prompt.assert_called_once_with("Premi INVIO per chiudere...")

    def test_wait_for_close_skips_non_interactive_input(self):
        class NonInteractiveInput:
            @staticmethod
            def isatty():
                return False

        with patch.object(module.sys, "stdin", NonInteractiveInput()):
            with patch("builtins.input") as prompt:
                module.wait_for_close()
        prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
