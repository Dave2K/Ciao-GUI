#!/usr/bin/env python3
"""Test isolati per la diagnostica Android SDK XML."""

from __future__ import annotations

import importlib.util
import tempfile
from contextlib import redirect_stdout
from io import StringIO
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "diagnose-sdk-xml-warning.py"
SPEC = importlib.util.spec_from_file_location("diagnose_sdk_xml_warning", SCRIPT)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Impossibile caricare lo script sotto test: {SCRIPT}")
DIAG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DIAG)


class DiagnosticTests(unittest.TestCase):
    def test_command_output_returns_exit_code_and_combined_output(self):
        completed = mock.Mock(returncode=3, stdout="stdout\nstderr")
        with mock.patch.object(DIAG.subprocess, "run", return_value=completed):
            code, output = DIAG.command_output(["tool", "--version"])
        self.assertEqual(code, 3)
        self.assertEqual(output, "stdout\nstderr")

    def test_command_output_handles_missing_executable(self):
        with mock.patch.object(DIAG.subprocess, "run", side_effect=FileNotFoundError):
            code, output = DIAG.command_output(["missing-tool"])
        self.assertEqual(code, 127)
        self.assertIn("missing-tool", output)

    def test_command_output_runs_without_timeout_limit(self):
        completed = mock.Mock(returncode=0, stdout="finished")
        with mock.patch.object(DIAG.subprocess, "run", return_value=completed) as run:
            code, output = DIAG.command_output(["tool", "--version"])
        self.assertEqual(code, 0)
        self.assertEqual(output, "finished")
        self.assertNotIn("timeout", run.call_args.kwargs)
    def test_reporter_keeps_details_off_terminal_by_default(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "report.txt"
            output = StringIO()
            with redirect_stdout(output):
                reporter = DIAG.Reporter(path)
                reporter.write("diagnostic line")
                reporter.close()
            self.assertEqual(path.read_text(encoding="utf-8"), "diagnostic line\n")
            self.assertEqual(output.getvalue(), "")

    def test_reporter_verbose_prints_details_and_writes_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "report.txt"
            output = StringIO()
            with redirect_stdout(output):
                reporter = DIAG.Reporter(path, verbose=True)
                reporter.write("diagnostic line")
                reporter.close()
            self.assertEqual(path.read_text(encoding="utf-8"), "diagnostic line\n")
            self.assertEqual(output.getvalue(), "diagnostic line\n")

    def test_reporter_sections_are_silent_by_default(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "report.txt"
            output = StringIO()
            with redirect_stdout(output):
                reporter = DIAG.Reporter(path)
                reporter.section("IDENTIFICAZIONE")
                reporter.close()
            self.assertEqual(output.getvalue(), "")
            self.assertIn("IDENTIFICAZIONE", path.read_text(encoding="utf-8"))

    def test_grep_file_includes_requested_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "build.log"
            path.write_text("before\nwarning SDK XML\nafter\n", encoding="utf-8")
            self.assertEqual(
                DIAG.grep_file(path, DIAG.WARNING_RE, 1, 1, 10),
                ["1: before", "2: warning SDK XML", "3: after"],
            )

    def test_grep_file_returns_empty_for_unreadable_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(
                DIAG.grep_file(Path(temporary) / "missing.log", DIAG.WARNING_RE, 1, 1, 10),
                [],
            )

    def test_grep_file_limits_bytes_read(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "large.log"
            path.write_text("warning SDK XML\n" + "x" * 100, encoding="utf-8")
            matches = DIAG.grep_file(path, DIAG.WARNING_RE, 0, 0, 10, max_bytes=20)
            self.assertEqual(matches[0], "1: warning SDK XML")
            self.assertIn("[contenuto limitato ai primi 20 byte]", matches)

    def test_iter_files_limits_results_and_ignores_directories(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "one.xml").write_text("<sdk/>", encoding="utf-8")
            (root / "nested").mkdir()
            (root / "nested" / "two.xml").write_text("<sdk/>", encoding="utf-8")
            files = list(DIAG.iter_files(root, "*.xml", limit=1))
            self.assertEqual(len(files), 1)
            self.assertTrue(files[0].is_file())

    def test_iter_gradle_daemon_logs_uses_known_paths_and_honors_limit(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            home = Path(temporary) / "home"
            build_daemon = root / "build/android/cache/gradle/user-home/daemon/9.3.1"
            home_daemon = home / ".gradle/daemon/9.3.1"
            nested = build_daemon / "nested"
            nested.mkdir(parents=True)
            home_daemon.mkdir(parents=True)
            build_log = build_daemon / "daemon-1.out.log"
            home_log = home_daemon / "daemon-2.out.log"
            build_log.write_text("build daemon", encoding="utf-8")
            home_log.write_text("home daemon", encoding="utf-8")
            (home_daemon / "unrelated.log").write_text("ignore", encoding="utf-8")
            (nested / "daemon-3.out.log").write_text("ignore nested", encoding="utf-8")

            self.assertEqual(
                list(DIAG.iter_gradle_daemon_logs(root, home, limit=1)),
                [build_log],
            )
            self.assertEqual(
                list(DIAG.iter_gradle_daemon_logs(root, home, limit=20)),
                [build_log, home_log],
            )

    def test_show_file_omits_missing_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "missing.txt"
            with tempfile.TemporaryFile(mode="w+t", encoding="utf-8") as capture:
                reporter = mock.Mock()
                DIAG.show_file(reporter, path)
                reporter.write.assert_not_called()

    def test_collect_reports_sdk_metadata_and_warning_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "repo"
            home = Path(temporary) / "home"
            sdk = home / "Android" / "Sdk"
            (root / "build/android/logs").mkdir(parents=True)
            (sdk / "platforms/android-37").mkdir(parents=True)
            (sdk / "platforms/android-37" / "source.properties").write_text(
                "Pkg.Revision=37.0\nPkg.Path=platforms;android-37\n", encoding="utf-8"
            )
            (sdk / "package.xml").write_text(
                '<repository xmlns="urn:test" schemaVersion="4">\n<localPackage/>\n',
                encoding="utf-8",
            )
            (root / "build/android/logs/build.log").write_text(
                "starting\nSDK processing warning: only understands SDK XML versions up to 3\nfinished\n",
                encoding="utf-8",
            )
            daemon_dir = root / "build/android/cache/gradle/user-home/daemon/9.3.1"
            daemon_dir.mkdir(parents=True)
            (daemon_dir / "daemon-123.out.log").write_text(
                "daemon SDK processing warning\n", encoding="utf-8"
            )
            (root / "sources/apps/native/android").mkdir(parents=True)
            report_path = Path(temporary) / "report.txt"
            reporter = DIAG.Reporter(report_path)
            with mock.patch.object(DIAG, "command_output", return_value=(0, "mocked output")), \
                 mock.patch.object(DIAG.shutil, "which", return_value=None):
                DIAG.collect(reporter, root, home, sdk)
            reporter.close()
            report = report_path.read_text(encoding="utf-8")
            self.assertIn("VERSIONI E PACCHETTI SDK INSTALLATI", report)
            self.assertIn("Pkg.Revision=37.0", report)
            self.assertIn("schemaVersion=\"4\"", report)
            self.assertIn("only understands SDK XML versions", report)
            self.assertIn("daemon SDK processing warning", report)
            self.assertIn("LOG DEMON GRADLE: RICERCA MIRATA DEL WARNING", report)
            self.assertIn("Nessuna configurazione o componente è stato modificato.", report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
