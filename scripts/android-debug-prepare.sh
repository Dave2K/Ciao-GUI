#!/usr/bin/env bash
# Usa android-build-run.sh per build, installazione e avvio; poi prepara LLDB.
set -Eeuo pipefail

fail() { printf '\nERRORE: %s\n' "$*" >&2; exit 1; }

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
NDK_VERSION="${ANDROID_NDK_VERSION:-30.0.16248370}"
NDK="${ANDROID_NDK_ROOT:-$SDK/ndk/$NDK_VERSION}"
JDK="${ANDROID_JDK_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}"
ADB="$SDK/platform-tools/adb"
APP_ID="com.dave2k.ciaogui"
TARGET="x86_64-linux-android"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/$(basename -- "$REPO_DIR")-build"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux}"
LOG_DIR="$HOME/.android"
SERVER_LOG="$LOG_DIR/ciao-gui-lldb-server.log"
DEBUG_SUPPORT_DIR="$CARGO_TARGET_DIR/android-debug-support"
DEBUG_EXECUTABLE="$DEBUG_SUPPORT_DIR/app_process64"
LOCAL_SO="$CARGO_TARGET_DIR/$TARGET/debug/libciao_gui_native.so"

[ "$(uname -s)" = "Linux" ] || fail "Il debug Android configurato richiede Kubuntu/Linux."
[ -x "$ADB" ] || fail "adb non trovato: $ADB."
[ -x "$JDK/bin/java" ] || fail "JDK 17 non trovato: $JDK."
JAVA_SPEC_VERSION="$("$JDK/bin/java" -XshowSettings:properties -version 2>&1 | awk -F'= ' '/java.specification.version =/ {print $2; exit}')"
[ "$JAVA_SPEC_VERSION" = "17" ] || fail "È richiesto JDK 17, ma '$JDK' usa Java ${JAVA_SPEC_VERSION:-sconosciuta}."
[ -d "$NDK" ] || fail "Android NDK non trovato: $NDK."
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
command -v cargo-apk2 >/dev/null 2>&1 || fail "cargo-apk2 non installato."

export ANDROID_HOME="$SDK"
export ANDROID_NDK_ROOT="$NDK"
export JAVA_HOME="$JDK"
export CARGO_TARGET_DIR
export PATH="$JAVA_HOME/bin:$HOME/.cargo/bin:$SDK/platform-tools:$PATH"

mkdir -p "$LOG_DIR" "$DEBUG_SUPPORT_DIR"

# A previous CodeLLDB session can leave lldb-server attached to the app.
# Detach it BEFORE android-build-run.sh force-stops/reinstalls/relaunches the app.
"$ADB" start-server >/dev/null 2>&1 || fail "Impossibile avviare ADB."

# Clear stale LLDB servers on every connected Android target before deployment.
# Older runs used a PID-suffixed executable name (lldb-server-<PID>), so
# pidof lldb-server alone cannot find those processes.
while read -r CONNECTED_DEVICE DEVICE_STATE; do
    [ "$DEVICE_STATE" = "device" ] || continue
    OLD_LLDB_PIDS="$(
        {
            "$ADB" -s "$CONNECTED_DEVICE" shell pidof lldb-server 2>/dev/null || true
            # Android ps reports the executable basename (lldb-server-<app-pid>)
            # as the second field in PID,ARGS output.
            "$ADB" -s "$CONNECTED_DEVICE" shell ps -A -o PID,ARGS -w 2>/dev/null |
                awk '$2 ~ /^lldb-server(-[0-9]+)?$/ {print $1}'
        } | tr -d '\r' | tr ' ' '\n' | awk '/^[0-9]+$/ && !seen[$0]++'
    )"
    for OLD_PID in $OLD_LLDB_PIDS; do
        echo "Chiudo il precedente lldb-server (PID $OLD_PID) su $CONNECTED_DEVICE"
        "$ADB" -s "$CONNECTED_DEVICE" shell run-as "$APP_ID" kill -TERM "$OLD_PID" ||
            fail "Impossibile terminare il precedente lldb-server PID $OLD_PID su $CONNECTED_DEVICE."
    done
    "$ADB" -s "$CONNECTED_DEVICE" forward --remove tcp:5039 >/dev/null 2>&1 || true
