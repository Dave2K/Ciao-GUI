#!/usr/bin/env bash
# Compila Ciao-GUI Android in Release o Debug, installa l'APK e avvia l'app.
set -Eeuo pipefail

[[ "$(uname -s)" == "Linux" ]] || { echo "Questo script Android va eseguito su Kubuntu/Linux." >&2; exit 1; }

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
# Android viene compilato su Linux e usa un target-dir dedicato.
BUILD_ROOT="$(dirname -- "$REPO_DIR")/Ciao-GUI-build"
export CARGO_TARGET_DIR="$BUILD_ROOT/linux/android/cargo"
PACKAGE_ID="com.dave2k.ciaogui"

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory build assente. Esegui prima: bash scripts/setup-build.sh"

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
    1) PROFILE_NAME="Release" ;;
    2) PROFILE_NAME="Debug" ;;
    *) fail "Scelta del profilo non valida." ;;
esac

require_command cargo
require_command rustup

# Trova SDK e NDK: possono essere forniti dall'ambiente o rilevati dai percorsi
# convenzionali dell'Android SDK installato localmente.
export ANDROID_HOME="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
[[ -d "$ANDROID_HOME" ]] || fail "Android SDK non trovato: $ANDROID_HOME"

if [[ -z "${ANDROID_NDK_ROOT:-}" && -z "${NDK_HOME:-}" ]]; then
    # Preferiamo una versione stabile e nota: non selezionare automaticamente
    # una beta/preview solo perché il suo numero è più alto.
    NDK_CANDIDATE="$ANDROID_HOME/ndk/30.0.16248370"
    [[ -d "$NDK_CANDIDATE" ]] || fail "Android NDK r30 (30.0.16248370) non trovato. Installalo con android --sdk=\"$ANDROID_HOME\" sdk install ndk/30.0.16248370 oppure imposta ANDROID_NDK_ROOT su una versione installata e verificata."
    export ANDROID_NDK_ROOT="$NDK_CANDIDATE"
else
    export ANDROID_NDK_ROOT="${ANDROID_NDK_ROOT:-$NDK_HOME}"
fi
export NDK_HOME="$ANDROID_NDK_ROOT"
export ANDROID_NDK_HOME="$ANDROID_NDK_ROOT"
[[ -d "$ANDROID_NDK_ROOT" ]] || fail "Android NDK non trovato: $ANDROID_NDK_ROOT"
[[ -f "$ANDROID_NDK_ROOT/source.properties" ]] || fail "source.properties mancante nell'NDK: $ANDROID_NDK_ROOT"
NDK_VERSION="$(awk -F ' = ' '/^Pkg.Revision = / {print $2; exit}' "$ANDROID_NDK_ROOT/source.properties")"
[[ -n "$NDK_VERSION" ]] || fail "Impossibile leggere la versione NDK da $ANDROID_NDK_ROOT/source.properties"

# D8/R8 usato da cargo-apk2 non supporta ancora classi Java 25.
# Risolviamo prima il JDK indicato esplicitamente, senza pretendere che sia già
# presente nel PATH. In assenza di ANDROID_JAVA_HOME ricaviamo il JDK da javac.
if [[ -n "${ANDROID_JAVA_HOME:-}" ]]; then
    JAVA_HOME_CANDIDATE="$ANDROID_JAVA_HOME"
else
    JAVAC_PATH="$(command -v javac || true)"
    [[ -n "$JAVAC_PATH" ]] || fail "JDK 17 non trovato. Installa OpenJDK 17 oppure imposta ANDROID_JAVA_HOME."
    JAVAC_BIN="$(readlink -f "$JAVAC_PATH")"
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

if ! APK2_VERSION_OUTPUT="$(cargo apk2 --version 2>&1)"; then
    fail "cargo-apk2 non è installato o non supporta --version. Installa la versione richiesta con: cargo install --locked cargo-apk2 --version 1.5.0"
fi
if ! grep -Eq '(^|[[:space:]])1\.5\.0([[:space:]]|$)' <<< "$APK2_VERSION_OUTPUT"; then
    fail "Versione cargo-apk2 richiesta: 1.5.0. Trovata: $APK2_VERSION_OUTPUT. Installa con: cargo install --locked cargo-apk2 --version 1.5.0"
fi

# Dopo aver preparato gli strumenti, la persona sceglie emulatore o dispositivo.
echo
echo "Destinazione:"
echo "  1) Emulatore Android"
echo "  2) Dispositivo USB"
read -r -p "Seleziona [1/2] (default 1): " DEVICE_KIND
DEVICE_KIND="${DEVICE_KIND:-1}"

