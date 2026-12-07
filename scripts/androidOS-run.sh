#!/usr/bin/env bash
# Compila Ciao-GUI Android in Release o Debug, installa l'APK e avvia l'app.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
# Android usa la cartella Ciao-GUI-build/android, distinta dalle build desktop.
# È possibile sostituire la radice con CIAO_BUILD_ROOT o la destinazione con CARGO_TARGET_DIR.
BUILD_ROOT="${CIAO_BUILD_ROOT:-$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build}"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/android}"
PACKAGE_ID="com.dave2k.ciaogui"
ACTIVITY="android.app.NativeActivity"
DEFAULT_AVD="Medium_Phone_API_37.0"

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."
}

echo "=================================================="
echo " Ciao-GUI | Android build-run"
echo "=================================================="

echo
# cargo-apk2 usa `debug/` per il profilo predefinito e `release/` con --release.
echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE

case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_NAME="Release"; PROFILE_DIR="release" ;;
    2) PROFILE_NAME="Debug"; PROFILE_DIR="debug" ;;
    *) fail "Scelta del profilo non valida." ;;
esac

require_command cargo
require_command rustup
require_command java
require_command javac
require_command keytool

# Trova SDK e NDK: possono essere forniti dall'ambiente o rilevati dai percorsi
# convenzionali dell'Android SDK installato localmente.
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
[[ -d "$ANDROID_HOME" ]] || fail "Android SDK non trovato: $ANDROID_HOME"

if [[ -z "${ANDROID_NDK_ROOT:-}" && -z "${NDK_HOME:-}" ]]; then
    NDK_CANDIDATE="$(find "$ANDROID_HOME/ndk" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort -V | tail -n 1 || true)"
    [[ -n "$NDK_CANDIDATE" ]] || fail "Android NDK non trovato in $ANDROID_HOME/ndk."
    export ANDROID_NDK_ROOT="$NDK_CANDIDATE"
else
    export ANDROID_NDK_ROOT="${ANDROID_NDK_ROOT:-$NDK_HOME}"
fi
export NDK_HOME="$ANDROID_NDK_ROOT"
export ANDROID_NDK_HOME="$ANDROID_NDK_ROOT"
[[ -d "$ANDROID_NDK_ROOT" ]] || fail "Android NDK non trovato: $ANDROID_NDK_ROOT"

# D8/R8 usato da cargo-apk2 non supporta ancora classi Java 25.
# Per il packaging Android selezioniamo un JDK 17 completo (java + javac).
if [[ -n "${ANDROID_JAVA_HOME:-}" ]]; then
    JAVA_HOME_CANDIDATE="$ANDROID_JAVA_HOME"
else
    JAVAC_BIN="$(readlink -f "$(command -v javac)")"
    JAVA_HOME_CANDIDATE="$(dirname "$(dirname "$JAVAC_BIN")")"
fi

[[ -x "$JAVA_HOME_CANDIDATE/bin/java" && -x "$JAVA_HOME_CANDIDATE/bin/javac" ]] || \
    fail "JDK Android non valido in $JAVA_HOME_CANDIDATE: servono java e javac. Imposta ANDROID_JAVA_HOME."

JAVA_VERSION="$("$JAVA_HOME_CANDIDATE/bin/java" -version 2>&1 | awk -F '[".]' '/version/ {print $2; exit}')"
JAVAC_VERSION="$("$JAVA_HOME_CANDIDATE/bin/javac" -version 2>&1 | awk '{print $2}' | cut -d. -f1)"
[[ "$JAVA_VERSION" == "17" && "$JAVAC_VERSION" == "17" ]] || \
    fail "Per questa build serve JDK 17 (java e javac). Rilevati: java $JAVA_VERSION, javac $JAVAC_VERSION. Installa OpenJDK 17 oppure imposta ANDROID_JAVA_HOME."

export JAVA_HOME="$JAVA_HOME_CANDIDATE"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$HOME/.cargo/bin:$PATH"

require_command adb
require_command emulator

if ! cargo apk2 --help >/dev/null 2>&1; then
    fail "cargo-apk2 non è installato. Installalo con: cargo install --locked cargo-apk2 --version 1.5.0"
fi

# Dopo aver preparato gli strumenti, la persona sceglie emulatore o dispositivo.
echo
echo "Destinazione:"
echo "  1) Emulatore Android"
echo "  2) Dispositivo USB"
read -r -p "Seleziona [1/2]: " DEVICE_KIND