done < <("$ADB" devices | awk 'NR > 1 {print $1, $2}')

# Usa android-build-run.sh senza forzare la destinazione: deve comparire
# la sua scelta originale tra emulatore e dispositivo USB.
RUN_LOG="$(mktemp "$LOG_DIR/android-build-run-debug.XXXXXX.log")"
if env -u ANDROID_RUN_TARGET CIAO_GUI_BUILD_MODE=debug bash "$SCRIPT_DIR/android-build-run.sh" 2>&1 | tee "$RUN_LOG"; then
    :
else
    fail "android-build-run.sh non è riuscito. Log: $RUN_LOG"
fi

DESTINATION="$(sed -n 's/^Destinazione:[[:space:]]*//p' "$RUN_LOG" | tail -n 1)"
SERIAL="$(sed -n 's/^Dispositivo:[[:space:]]*//p' "$RUN_LOG" | tail -n 1)"
BUILT_TARGET="$(sed -n 's/^Target Rust:[[:space:]]*//p' "$RUN_LOG" | tail -n 1)"
[ -n "$DESTINATION" ] && [ -n "$SERIAL" ] && [ -n "$BUILT_TARGET" ] ||
    fail "Non riesco a leggere destinazione e dispositivo scelti da android-build-run.sh. Log: $RUN_LOG"

if [ "$DESTINATION" != "emulator" ]; then
    fail "Installazione e avvio sul dispositivo reale riusciti ($SERIAL), ma questa configurazione CodeLLDB è predisposta solo per l'emulatore Android x86_64. Per il debug scegli 'Emulatore Android'."
fi

TARGET="$BUILT_TARGET"
[ "$TARGET" = "x86_64-linux-android" ] ||
    fail "Il debug CodeLLDB attuale richiede x86_64; il target selezionato è $TARGET."

ABI="$("$ADB" -s "$SERIAL" shell getprop ro.product.cpu.abi 2>/dev/null | tr -d '\r')"
[ "$ABI" = "x86_64" ] || fail "Il debug richiede ABI x86_64; rilevata: ${ABI:-sconosciuta}."

# Conserva l'eseguibile Android e i simboli locali usati da CodeLLDB.
REMOTE_APP_PROCESS="/system/bin/app_process64"
if ! "$ADB" -s "$SERIAL" shell test -f "$REMOTE_APP_PROCESS" >/dev/null 2>&1; then
    REMOTE_APP_PROCESS="/system/bin/app_process"
fi
"$ADB" -s "$SERIAL" pull "$REMOTE_APP_PROCESS" "$DEBUG_EXECUTABLE" >/dev/null ||
    fail "Impossibile recuperare l'eseguibile Android $REMOTE_APP_PROCESS per LLDB."

if [ ! -f "$LOCAL_SO" ]; then
    SYMBOL_SO="$(find "$CARGO_TARGET_DIR/$TARGET/debug" -type f -name 'libciao_gui_native*.so' -print -quit 2>/dev/null || true)"
    [ -n "$SYMBOL_SO" ] && [ -f "$SYMBOL_SO" ] ||
        fail "Libreria Rust con simboli non trovata sotto $CARGO_TARGET_DIR/$TARGET/debug."
    cp "$SYMBOL_SO" "$LOCAL_SO"
fi

APP_PID=""
for _ in $(seq 1 60); do
    APP_PID="$("$ADB" -s "$SERIAL" shell pidof "$APP_ID" 2>/dev/null | tr -d '\r' | awk '{print $1}')"
    [ -n "$APP_PID" ] && break
    sleep 0.5
done
[ -n "$APP_PID" ] || fail "Non è stato possibile rilevare il PID di Ciao-GUI."