case "$DEVICE_KIND" in
    1)
        require_command emulator

        # Mostra tutti gli AVD configurati e propone il primo come scelta predefinita.
        mapfile -t AVDS < <(emulator -list-avds)
        (("${#AVDS[@]}" > 0)) || fail "Nessun AVD configurato. Crea un emulatore da Android Studio Device Manager."

        echo
        echo "Emulatori AVD disponibili:"
        for i in "${!AVDS[@]}"; do
            printf '  %d) %s\n' "$((i + 1))" "${AVDS[$i]}"
        done
        read -r -p "Seleziona AVD [1-${#AVDS[@]}] (default 1): " AVD_CHOICE
        AVD_CHOICE="${AVD_CHOICE:-1}"
        [[ "$AVD_CHOICE" =~ ^[0-9]+$ ]] || fail "Selezione AVD non valida."
        (( AVD_CHOICE >= 1 && AVD_CHOICE <= ${#AVDS[@]} )) || fail "Selezione AVD fuori intervallo."
        AVD_NAME="${AVDS[$((AVD_CHOICE - 1))]}"

        # Se l'AVD scelto è già avviato, riutilizza il suo seriale ADB.
        find_selected_avd_device() {
            local candidate running_avd
            while IFS= read -r candidate; do
                [[ -n "$candidate" ]] || continue
                running_avd="$(adb -s "$candidate" emu avd name 2>/dev/null | sed -n '1p' | tr -d '\r' || true)"
                if [[ "$running_avd" == "$AVD_NAME" ]]; then
                    DEVICE_ID="$candidate"
                    return 0
                fi
            done < <(adb devices | awk 'NR > 1 && $2 == "device" && $1 ~ /^emulator-/ {print $1}')
            return 1
        }

        DEVICE_ID=""
        if ! find_selected_avd_device; then
            echo "Avvio emulatore: $AVD_NAME"
            # Stacca l'emulatore dalla sessione della task VS Code: deve restare attivo
            # anche quando lo script termina. Quick Boot resta abilitato.
            require_command setsid
            setsid -f emulator -avd "$AVD_NAME" </dev/null >/dev/null 2>&1

            # Attende che proprio l'AVD selezionato compaia su ADB.
            for _ in {1..60}; do
                if find_selected_avd_device; then
                    break
                fi
                sleep 2
            done
        else
            echo "Emulatore già avviato: $AVD_NAME ($DEVICE_ID)"
        fi

        [[ -n "$DEVICE_ID" ]] || fail "L'AVD '$AVD_NAME' non è comparso su ADB entro 120 secondi."
        adb -s "$DEVICE_ID" wait-for-device

        for _ in {1..120}; do
            BOOT_STATE="$(adb -s "$DEVICE_ID" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
            [[ "$BOOT_STATE" == "1" ]] && break
            sleep 2
        done
        [[ "${BOOT_STATE:-}" == "1" ]] || fail "L'emulatore '$AVD_NAME' non ha completato l'avvio."
        DEVICES=("$DEVICE_ID")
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
echo "NDK: $ANDROID_NDK_ROOT (versione $NDK_VERSION)"
echo "JDK Android: $JAVA_HOME (Java 17)"
echo "Output: $CARGO_TARGET_DIR"

# I target Rust si installano durante la configurazione iniziale, non durante la build.
if ! rustup target list --installed | grep -Fxq "$RUST_TARGET"; then
    fail "Target Rust mancante: $RUST_TARGET. Installalo prima con: rustup target add $RUST_TARGET"
fi

# Per la build Release locale usiamo una chiave di sviluppo dedicata,
# senza richiedere o inserire nel repository credenziali di distribuzione.
if [[ "$PROFILE_NAME" == "Release" && -z "${CARGO_APK_RELEASE_KEYSTORE:-}" ]]; then
    DEBUG_KEYSTORE="$HOME/.android/debug.keystore"
    mkdir -p "$(dirname "$DEBUG_KEYSTORE")"
    if [[ ! -f "$DEBUG_KEYSTORE" ]]; then
        require_command keytool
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

[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory Cargo non disponibile: $CARGO_TARGET_DIR"
cd "$REPO_DIR"

echo
echo "==> Compilazione, installazione e avvio Ciao-GUI Android ($PROFILE_NAME)"
# cargo-apk2 run seleziona l'Activity con intent MAIN dal manifest,
# installa l'APK appena creato e la avvia sul dispositivo scelto.
if [[ "$PROFILE_NAME" == "Release" ]]; then
    cargo apk2 run --release --package ciao-gui-native --target "$RUST_TARGET" \
        --device "$DEVICE_ID" --no-logcat
else
    cargo apk2 run --package ciao-gui-native --target "$RUST_TARGET" \
        --device "$DEVICE_ID" --no-logcat
fi

# cargo-apk2 conferma l'installazione e l'avvio; verifichiamo che il processo
# dell'app resti attivo e raccogliamo log utili se termina subito.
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
    adb -s "$DEVICE_ID" logcat -d -t 500 | \
        grep -E "Ciao-GUI|AndroidRuntime|FATAL EXCEPTION|Fatal signal|linker|ActivityTaskManager|libc" | \
        tail -n 120 >&2 || true
    fail "Ciao-GUI non è rimasta in esecuzione dopo cargo-apk2 run."
fi

echo
echo "Build $PROFILE_NAME completata: Ciao-GUI è installata e il processo è attivo."