case "$DEVICE_KIND" in
    1)
        DEVICES=()
        while IFS= read -r DEVICE; do [[ -n "$DEVICE" ]] && DEVICES+=("$DEVICE"); done \
            < <(adb devices | awk 'NR > 1 && $2 == "device" && $1 ~ /^emulator-/ {print $1}')
        if (("${#DEVICES[@]}" == 0)); then
            AVD_NAME="${ANDROID_AVD_NAME:-$DEFAULT_AVD}"
            echo "Avvio emulatore: $AVD_NAME"
            # Evita di ripristinare la vecchia app dalla snapshot Quick Boot.
            emulator -avd "$AVD_NAME" -no-snapshot-load >/dev/null 2>&1 &
            EMULATOR_PID=$!
            adb wait-for-device
            for _ in {1..120}; do
                BOOT_STATE="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
                [[ "$BOOT_STATE" == "1" ]] && break
                sleep 2
            done
            [[ "${BOOT_STATE:-}" == "1" ]] || fail "L'emulatore non ha completato l'avvio."
            DEVICES=()
            while IFS= read -r DEVICE; do [[ -n "$DEVICE" ]] && DEVICES+=("$DEVICE"); done \
                < <(adb devices | awk 'NR > 1 && $2 == "device" && $1 ~ /^emulator-/ {print $1}')
        fi
        ;;
    2)
        DEVICES=()
        while IFS= read -r DEVICE; do [[ -n "$DEVICE" ]] && DEVICES+=("$DEVICE"); done \
            < <(adb devices | awk 'NR > 1 && $2 == "device" && $1 !~ /^emulator-/ {print $1}')
        ;;
    *)
        fail "Scelta non valida."
        ;;
esac

(("${#DEVICES[@]}" > 0)) || fail "Nessun dispositivo disponibile tramite ADB. Controlla adb devices e l'autorizzazione USB."

if (("${#DEVICES[@]}" == 1)); then
    DEVICE_ID="${DEVICES[0]}"
else
    echo
    echo "Dispositivi disponibili:"
    for i in "${!DEVICES[@]}"; do
        printf '  %d) %s\n' "$((i + 1))" "${DEVICES[$i]}"
    done
    read -r -p "Seleziona il dispositivo: " DEVICE_CHOICE
    [[ "$DEVICE_CHOICE" =~ ^[0-9]+$ ]] || fail "Selezione non valida."
    (( DEVICE_CHOICE >= 1 && DEVICE_CHOICE <= ${#DEVICES[@]} )) || fail "Selezione fuori intervallo."
    DEVICE_ID="${DEVICES[$((DEVICE_CHOICE - 1))]}"
fi

adb -s "$DEVICE_ID" wait-for-device

# Chiude un'eventuale istanza ripristinata o già aperta prima della nuova compilazione.
echo
echo "==> Chiusura di eventuali istanze precedenti di Ciao-GUI"
adb -s "$DEVICE_ID" shell am force-stop "$PACKAGE_ID"

# L'ABI del dispositivo determina il target Rust da compilare (per esempio arm64).
ABI_LIST="$(adb -s "$DEVICE_ID" shell getprop ro.product.cpu.abilist | tr -d '\r')"
[[ -n "$ABI_LIST" ]] || ABI_LIST="$(adb -s "$DEVICE_ID" shell getprop ro.product.cpu.abi | tr -d '\r')"
ANDROID_ABI="${ABI_LIST%%,*}"

case "$ANDROID_ABI" in
    arm64-v8a) RUST_TARGET="aarch64-linux-android" ;;
    armeabi-v7a) RUST_TARGET="armv7-linux-androideabi" ;;
    x86_64) RUST_TARGET="x86_64-linux-android" ;;
    x86) RUST_TARGET="i686-linux-android" ;;
    *) fail "ABI Android non supportata: $ANDROID_ABI (ABI rilevate: $ABI_LIST)" ;;
esac

echo
echo "Dispositivo: $DEVICE_ID"
echo "ABI Android: $ANDROID_ABI"
echo "Target Rust: $RUST_TARGET"
echo "SDK: $ANDROID_HOME"
echo "NDK: $ANDROID_NDK_ROOT"
echo "JDK Android: $JAVA_HOME (Java 17)"
echo "Output: $CARGO_TARGET_DIR"

