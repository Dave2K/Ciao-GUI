#!/usr/bin/env bash
# Compila Ciao-GUI Android in Release o Debug, installa l'APK e avvia l'app.
set -Eeuo pipefail

[[ "$(uname -s)" == "Linux" ]] || { echo "Questo script Android va eseguito su Kubuntu/Linux." >&2; exit 1; }

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
# Android è un target autonomo e usa una directory indipendente da Linux.
BUILD_ROOT="$REPO_DIR/build"
export CARGO_TARGET_DIR="$BUILD_ROOT/android/cargo"
PACKAGE_ID="com.dave2k.ciaogui"
AVD_STARTED_BY_SCRIPT=0
AVD_LAUNCH_PID=""
DEVICE_ID=""

cleanup_android() {
    local exit_status=$?
    trap - EXIT

    if [[ "${CIAO_GUI_UI_TESTING:-0}" == "1" && -n "${DEVICE_ID:-}" ]] && command -v adb >/dev/null 2>&1; then
        adb -s "$DEVICE_ID" forward --remove tcp:8091 >/dev/null 2>&1 || true
    fi

    if [[ "$AVD_STARTED_BY_SCRIPT" == "1" ]]; then
        if [[ -n "${DEVICE_ID:-}" && "$DEVICE_ID" == emulator-* ]] && command -v adb >/dev/null 2>&1; then
            echo "Cleanup: arresto AVD avviato da questo script ($DEVICE_ID)."
            adb -s "$DEVICE_ID" emu kill >/dev/null 2>&1 || true
            for _ in {1..30}; do
                if ! adb devices | awk -v serial="$DEVICE_ID" 'NR > 1 && $1 == serial {found=1} END {exit found ? 0 : 1}'; then
                    break
                fi
                sleep 1
            done
            if kill -0 "$AVD_LAUNCH_PID" 2>/dev/null; then
                echo "AVVISO: ADB non ha confermato la chiusura; termino il processo AVD di proprietà."
                kill "$AVD_LAUNCH_PID" >/dev/null 2>&1 || true
            fi
            wait "$AVD_LAUNCH_PID" 2>/dev/null || true
        elif [[ -n "$AVD_LAUNCH_PID" ]]; then
            echo "Cleanup: arresto processo AVD avviato da questo script."
            kill "$AVD_LAUNCH_PID" >/dev/null 2>&1 || true
            wait "$AVD_LAUNCH_PID" 2>/dev/null || true
        fi
    fi

    exit "$exit_status"
}
trap cleanup_android EXIT

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory build assente. Esegui prima: bash scripts/setup/setup-build.sh"

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."
}

echo "=================================================="
echo " Ciao-GUI | Android build-run"
echo "=================================================="

echo
# Cargo usa `debug/` per il profilo predefinito e `release/` con --release.
echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE

case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_NAME="Release" ;;
    2) PROFILE_NAME="Debug" ;;
    *) fail "Scelta del profilo non valida." ;;
esac

ANDROID_LOG_DIR="$BUILD_ROOT/android/logs/${PROFILE_NAME,,}"
mkdir -p "$ANDROID_LOG_DIR"
ANDROID_RUN_LOG="$ANDROID_LOG_DIR/run-$(date +%Y%m%d-%H%M%S)-${BASHPID}.log"
# Registra l’intera procedura nel ramo del profilo selezionato.
exec > >(tee -a "$ANDROID_RUN_LOG") 2>&1

# Conserva separatamente stdout e stderr delle fasi Rust e Gradle.
# tee mantiene l'output visibile; pipefail preserva il codice di uscita.
ANDROID_LOG_DIR="$BUILD_ROOT/android/logs/${PROFILE_NAME,,}"
mkdir -p "$ANDROID_LOG_DIR"

run_logged() {
    local phase="$1" log_file="$2"
    shift 2
    {
        printf '=== %s | %s ===\n' "$phase" "$(date --iso-8601=seconds)"
        printf 'Comando:'
        printf ' %q' "$@"
        printf '\n\n'
    } > "$log_file"
    "$@" 2>&1 | tee -a "$log_file"
}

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
    [[ -d "$NDK_CANDIDATE" ]] || fail "Android NDK r30 (30.0.16248370) non trovato. Esegui prima la task 30 UPDATE oppure imposta ANDROID_NDK_ROOT su una versione già installata e verificata."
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

