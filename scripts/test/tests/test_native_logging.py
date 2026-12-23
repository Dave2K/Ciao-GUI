from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "test-native-logging.py"
SPEC = importlib.util.spec_from_file_location("native_logging", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class NativeLoggingTests(unittest.TestCase):
    def test_rust_string_literal_escapes_quotes_and_newlines(self):
        value = 'a"b\\c\n'
        literal = MODULE.rust_string_literal(value)
        self.assertEqual(literal, 'r#"a"b\\c\n"#')
        self.assertIn(value, literal)

    def test_runtime_records_accept_expected_single_occurrences(self):
        log = "INFO CIAO_GUI_TEST_INFO\nERROR CIAO_GUI_TEST_ERROR\n"
        self.assertEqual(MODULE.verify_runtime_records(log, log), [])

    def test_runtime_records_reject_duplicate_file_marker(self):
        log = "INFO CIAO_GUI_TEST_INFO\nINFO CIAO_GUI_TEST_INFO\nERROR CIAO_GUI_TEST_ERROR\n"
        self.assertIn("CIAO_GUI_TEST_INFO non compare esattamente una volta nel file", MODULE.verify_runtime_records(log, log))

    def test_runtime_records_reject_missing_stderr_marker(self):
        log = "INFO CIAO_GUI_TEST_INFO\nERROR CIAO_GUI_TEST_ERROR\n"
        self.assertIn("CIAO_GUI_TEST_ERROR non compare esattamente una volta su stderr", MODULE.verify_runtime_records(log, "INFO CIAO_GUI_TEST_INFO\n"))

    def test_runtime_records_reject_wrong_order(self):
        log = "ERROR CIAO_GUI_TEST_ERROR\nINFO CIAO_GUI_TEST_INFO\n"
        self.assertIn("ordine INFO/ERROR non corretto", MODULE.verify_runtime_records(log, log))

    def test_source_checks_pass_for_complete_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            files = {
                "sources/apps/native/src/lib.rs": 'window.on_log_message_dialog(\nif is_error { logging::error(format_args!("{full_message}")); } logging::info(format_args!("{full_message}"));',
                "sources/apps/native/ui/main.slint": "presented(heading, message, detail, is_error) => root.log_message_dialog(heading, message, detail, is_error);",
                "sources/apps/native/ui/components/app_dialog.slint": "changed opened => root.presented(root.heading, root.message, root.detail, root.is_error);",
                "sources/apps/native/src/android.rs": "fn android_main() { crate::logging::init(); crate::logging::install_panic_hook(); slint::android::init(); }",
                "sources/apps/native/src/logging.rs": 'write_android_record(level, &line); __android_log_write(priority, tag.as_ptr(), message.as_ptr()); "ERROR" => 6 "WARN" => 5 "INFO" => 4 "DEBUG" => 3',
                "sources/apps/native/src/todo/cloud_transfer.rs": "fn show_cloud_error() {\n window.set_todo_cloud_error_open(true);\n}\n",
            }
            for relative, content in files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
            self.assertEqual(MODULE.source_checks(root), [])

    def test_source_checks_report_missing_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for relative in (
                "sources/apps/native/src/lib.rs",
                "sources/apps/native/ui/main.slint",
                "sources/apps/native/ui/components/app_dialog.slint",
                "sources/apps/native/src/android.rs",
                "sources/apps/native/src/logging.rs",
                "sources/apps/native/src/todo/cloud_transfer.rs",
            ):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("", encoding="utf-8")
            self.assertEqual(len(MODULE.source_checks(root)), len(MODULE.CHECKS))


if __name__ == "__main__":
    unittest.main(verbosity=2)
