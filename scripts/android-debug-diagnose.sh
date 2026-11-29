#!/usr/bin/env bash
# Raccoglie in un solo report i dati necessari per diagnosticare CodeLLDB su Android.
# Non modifica l'emulatore: legge processi, log, socket e port forwarding.
set -uo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/$(basename -- "$REPO_DIR")-build"
APP_ID="com.dave2k.ciaogui"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
ADB="$SDK/platform-tools/adb"
NDK="${ANDROID_NDK_ROOT:-$SDK/ndk/${ANDROID_NDK_VERSION:-30.0.16248370}}"
LOG_DIR="$HOME/.android"
SERVER_LOG="$LOG_DIR/ciao-gui-lldb-server.log"
ARTIFACTS_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux}"
DEBUG_EXECUTABLE="$ARTIFACTS_DIR/android-debug-support/app_process64"
LOCAL_SO="$ARTIFACTS_DIR/x86_64-linux-android/debug/libciao_gui_native.so"

mkdir -p "$LOG_DIR" 2>/dev/null || true
STAMP="$(date +%Y%m%d-%H%M%S)"
REPORT="$LOG_DIR/ciao-gui-debug-diagnostic-$STAMP.txt"
exec > >(tee "$REPORT") 2>&1

section() {
    printf '\n\n========== %s ==========\n' "$1"
}

section "IDENTIFICAZIONE HOST"
date --iso-8601=seconds 2>/dev/null || date
printf 'Host: '
hostname 2>/dev/null || true
uname -a
printf 'Repository: '
git -C "$(cd -- "$(dirname -- "$0")/.." && pwd)" rev-parse --short HEAD 2>/dev/null || echo "non disponibile"
printf 'Android SDK: %s\nNDK: %s\n' "$SDK" "$NDK"
printf 'Artefatti: %s\n' "$ARTIFACTS_DIR"

section "ADB E DISPOSITIVI"
if [ ! -x "$ADB" ]; then
    echo "ERRORE: adb non trovato o non eseguibile: $ADB"
    echo "Report: $REPORT"
    exit 1
fi
"$ADB" version 2>&1 || true
"$ADB" devices -l 2>&1 || true

SERIAL="${ANDROID_SERIAL:-}"
if [ -z "$SERIAL" ]; then
    SERIAL="$("$ADB" devices 2>/dev/null | awk 'NR > 1 && $2 == "device" && $1 ~ /^emulator-/ {print $1; exit}')"
fi
if [ -z "$SERIAL" ]; then
    SERIAL="$("$ADB" devices 2>/dev/null | awk 'NR > 1 && $2 == "device" {print $1; exit}')"
fi
if [ -z "$SERIAL" ]; then
    echo "Nessun dispositivo Android online: raccolgo comunque i log del computer."
else
    echo "Dispositivo selezionato automaticamente: $SERIAL"
fi

section "LOG LLDB SUL COMPUTER"
if [ -f "$SERVER_LOG" ]; then
    echo "File: $SERVER_LOG"
    tail -n 160 "$SERVER_LOG" 2>&1 || true
else
    echo "Log non presente: $SERVER_LOG"
fi

section "ULTIMO LOG DELLA PREPARAZIONE ANDROID"
LATEST_RUN_LOG="$(find "$LOG_DIR" -maxdepth 1 -type f -name 'android-build-run-debug.*.log' -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -n 1 | cut -d' ' -f2-)"
if [ -n "$LATEST_RUN_LOG" ] && [ -f "$LATEST_RUN_LOG" ]; then
    echo "File: $LATEST_RUN_LOG"
    tail -n 100 "$LATEST_RUN_LOG" 2>&1 || true
else
    echo "Nessun log android-build-run-debug trovato."
fi

section "PROCESSI LLDB SUL COMPUTER"
ps -eo pid,ppid,stat,args 2>/dev/null | grep -Ei '[c]odelldb|[l]ldb-server' || true

section "PORTA TCP 5039 SUL COMPUTER"
if command -v ss >/dev/null 2>&1; then
    ss -ltnp 2>&1 | grep -E '(:5039[[:space:]]|:5039$)' || echo "Nessun listener TCP visibile sulla porta 5039."
else
    echo "Comando ss non disponibile."
fi