APP_DATA_DIR="$("$ADB" -s "$SERIAL" shell run-as "$APP_ID" pwd 2>/dev/null | tr -d '\r')"
[[ "$APP_DATA_DIR" == /data/* ]] || fail "Impossibile rilevare la cartella privata dell'app."

# Layout LLDB adottato dal helper ufficiale NDK: server nella lib privata,
# socket Unix esposto al computer tramite adb localfilesystem forwarding.
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" mkdir -p "$APP_DATA_DIR/lib" ||
    fail "Impossibile creare la cartella lib privata dell'app."
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" chmod a+x "$APP_DATA_DIR" ||
    fail "Impossibile abilitare l'accesso alla cartella dati dell'app."

REMOTE_LLDB_SERVER="$APP_DATA_DIR/lib/lldb-server-$APP_PID"
LLVM_HOST="$NDK/toolchains/llvm/prebuilt/linux-x86_64"
LLDB_SERVER=""
# NDK r25 usa lib64/clang; da r26 in poi usa lib/clang.
# Cerca il binario nella struttura effettivamente presente nell'NDK installato.
for LLVM_LIB_DIR in lib64 lib; do
    for CANDIDATE in "$LLVM_HOST/$LLVM_LIB_DIR"/clang/*/lib/linux/x86_64/lldb-server; do
        [ -f "$CANDIDATE" ] || continue
        LLDB_SERVER="$CANDIDATE"
        break 2
    done
done
[ -n "$LLDB_SERVER" ] ||
    fail "lldb-server x86_64 non trovato sotto $LLVM_HOST (provate lib64/clang e lib/clang)."
printf 'lldb-server NDK: %s\n' "$LLDB_SERVER"

"$ADB" -s "$SERIAL" push "$LLDB_SERVER" /data/local/tmp/ciao-gui-lldb-server >/dev/null ||
    fail "Push di lldb-server sul dispositivo non riuscito."
"$ADB" -s "$SERIAL" shell \
    "cat /data/local/tmp/ciao-gui-lldb-server | run-as $APP_ID sh -c 'cat > $REMOTE_LLDB_SERVER'" ||
    fail "Copia di lldb-server nella cartella privata dell'app non riuscita."
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" chmod 700 "$REMOTE_LLDB_SERVER" ||
    fail "Impossibile rendere eseguibile lldb-server."

DEBUG_SOCKET="$APP_DATA_DIR/debug_socket"
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" rm -f "$DEBUG_SOCKET"
"$ADB" -s "$SERIAL" forward --remove tcp:5039 >/dev/null 2>&1 || true
"$ADB" -s "$SERIAL" forward tcp:5039 "localfilesystem:$DEBUG_SOCKET" ||
    fail "Port forwarding ADB verso il socket LLDB non riuscito."

nohup "$ADB" -s "$SERIAL" shell run-as "$APP_ID" \
    "$REMOTE_LLDB_SERVER" gdbserver "unix://$DEBUG_SOCKET" --attach "$APP_PID" \
    >"$SERVER_LOG" 2>&1 </dev/null &
SERVER_CLIENT_PID=$!

SOCKET_READY=0
for _ in $(seq 1 80); do
    if "$ADB" -s "$SERIAL" shell run-as "$APP_ID" test -S "$DEBUG_SOCKET" >/dev/null 2>&1; then
        SOCKET_READY=1
        break
    fi
    if ! kill -0 "$SERVER_CLIENT_PID" 2>/dev/null; then
        cat "$SERVER_LOG" >&2 || true
        fail "lldb-server è terminato prima di creare il socket Unix."
    fi
    sleep 0.25
done
[ "$SOCKET_READY" = "1" ] || {
    cat "$SERVER_LOG" >&2 || true
    "$ADB" -s "$SERIAL" shell run-as "$APP_ID" ls -l "$DEBUG_SOCKET" >&2 || true
    fail "Socket Unix LLDB Android non creato."
}

printf '\nAndroid Debug pronto: %s (PID %s)\n' "$SERIAL" "$APP_PID"
printf 'Eseguibile Android: %s\n' "$DEBUG_EXECUTABLE"
printf 'Simboli Rust: %s\n' "$LOCAL_SO"