# Installa il target Rust mancante; non installa né modifica l'SDK Android.
if ! rustup target list --installed | grep -Fxq "$RUST_TARGET"; then
    echo
    echo "==> Installazione target Rust $RUST_TARGET"
    rustup target add "$RUST_TARGET"
fi

# Per la build Release locale usiamo una chiave di sviluppo dedicata,
# senza richiedere o inserire nel repository credenziali di distribuzione.
if [[ "$PROFILE_NAME" == "Release" && -z "${CARGO_APK_RELEASE_KEYSTORE:-}" ]]; then
    DEBUG_KEYSTORE="$HOME/.android/debug.keystore"
    mkdir -p "$(dirname "$DEBUG_KEYSTORE")"
    if [[ ! -f "$DEBUG_KEYSTORE" ]]; then
        echo
        echo "==> Creazione keystore locale per la firma di sviluppo"
        keytool -genkeypair -v \
            -keystore "$DEBUG_KEYSTORE" \
            -storepass android -keypass android \
            -alias androiddebugkey -keyalg RSA -keysize 2048 \
            -validity 10000 \
            -dname "CN=Android Debug,O=Android,C=US"
    fi
    export CARGO_APK_RELEASE_KEYSTORE="$DEBUG_KEYSTORE"
    export CARGO_APK_RELEASE_KEYSTORE_PASSWORD="${CARGO_APK_RELEASE_KEYSTORE_PASSWORD:-android}"
fi

mkdir -p "$CARGO_TARGET_DIR"
# Rimuove l'intera cartella APK per evitare residui di compilazioni precedenti.
rm -rf "$CARGO_TARGET_DIR/$PROFILE_DIR/apk"

cd "$REPO_DIR"
echo
echo "==> Compilazione APK Android $PROFILE_NAME"
if [[ "$PROFILE_NAME" == "Release" ]]; then
    cargo apk2 build --release --package ciao-gui-native --lib --target "$RUST_TARGET"
else
    cargo apk2 build --package ciao-gui-native --lib --target "$RUST_TARGET"
fi

APK_DIR="$CARGO_TARGET_DIR/$PROFILE_DIR/apk"
# cargo-apk2 genera anche l'APK -unaligned: installiamo quello allineato e firmato.
APK_PATH="$APK_DIR/ciao-gui-native.apk"
[[ -s "$APK_PATH" ]] || fail "APK finale allineato e firmato non trovato: $APK_PATH"

echo
echo "==> Installazione su $DEVICE_ID"
adb -s "$DEVICE_ID" install -r "$APK_PATH"

echo
echo "==> Avvio Ciao-GUI"
adb -s "$DEVICE_ID" shell am force-stop "$PACKAGE_ID"
START_OUTPUT="$(adb -s "$DEVICE_ID" shell am start -W -n "$PACKAGE_ID/$ACTIVITY" 2>&1)" || \
    fail "Comando di avvio Android non riuscito: $START_OUTPUT"
printf '%s\n' "$START_OUTPUT"
[[ "$START_OUTPUT" == *"Status: ok"* ]] || \
    fail "Android non ha confermato l'avvio dell'attività $PACKAGE_ID/$ACTIVITY."


# Verifica che il processo nativo rimanga attivo: am start da solo non rileva
# un crash che avviene subito dopo l'apertura dell'attività.
APP_RUNNING=0
for _ in {1..10}; do
    if [[ -n "$(adb -s "$DEVICE_ID" shell pidof "$PACKAGE_ID" 2>/dev/null | tr -d '\r')" ]]; then
        APP_RUNNING=1
        break
    fi
    sleep 1
done

if (( APP_RUNNING == 0 )); then
    echo >&2
    echo "Log Android pertinenti all'avvio:" >&2
    adb -s "$DEVICE_ID" logcat -d -t 300 | \
        grep -E "Ciao-GUI|AndroidRuntime|FATAL EXCEPTION|Fatal signal|linker|ActivityTaskManager" | \
        tail -n 100 >&2 || true
    fail "Ciao-GUI è stata avviata ma il processo non è rimasto attivo. Controlla i log riportati sopra."
fi

echo
echo "Build $PROFILE_NAME completata: Ciao-GUI è installata e il processo è attivo."
echo "APK: $APK_PATH"
