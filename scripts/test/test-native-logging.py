#!/usr/bin/env python3
"""Collaudo mirato del logging Native Linux e del collegamento MessageBox/logger."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common.project_config import ProjectConfigError, load_project_config, resolve_build_layout_path  # noqa: E402

LOGGING_SOURCE = Path("sources/apps/native/src/logging.rs")

CHECKS = {
    "callback Rust registrata": lambda lib, slint, dialog, android, logging, cloud: "window.on_log_message_dialog(" in lib,
    "gli errori del MessageBox arrivano a logging::error": lambda lib, slint, dialog, android, logging, cloud: "if is_error {" in lib and 'logging::error(format_args!("{full_message}"));' in lib,
    "gli avvisi non-errori usano logging::info": lambda lib, slint, dialog, android, logging, cloud: 'logging::info(format_args!("{full_message}"));' in lib,
    "i dialoghi inoltrano l'evento presented": lambda lib, slint, dialog, android, logging, cloud: "presented(heading, message, detail, is_error) =>" in slint and "root.log_message_dialog(heading, message, detail, is_error);" in slint,
    "AppDialog emette presented quando opened diventa true": lambda lib, slint, dialog, android, logging, cloud: "changed opened =>" in dialog and "root.presented(root.heading, root.message, root.detail, root.is_error);" in dialog,
    "android_main inizializza il logger comune prima di Slint": lambda lib, slint, dialog, android, logging, cloud: "fn android_main(" in android and android.index("crate::logging::init();", android.index("fn android_main(")) < android.index("slint::android::init(", android.index("fn android_main(")) and "crate::logging::install_panic_hook();" in android,
    "il logger comune inoltra a Logcat i livelli ERROR/WARN/INFO/DEBUG": lambda lib, slint, dialog, android, logging, cloud: "write_android_record(level, &line);" in logging and "__android_log_write(priority, tag.as_ptr(), message.as_ptr());" in logging and all(f'"{level}" => {priority}' in logging for level, priority in (("ERROR", 6), ("WARN", 5), ("INFO", 4), ("DEBUG", 3))),
    "gli errori Google Drive non vengono registrati due volte prima del MessageBox": lambda lib, slint, dialog, android, logging, cloud: "window.set_todo_cloud_error_open(true);" in cloud and "logging::error(" not in cloud,
}


def run(command: list[str], *, cwd: Path = ROOT, env: dict[str, str] | None = None) -> None:
    print("$ " + subprocess.list2cmdline(command), flush=True)
    completed = subprocess.run(command, cwd=cwd, env=env, check=False)
    if completed.returncode:
        raise RuntimeError(f"Comando fallito (exit {completed.returncode}): {command[0]}")


def source_checks(root: Path = ROOT) -> list[str]:
    paths = [
        root / "sources/apps/native/src/lib.rs",
        root / "sources/apps/native/ui/main.slint",
        root / "sources/apps/native/ui/components/app_dialog.slint",
        root / "sources/apps/native/src/android.rs",
        root / "sources/apps/native/src/logging.rs",
        root / "sources/apps/native/src/todo/cloud_transfer.rs",
    ]
    lib, slint, dialog, android, logging, cloud = [path.read_text(encoding="utf-8") for path in paths]
    cloud_start = cloud.find("fn show_cloud_error(")
    if cloud_start < 0:
        cloud = ""
    else:
        cloud_end = cloud.find("\n}\n", cloud_start)
        cloud = cloud[cloud_start:] if cloud_end < 0 else cloud[cloud_start : cloud_end + 3]
    contents = (lib, slint, dialog, android, logging, cloud)
    return [label for label, check in CHECKS.items() if not check(*contents)]


def rust_string_literal(value: str) -> str:
    hashes = "#"
    while f'"{hashes}' in value:
        hashes += "#"
    return f'r{hashes}"{value}"{hashes}'


def verify_runtime_records(log_text: str, stderr_text: str) -> list[str]:
    errors: list[str] = []
    for marker in ("CIAO_GUI_TEST_INFO", "CIAO_GUI_TEST_ERROR"):
        if log_text.count(marker) != 1:
            errors.append(f"{marker} non compare esattamente una volta nel file")
        if stderr_text.count(marker) != 1:
            errors.append(f"{marker} non compare esattamente una volta su stderr")
    if "CIAO_GUI_TEST_INFO" in log_text and "CIAO_GUI_TEST_ERROR" in log_text:
        if log_text.index("CIAO_GUI_TEST_INFO") >= log_text.index("CIAO_GUI_TEST_ERROR"):
            errors.append("ordine INFO/ERROR non corretto")
    return errors


def main() -> int:
    print("===== 1/4 TEST RUST DEL WORKSPACE =====", flush=True)
    for executable in ("git", "cargo", "rustc"):
        if shutil.which(executable) is None:
            print(f"FAIL: {executable} non disponibile", file=sys.stderr)
            return 1
    env = os.environ.copy()
    if not env.get("CARGO_TARGET_DIR"):
        try:
            project = load_project_config(ROOT)
            env["CARGO_TARGET_DIR"] = str(resolve_build_layout_path(
                ROOT, project, "host.kubuntu", "target.native-linux-desktop", "native/cargo",
            ))
        except ProjectConfigError as error:
            print(f"FAIL: configurazione build Native non valida: {error}", file=sys.stderr)
            return 1
    try:
        run([sys.executable, str(ROOT / "scripts/test/tests/test_native_logging.py"), "-v"])
        print("PASS: test unitari Python del runner")
        run(["cargo", "test", "--locked", "-p", "ciao-core", "-p", "ciao-i18n", "-p", "ciao-gui-native"], env=env)
        print("PASS: test Rust dei tre package")

        print("\n===== 2/4 COLLEGAMENTO MESSAGEBOX -> LOGGER =====", flush=True)
        failures = source_checks()
        for label in CHECKS:
            print(("FAIL" if label in failures else "PASS") + ": " + label)
        if failures:
            raise RuntimeError("controlli statici MessageBox/logger non superati")
        print("PASS: cablaggio sorgente MessageBox/logger")

        print("\n===== 3/4 TEST UNITARI WRITE/FLUSH =====", flush=True)
        with tempfile.TemporaryDirectory(prefix="ciao-logging-unit-") as temp:
            test_binary = Path(temp) / "logging-tests"
            run(["rustc", "--edition=2021", "--test", str(ROOT / LOGGING_SOURCE), "-o", str(test_binary)])
            run([str(test_binary)])
        print("PASS: test unitari write, flush e sink funzionante")

        print("\n===== 4/4 PROVA RUNTIME DEL LOGGER =====", flush=True)
        with tempfile.TemporaryDirectory(prefix="ciao-logging-runtime-") as temp:
            temp_dir = Path(temp)
            probe_source = temp_dir / "logger_probe.rs"
            probe_binary = temp_dir / "logger_probe"
            probe_source.write_text(
                "#![allow(dead_code)]\n"
                f'#[path = {rust_string_literal(str((ROOT / LOGGING_SOURCE).resolve()))}]\n'
                "mod logging;\n"
                "fn main() {\n"
                '    logging::init();\n'
                '    logging::info(format_args!("CIAO_GUI_TEST_INFO"));\n'
                '    logging::error(format_args!("CIAO_GUI_TEST_ERROR"));\n'
                "}\n",
                encoding="utf-8",
            )
            run(["rustc", "--edition=2021", str(probe_source), "-o", str(probe_binary)])
            logs_dir = temp_dir / "logs"
            logs_dir.mkdir()
            runtime_env = env.copy()
            runtime_env["CIAO_GUI_LOG_DIR"] = str(logs_dir)
            result = subprocess.run([str(probe_binary)], cwd=ROOT, env=runtime_env, text=True, capture_output=True, check=False)
            if result.returncode:
                raise RuntimeError(f"logger probe fallito (exit {result.returncode}): {result.stderr}")
            log_files = list(logs_dir.glob("ciao-gui-*.log"))
            if len(log_files) != 1:
                raise RuntimeError(f"atteso un solo file log, trovati {len(log_files)}")
            failures = verify_runtime_records(log_files[0].read_text(encoding="utf-8"), result.stderr)
            if failures:
                raise RuntimeError("; ".join(failures))
            print("PASS: INFO ed ERROR scritti una sola volta su file e stderr, nell'ordine corretto")

            not_directory = temp_dir / "not-a-directory"
            not_directory.write_text("file", encoding="utf-8")
            fallback_env = env.copy()
            fallback_env["CIAO_GUI_LOG_DIR"] = str(not_directory / "child")
            fallback = subprocess.run([str(probe_binary)], cwd=ROOT, env=fallback_env, text=True, capture_output=True, check=False)
            if fallback.returncode:
                raise RuntimeError(f"logger fallback fallito (exit {fallback.returncode})")
            if "Impossibile aprire il file di log" not in fallback.stderr or "CIAO_GUI_TEST_ERROR" not in fallback.stderr:
                raise RuntimeError("fallback su stderr non rilevato dopo errore apertura file")
            print("PASS: fallback su stderr quando il file log non può essere aperto")

        print("\n===== LIMITI NON COPERTI DA QUESTO TEST =====")
        print("DA VERIFICARE MANUALMENTE: apertura visiva del MessageBox dopo la registrazione.")
        print("WRITE/FLUSH: guasti simulati nei test unitari; resta la conferma pratica sul filesystem Kubuntu.")
        print("UI: il callback è invocato sul cambio sincrono di opened; il rendering grafico resta da verificare manualmente.")
        print("ESITO: test Rust, cablaggio statico, write/flush simulati e logger runtime; test UI end-to-end non eseguito.")
        return 0
    except (OSError, RuntimeError, ValueError, IndexError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