# D8/R8 viene eseguito con il JDK 17 selezionato esplicitamente dal progetto.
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

# Gradle viene predisposto e aggiornato dalla task 30 UPDATE.
# La build non scarica toolchain: verifica soltanto che la versione richiesta sia pronta.
GRADLE_VERSION="9.3.1"
GRADLE_ROOT="$BUILD_ROOT/android/cache/tools/gradle"
GRADLE_HOME="$GRADLE_ROOT/gradle-$GRADLE_VERSION"
GRADLE_BIN="$GRADLE_HOME/bin/gradle"
[[ -x "$GRADLE_BIN" ]] || fail "Gradle $GRADLE_VERSION non disponibile. Esegui prima la task 30 UPDATE - Verifica e aggiorna ambiente."
"$GRADLE_BIN" --version 2>/dev/null | grep -q "Gradle $GRADLE_VERSION" || fail "Versione Gradle non valida: attesa $GRADLE_VERSION. Esegui la task 30 UPDATE."
export GRADLE_USER_HOME="$BUILD_ROOT/android/cache/gradle/user-home"
export CIAO_GUI_ANDROID_GRADLE_BUILD_DIR="$BUILD_ROOT/android/gradle/build"
export CIAO_GUI_ANDROID_JNI_LIBS_DIR="$BUILD_ROOT/android/artifacts/jniLibs"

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
            # Avvia l'AVD in background e conserva il PID per il cleanup anche
            # se il dispositivo non arriva mai a comparire su ADB.
            nohup emulator -avd "$AVD_NAME" </dev/null >/dev/null 2>&1 &
            AVD_LAUNCH_PID=$!
            AVD_STARTED_BY_SCRIPT=1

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
    DEBUG_KEYSTORE="$BUILD_ROOT/android/cache/signing/debug.keystore"
    mkdir -p "$(dirname "$DEBUG_KEYSTORE")"
    chmod 700 "$(dirname "$DEBUG_KEYSTORE")"

    # Conserva la firma delle installazioni locali precedenti, copiando il
    # keystore storico nella directory build esterna senza cancellare l'originale.
    LEGACY_DEBUG_KEYSTORE="$HOME/.android/debug.keystore"
    if [[ ! -f "$DEBUG_KEYSTORE" && -f "$LEGACY_DEBUG_KEYSTORE" ]]; then
        cp -p -- "$LEGACY_DEBUG_KEYSTORE" "$DEBUG_KEYSTORE"
    fi

    if [[ ! -f "$DEBUG_KEYSTORE" ]]; then
        require_command keytool
        echo
        echo "==> Creazione keystore locale per la firma di sviluppo"
        (
            umask 077
            keytool -genkeypair -v \
                -keystore "$DEBUG_KEYSTORE" \
                -storepass android -keypass android \
                -alias androiddebugkey -keyalg RSA -keysize 2048 \
                -validity 10000 \
                -dname "CN=Android Debug,O=Android,C=US"
        )
    fi
    chmod 600 "$DEBUG_KEYSTORE"
    export CARGO_APK_RELEASE_KEYSTORE="$DEBUG_KEYSTORE"
    export CARGO_APK_RELEASE_KEYSTORE_PASSWORD="${CARGO_APK_RELEASE_KEYSTORE_PASSWORD:-android}"
fi

[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory Cargo non disponibile: $CARGO_TARGET_DIR"
cd "$REPO_DIR"

# Seleziona il linker Clang NDK per l'ABI effettivamente scelta.
NDK_TOOLCHAIN_BIN="$ANDROID_NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64/bin"
case "$RUST_TARGET" in
    aarch64-linux-android) ANDROID_LINKER="$NDK_TOOLCHAIN_BIN/aarch64-linux-android26-clang" ;;
    armv7-linux-androideabi) ANDROID_LINKER="$NDK_TOOLCHAIN_BIN/armv7a-linux-androideabi26-clang" ;;
    x86_64-linux-android) ANDROID_LINKER="$NDK_TOOLCHAIN_BIN/x86_64-linux-android26-clang" ;;
    i686-linux-android) ANDROID_LINKER="$NDK_TOOLCHAIN_BIN/i686-linux-android26-clang" ;;