if [ -n "$SERIAL" ]; then
    section "VERSIONE E ABI ANDROID"
    for PROP in ro.build.version.release ro.build.version.sdk ro.product.cpu.abi ro.product.cpu.abilist; do
        printf '%s: ' "$PROP"
        "$ADB" -s "$SERIAL" shell getprop "$PROP" 2>/dev/null | tr -d '\r' || true
    done

    section "PROCESSI ANDROID COINVOLTI"
    PROC_TABLE="$("$ADB" -s "$SERIAL" shell 'ps -A -o PID,PPID,STAT,ARGS -w' 2>&1 || true)"
    printf '%s\n' "$PROC_TABLE" | awk 'tolower($0) ~ /lldb-server|com\.dave2k\.ciaogui/ {print}' || true

    APP_PID="$("$ADB" -s "$SERIAL" shell pidof "$APP_ID" 2>/dev/null | tr -d '\r' | awk '{print $1}')"
    LLDB_PIDS="$(printf '%s\n' "$PROC_TABLE" | awk '$0 ~ /lldb-server/ {print $1}')"
    for PID in $APP_PID $LLDB_PIDS; do
        [ -n "$PID" ] || continue
        echo "--- /proc/$PID/status ---"
        "$ADB" -s "$SERIAL" shell "cat /proc/$PID/status 2>/dev/null | grep -E '^(Name|State|Pid|PPid|TracerPid):'" 2>&1 || true
    done

    section "CARTELLA PRIVATA E SOCKET LLDB"
    APP_DATA_DIR="$("$ADB" -s "$SERIAL" shell run-as "$APP_ID" pwd 2>/dev/null | tr -d '\r')"
    if [[ "$APP_DATA_DIR" == /data/* ]]; then
        echo "Cartella app: $APP_DATA_DIR"
        echo "--- contenuto lib/ ---"
        "$ADB" -s "$SERIAL" shell run-as "$APP_ID" ls -la "$APP_DATA_DIR/lib/" 2>&1 || true
        echo "--- socket debug_socket ---"
        "$ADB" -s "$SERIAL" shell run-as "$APP_ID" ls -la "$APP_DATA_DIR/debug_socket" 2>&1 || true
        "$ADB" -s "$SERIAL" shell run-as "$APP_ID" sh -c "if [ -S '$APP_DATA_DIR/debug_socket' ]; then echo 'Socket Unix presente'; else echo 'Socket Unix assente'; fi" 2>&1 || true
    else
        echo "Impossibile leggere la cartella privata dell'app (run-as ha restituito: ${APP_DATA_DIR:-vuoto})."
    fi

    section "ADB PORT FORWARD"
    "$ADB" -s "$SERIAL" forward --list 2>&1 || true

    section "LOGCAT ANDROID: LLDB, APP E SEGNALI"
    "$ADB" -s "$SERIAL" logcat -d -t 1200 -v threadtime 2>/dev/null |
        grep -Ei 'lldb|debugger|ciao.?gui|SIGBUS|SIGSEGV|SIGSTOP|ptrace|fatal signal|crash_dump|tombstoned' |
        tail -n 180 || echo "Nessuna riga corrispondente nel logcat."

    section "FILE BINARI LOCALI"
    ls -lh "$DEBUG_EXECUTABLE" "$LOCAL_SO" 2>&1 || true
    echo "--- server LLDB NDK disponibili ---"
    find "$NDK/toolchains/llvm/prebuilt/linux-x86_64" \
        -type f -path '*/lib/linux/x86_64/lldb-server' -print 2>/dev/null || true
fi

section "REPORT COMPLETATO"
echo "Report salvato in: $REPORT"
echo "Il report è di sola lettura rispetto all'emulatore; non ha terminato processi né modificato socket o forwarding."

COPIED=0
if command -v wl-copy >/dev/null 2>&1; then
    if wl-copy < "$REPORT" 2>/dev/null; then COPIED=1; fi
elif command -v xclip >/dev/null 2>&1; then
    if xclip -selection clipboard -i "$REPORT" 2>/dev/null; then COPIED=1; fi
elif command -v xsel >/dev/null 2>&1; then
    if xsel --clipboard --input < "$REPORT" 2>/dev/null; then COPIED=1; fi
fi
if [ "$COPIED" -eq 1 ]; then
    echo "Report copiato automaticamente negli appunti: puoi incollarlo qui con Ctrl+V."
else
    echo "Utility per gli appunti non disponibile: il report completo è stato stampato sopra."
fi
