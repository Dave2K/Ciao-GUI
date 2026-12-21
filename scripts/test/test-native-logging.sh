#!/usr/bin/env bash
# Collaudo mirato del logging Native Linux e del collegamento MessageBox -> logger.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
pass() { printf 'PASS: %s\n' "$*"; }

[[ "$(git branch --show-current)" == "da-sistemare" ]] || fail "eseguire sul branch da-sistemare"
command -v cargo >/dev/null 2>&1 || fail "cargo non disponibile"
command -v rustc >/dev/null 2>&1 || fail "rustc non disponibile"
command -v python3 >/dev/null 2>&1 || fail "python3 non disponibile"

export CARGO_TARGET_DIR="$ROOT/build/linux/native/cargo"

echo "===== 1/3 TEST RUST DEL WORKSPACE ====="
cargo test --locked -p ciao-core -p ciao-i18n -p ciao-gui-native
pass "test Rust dei tre package"

echo
echo "===== 2/3 COLLEGAMENTO MESSAGEBOX -> LOGGER ====="
python3 - "$ROOT" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
lib = (root / "sources/apps/native/src/lib.rs").read_text()
slint = (root / "sources/apps/native/ui/main.slint").read_text()
dialog = (root / "sources/apps/native/ui/components/app_dialog.slint").read_text()
android = (root / "sources/apps/native/src/android.rs").read_text()
logging = (root / "sources/apps/native/src/logging.rs").read_text()
cloud = (root / "sources/apps/native/src/todo/cloud_transfer.rs").read_text()
cloud_error_start = cloud.index("fn show_cloud_error(")
cloud_error_end = cloud.index("\n}\n", cloud_error_start) + 3
cloud_error = cloud[cloud_error_start:cloud_error_end]

checks = {
    "callback Rust registrata": "window.on_log_message_dialog(" in lib,
    "gli errori del MessageBox arrivano a logging::error": (
        "if is_error {" in lib and 'logging::error(format_args!("{full_message}"));' in lib
    ),
    "gli avvisi non-errori usano logging::info": (
        'logging::info(format_args!("{full_message}"));' in lib
    ),
    "i dialoghi inoltrano l'evento presented": (
        "presented(heading, message, detail, is_error) =>" in slint
        and "root.log_message_dialog(heading, message, detail, is_error);" in slint
    ),
    "AppDialog emette presented quando opened diventa true": (
        "changed opened =>" in dialog
        and "root.presented(root.heading, root.message, root.detail, root.is_error);" in dialog
    ),
    "android_main inizializza il logger comune prima di Slint": (
        "fn android_main(" in android
        and android.index("crate::logging::init();", android.index("fn android_main("))
            < android.index("slint::android::init(", android.index("fn android_main("))
        and "crate::logging::install_panic_hook();" in android
    ),
    "il logger comune inoltra a Logcat i livelli ERROR/WARN/INFO/DEBUG": (
        'write_android_record(level, &line);' in logging
        and '__android_log_write(priority, tag.as_ptr(), message.as_ptr());' in logging
        and all(f'"{level}" => {priority}' in logging for level, priority in
                (("ERROR", 6), ("WARN", 5), ("INFO", 4), ("DEBUG", 3)))
    ),
    "gli errori Google Drive non vengono registrati due volte prima del MessageBox": (
        "window.set_todo_cloud_error_open(true);" in cloud_error
        and "logging::error(" not in cloud_error
    ),
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + ": " + label)
if not all(checks.values()):
    raise SystemExit(1)
print("NOTA: questi controlli verificano il cablaggio nel sorgente, non il rendering grafico runtime.")
PY
pass "cablaggio sorgente MessageBox/logger"

echo
echo "===== 3/4 TEST UNITARI WRITE/FLUSH ====="
TEST_BIN="$(mktemp)"
rustc --edition=2021 --test sources/apps/native/src/logging.rs -o "$TEST_BIN"
"$TEST_BIN"
rm -f "$TEST_BIN"
pass "test unitari write, flush e sink funzionante"

echo
echo "===== 4/4 PROVA RUNTIME DEL LOGGER ====="
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cat > "$TMP/logger_probe.rs" <<'RS'
#![allow(dead_code)]
#[path = "__LOGGING_SOURCE__"]
mod logging;

fn main() {
    logging::init();
    logging::info(format_args!("CIAO_GUI_TEST_INFO"));
    logging::error(format_args!("CIAO_GUI_TEST_ERROR"));
}
RS
sed -i "s|__LOGGING_SOURCE__|$ROOT/sources/apps/native/src/logging.rs|" "$TMP/logger_probe.rs"
rustc --edition=2021 "$TMP/logger_probe.rs" -o "$TMP/logger_probe"

mkdir -p "$TMP/logs"
CIAO_GUI_LOG_DIR="$TMP/logs" "$TMP/logger_probe" 2>"$TMP/stderr.log"
mapfile -t LOGS < <(find "$TMP/logs" -maxdepth 1 -type f -name 'ciao-gui-*.log' -print)
[[ "${#LOGS[@]}" -eq 1 ]] || fail "atteso un solo file log, trovati ${#LOGS[@]}"
LOG="${LOGS[0]}"

for marker in CIAO_GUI_TEST_INFO CIAO_GUI_TEST_ERROR; do
    [[ "$(grep -Fc "$marker" "$LOG")" -eq 1 ]] || fail "$marker non compare esattamente una volta nel file"
    [[ "$(grep -Fc "$marker" "$TMP/stderr.log")" -eq 1 ]] || fail "$marker non compare esattamente una volta su stderr"
done
INFO_LINE="$(grep -n 'CIAO_GUI_TEST_INFO' "$LOG" | cut -d: -f1)"
ERROR_LINE="$(grep -n 'CIAO_GUI_TEST_ERROR' "$LOG" | cut -d: -f1)"
(( INFO_LINE < ERROR_LINE )) || fail "ordine INFO/ERROR non corretto"
pass "INFO ed ERROR scritti una sola volta su file e stderr, nell'ordine corretto"

printf 'file' > "$TMP/not-a-directory"
CIAO_GUI_LOG_DIR="$TMP/not-a-directory/child" "$TMP/logger_probe" 2>"$TMP/fallback.log"
grep -Fq 'Impossibile aprire il file di log' "$TMP/fallback.log" || fail "manca l'avviso di fallback"
grep -Fq 'CIAO_GUI_TEST_ERROR' "$TMP/fallback.log" || fail "logger non continua su stderr dopo errore apertura file"
pass "fallback su stderr quando il file log non può essere aperto"

echo
echo "===== LIMITI NON COPERTI DA QUESTO TEST ====="
echo "DA VERIFICARE MANUALMENTE: apertura visiva del MessageBox dopo la registrazione."
echo "WRITE/FLUSH: guasti simulati nei test unitari; resta la conferma pratica sul filesystem Kubuntu."
echo "UI: il callback è invocato sul cambio sincrono di opened; il rendering grafico resta da verificare manualmente."
echo "ESITO: test Rust, cablaggio statico, write/flush simulati e logger runtime; test UI end-to-end non eseguito."