esac
[[ -x "$ANDROID_LINKER" ]] || fail "Linker NDK non trovato: $ANDROID_LINKER"
TARGET_ENV="$(printf '%s' "$RUST_TARGET" | tr '[:lower:]-' '[:upper:]_')"
LINKER_VARIABLE="CARGO_TARGET_${TARGET_ENV}_LINKER"
export "$LINKER_VARIABLE=$ANDROID_LINKER"
export CC="$ANDROID_LINKER"
export AR="$NDK_TOOLCHAIN_BIN/llvm-ar"
export PATH="$NDK_TOOLCHAIN_BIN:$PATH"

[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory Cargo non disponibile: $CARGO_TARGET_DIR"
cd "$REPO_DIR"

echo
echo "==> Compilazione Rust Android ($PROFILE_NAME)"
CARGO_BUILD_ARGS=(build --locked --manifest-path "$REPO_DIR/sources/apps/native/Cargo.toml" --package ciao-gui-native --lib --target "$RUST_TARGET")
if [[ "${CIAO_GUI_UI_TESTING:-0}" == "1" ]]; then
    export SLINT_EMIT_DEBUG_INFO=1
    CARGO_BUILD_ARGS+=(--features ui-testing)
    [[ "$(adb -s "$DEVICE_ID" shell getprop ro.kernel.qemu | tr -d '\r')" == "1" ]] || \
        fail "La UI E2E Android usa prioritariamente un emulatore AVD; seleziona un AVD per questa build di test."
fi
PROFILE_DIR="debug"
GRADLE_VARIANT="Debug"
if [[ "$PROFILE_NAME" == "Release" ]]; then
    CARGO_BUILD_ARGS+=(--release)
    PROFILE_DIR="release"
    GRADLE_VARIANT="Release"
fi
run_logged "Build Rust Android $PROFILE_NAME" "$ANDROID_LOG_DIR/rust-${PROFILE_DIR}.log" cargo "${CARGO_BUILD_ARGS[@]}"

RUST_LIBRARY="$CARGO_TARGET_DIR/$RUST_TARGET/$PROFILE_DIR/libciao_gui_native.so"
[[ -s "$RUST_LIBRARY" ]] || fail "Libreria Rust Android non trovata: $RUST_LIBRARY"
mkdir -p "$CIAO_GUI_ANDROID_JNI_LIBS_DIR/$ANDROID_ABI"
JNI_LIBRARY="$CIAO_GUI_ANDROID_JNI_LIBS_DIR/$ANDROID_ABI/libciao_gui_native.so"
cp -- "$RUST_LIBRARY" "$JNI_LIBRARY"

# AGP può lasciare il task stripReleaseDebugSymbols senza input (NO-SOURCE)
# per le JNI generate fuori dal normale output NDK. Strippiamo quindi soltanto
# la copia di staging Release: l'artefatto Cargo originale resta intatto.
if [[ "$PROFILE_NAME" == "Release" ]]; then
    LLVM_STRIP="$NDK_TOOLCHAIN_BIN/llvm-strip"
    [[ -x "$LLVM_STRIP" ]] || fail "llvm-strip NDK non trovato: $LLVM_STRIP"
    run_logged "Strip libreria JNI Android Release" "$ANDROID_LOG_DIR/strip-release.log" "$LLVM_STRIP" --strip-unneeded "$JNI_LIBRARY"
fi

echo
echo "==> Creazione APK con Gradle $GRADLE_VERSION ($GRADLE_VARIANT)"
GRADLE_TASK="assemble$GRADLE_VARIANT"
run_logged "Build Gradle Android $PROFILE_NAME" "$ANDROID_LOG_DIR/gradle-${PROFILE_DIR}.log" \
    "$GRADLE_BIN" --no-daemon --console=plain \
    --project-cache-dir "$BUILD_ROOT/android/cache/gradle/project-cache" \
    -p "$REPO_DIR/sources/apps/native/android" ":app:$GRADLE_TASK"

APK_BUILD_PATH="$CIAO_GUI_ANDROID_GRADLE_BUILD_DIR/outputs/apk/${GRADLE_VARIANT,,}/app-${GRADLE_VARIANT,,}.apk"
[[ -s "$APK_BUILD_PATH" ]] || fail "APK non trovato dopo la build Gradle: $APK_BUILD_PATH"
APK_PATH="$BUILD_ROOT/android/artifacts/apk/app-${GRADLE_VARIANT,,}.apk"
mkdir -p "$(dirname "$APK_PATH")"
cp -- "$APK_BUILD_PATH" "$APK_PATH"
echo "APK conservato in: $APK_PATH"

echo
echo "==> Installazione APK su $DEVICE_ID"
adb -s "$DEVICE_ID" install -r "$APK_PATH"

# In modalità E2E la chiusura dell'app avviene dalla voce UI «Esci».
# Il trap generale rimuove il port forwarding e applica la policy ownership AVD.

if [[ "${CIAO_GUI_UI_TESTING:-0}" == "1" ]]; then
    adb -s "$DEVICE_ID" shell am start -n "$PACKAGE_ID/.CiaoActivity" --ez ciao_gui_ui_testing true >/dev/null
    adb -s "$DEVICE_ID" forward tcp:8091 tcp:8091 >/dev/null
    echo "Server Slint MCP UI-testing inoltrato su http://127.0.0.1:8091/mcp"
else
    adb -s "$DEVICE_ID" shell monkey -p "$PACKAGE_ID" -c android.intent.category.LAUNCHER 1 >/dev/null
fi

APP_RUNNING=0
for _ in {1..10}; do
    if [[ -n "$(adb -s "$DEVICE_ID" shell pidof "$PACKAGE_ID" 2>/dev/null | tr -d '\r')" ]]; then
        APP_RUNNING=1
        break
    fi
    sleep 1
done

if (( APP_RUNNING == 0 )); then
    if [[ "${CIAO_GUI_UI_TESTING:-0}" == "1" ]]; then
        adb -s "$DEVICE_ID" forward --remove tcp:8091 >/dev/null 2>&1 || true
    fi
    echo >&2
    echo "Log Android pertinenti all'avvio:" >&2
    ANDROID_FAILURE_LOG="$BUILD_ROOT/android/logs/${PROFILE_NAME,,}/android-failure-$(date +%Y%m%d-%H%M%S)-$$.log"
    adb -s "$DEVICE_ID" logcat -d -t 500 | \
        grep -E "Ciao-GUI|AndroidRuntime|FATAL EXCEPTION|Fatal signal|linker|ActivityTaskManager|libc" | \
        tail -n 120 | tee "$ANDROID_FAILURE_LOG" >&2 || true
    echo "Log Android salvato: $ANDROID_FAILURE_LOG" >&2
    fail "Ciao-GUI non è rimasta in esecuzione dopo l'installazione Gradle."
fi

echo
echo "Build $PROFILE_NAME completata: Ciao-GUI è installata e il processo è attivo."

if [[ "${CIAO_GUI_UI_TESTING:-0}" == "1" ]]; then
    echo
    echo "==> Avvio test funzionali UI E2E Native Android"
    export CIAO_GUI_ANDROID_SERIAL="$DEVICE_ID"
    if ! python3 "$REPO_DIR/scripts/test/test-suite.py" --step android-ui-e2e; then
        E2E_FAILURE_LOG="$ANDROID_LOG_DIR/ui-e2e-failure-$(date +%Y%m%d-%H%M%S)-$$.log"
        adb -s "$DEVICE_ID" logcat -d -t 800 | \
            grep -E "Ciao-GUI|AndroidRuntime|FATAL EXCEPTION|Fatal signal|linker|ActivityTaskManager|libc" | \
            tail -n 160 > "$E2E_FAILURE_LOG" || true
        echo "Logcat UI E2E conservato in: $E2E_FAILURE_LOG" >&2
        fail "Test UI E2E Android non superati."
    fi
fi
