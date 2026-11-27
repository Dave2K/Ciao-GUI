#!/usr/bin/env bash
# Build, install, launch and expose the Android app to CodeLLDB through NDK lldb-server.
set -Eeuo pipefail

fail() { printf '\nERRORE: %s\n' "$*" >&2; exit 1; }

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
NDK_VERSION="${ANDROID_NDK_VERSION:-30.0.16248370}"
NDK="${ANDROID_NDK_ROOT:-$SDK/ndk/$NDK_VERSION}"
JDK="${ANDROID_JDK_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}"
ADB="$SDK/platform-tools/adb"
SERIAL="${ANDROID_DEBUG_DEVICE:-emulator-5554}"
APP_ID="com.dave2k.ciaogui"
APP_COMPONENT="$APP_ID/android.app.NativeActivity"
TARGET="x86_64-linux-android"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/source/linux/Ciao-GUI}"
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

[ "$("$ADB" -s "$SERIAL" get-state 2>/dev/null | tr -d '\r')" = "device" ] ||
    fail "Emulatore $SERIAL non disponibile. Avviarlo prima del debug."
ABI="$("$ADB" -s "$SERIAL" shell getprop ro.product.cpu.abi | tr -d '\r')"
[ "$ABI" = "x86_64" ] || fail "Questa configurazione richiede l'emulatore x86_64; ABI rilevata: $ABI."

printf '%s\n' "========== BUILD ANDROID DEBUG =========="
(cd "$REPO_DIR/apps/native" && cargo apk2 build --target "$TARGET" --lib --device "$SERIAL") ||
    fail "Build APK Android non riuscita."

APK="$(find "$CARGO_TARGET_DIR/$TARGET" -type f -path '*/apk/*.apk' -name 'ciao-gui-native.apk' -print -quit 2>/dev/null || true)"
if [ -z "$APK" ]; then
    APK="$(find "$CARGO_TARGET_DIR" -type f -path '*/apk/*.apk' -name 'ciao-gui-native.apk' -print -quit 2>/dev/null || true)"
fi
[ -n "$APK" ] && [ -f "$APK" ] || fail "APK Debug non trovato sotto $CARGO_TARGET_DIR."
if [ ! -f "$LOCAL_SO" ]; then
    SYMBOL_SO="$(find "$CARGO_TARGET_DIR/$TARGET/debug" -type f -name 'libciao_gui_native*.so' -print -quit 2>/dev/null || true)"
    [ -n "$SYMBOL_SO" ] && [ -f "$SYMBOL_SO" ] ||
        fail "Libreria Rust con simboli non trovata sotto $CARGO_TARGET_DIR/$TARGET/debug."
    mkdir -p "$(dirname "$LOCAL_SO")"
    cp "$SYMBOL_SO" "$LOCAL_SO"
fi

mkdir -p "$LOG_DIR" "$DEBUG_SUPPORT_DIR"
REMOTE_APP_PROCESS="/system/bin/app_process64"
if ! "$ADB" -s "$SERIAL" shell test -f "$REMOTE_APP_PROCESS" >/dev/null 2>&1; then
    REMOTE_APP_PROCESS="/system/bin/app_process"
fi
"$ADB" -s "$SERIAL" pull "$REMOTE_APP_PROCESS" "$DEBUG_EXECUTABLE" >/dev/null ||
    fail "Impossibile recuperare l'eseguibile Android $REMOTE_APP_PROCESS per LLDB."

"$ADB" -s "$SERIAL" forward --remove tcp:5039 >/dev/null 2>&1 || true
"$ADB" -s "$SERIAL" shell am force-stop "$APP_ID" >/dev/null 2>&1 || true
"$ADB" -s "$SERIAL" install -r "$APK" || fail "Installazione APK non riuscita."
"$ADB" -s "$SERIAL" shell am start -W -n "$APP_COMPONENT" ||
    fail "Avvio Ciao-GUI non riuscito."

APP_PID=""
for _ in $(seq 1 60); do
    APP_PID="$("$ADB" -s "$SERIAL" shell pidof "$APP_ID" 2>/dev/null | tr -d '\r' | awk '{print $1}')"
    [ -n "$APP_PID" ] && break
    sleep 0.5
done
[ -n "$APP_PID" ] || fail "Non è stato possibile rilevare il PID di Ciao-GUI."

APP_DATA_DIR="$("$ADB" -s "$SERIAL" shell run-as "$APP_ID" pwd 2>/dev/null | tr -d '\r')"
[[ "$APP_DATA_DIR" == /data/* ]] || fail "Impossibile rilevare la cartella privata dell'app."

LLDB_SERVER="$(find "$NDK/toolchains/llvm/prebuilt/linux-x86_64" -type f \
    \( -path '*/lib64/clang/*/lib/linux/x86_64/lldb-server' -o -path '*/lib/clang/*/lib/linux/x86_64/lldb-server' \) \
    -print 2>/dev/null | sort -V | tail -n 1)"
if [ -z "$LLDB_SERVER" ]; then
    LLDB_SERVER="$(find "$NDK" -type f -name lldb-server -print 2>/dev/null | head -n 1)"
fi
[ -n "$LLDB_SERVER" ] && [ -f "$LLDB_SERVER" ] ||
    fail "lldb-server x86_64 non trovato nell'NDK: $NDK."

# Android prevents execution from /data/local/tmp. Copy the server into the
# debuggable app's private directory and execute it through run-as.
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" chmod a+x "$APP_DATA_DIR"
"$ADB" -s "$SERIAL" push "$LLDB_SERVER" /data/local/tmp/ciao-gui-lldb-server >/dev/null
"$ADB" -s "$SERIAL" shell \
    "cat /data/local/tmp/ciao-gui-lldb-server | run-as $APP_ID sh -c 'cat > $APP_DATA_DIR/lldb-server'"
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" chmod 700 "$APP_DATA_DIR/lldb-server"
"$ADB" -s "$SERIAL" shell run-as "$APP_ID" rm -f "$APP_DATA_DIR/debug_socket"

# Keep the adb shell client alive in the background while lldb-server serves
# the app process. CodeLLDB connects to the forwarded local TCP port.
nohup "$ADB" -s "$SERIAL" shell run-as "$APP_ID" \
    "$APP_DATA_DIR/lldb-server" gdbserver "+debug_socket" \
    --attach "$APP_PID" >"$SERVER_LOG" 2>&1 </dev/null &
SERVER_CLIENT_PID=$!

SOCKET_READY=0
for _ in $(seq 1 40); do
    if "$ADB" -s "$SERIAL" shell run-as "$APP_ID" test -S "$APP_DATA_DIR/debug_socket" >/dev/null 2>&1; then
        SOCKET_READY=1
        break
    fi
    if ! kill -0 "$SERVER_CLIENT_PID" 2>/dev/null; then
        cat "$SERVER_LOG" >&2 || true
        fail "lldb-server è terminato prima di creare il socket."
    fi
    sleep 0.25
done
[ "$SOCKET_READY" = "1" ] || {
    cat "$SERVER_LOG" >&2 || true
    fail "Socket LLDB Android non creato."
}

"$ADB" -s "$SERIAL" forward tcp:5039 "localfilesystem:$APP_DATA_DIR/debug_socket"
printf '\nAndroid Debug pronto: %s (PID %s)\n' "$SERIAL" "$APP_PID"
printf 'Eseguibile Android: %s\n' "$DEBUG_EXECUTABLE"
printf 'Simboli Rust: %s\n' "$LOCAL_SO"
