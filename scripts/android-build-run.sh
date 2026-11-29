#!/usr/bin/env bash
# Compila, installa e avvia Ciao-GUI su Android.
# Chiede se usare un emulatore oppure un dispositivo fisico.
# Eseguire da qualsiasi directory: bash scripts/android-build-run.sh


SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
APP_ID="com.dave2k.ciaogui"
APP_COMPONENT="$APP_ID/android.app.NativeActivity"

SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
NDK_VERSION="${ANDROID_NDK_VERSION:-30.0.16248370}"
NDK="${ANDROID_NDK_ROOT:-$SDK/ndk/$NDK_VERSION}"
JDK="${ANDROID_JDK_HOME:-/usr/lib/jvm/java-17-openjdk-amd64}"
BUILD_TOOLS_VERSION="${ANDROID_BUILD_TOOLS_VERSION:-36.0.0}"
AVD_NAME="${ANDROID_AVD_NAME:-Medium_Phone_API_37.0}"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/$(basename -- "$REPO_DIR")-build"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux}"
ADB="$SDK/platform-tools/adb"
EMULATOR="$SDK/emulator/emulator"
LOG_FILE="$HOME/.android/Ciao-GUI-emulator.log"

PHOTO="$REPO_DIR/apps/native/ui/assets/MIA FOTO CON OCCHIO GRANDE.jpg"
ICON="$REPO_DIR/assets/branding/Robot italiano sorridente in primo piano ritagliato.png"
ANDROID_RES="$REPO_DIR/apps/native/android-res"

DESTINATION=""
DEVICE=""
ABI=""
TARGET=""
APK=""

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

choose_build_mode() {
    if [ "${CIAO_GUI_BUILD_MODE:-}" = "debug" ] || [ "${CIAO_GUI_BUILD_MODE:-}" = "release" ]; then
        BUILD_MODE="$CIAO_GUI_BUILD_MODE"
        echo "Modalità impostata dal flusso di sviluppo: $BUILD_MODE"
        return
    fi

    echo "========== MODALITÀ DI COMPILAZIONE =========="
    echo "  1) Debug"
    echo "  2) Release"
    printf "Scelta [1-2]: "
    read -r answer
    case "$answer" in
        1) BUILD_MODE="debug" ;;
        2) BUILD_MODE="release" ;;
        *) fail "Scelta non valida." ;;
    esac
    printf 'Modalità selezionata: %s\n' "$BUILD_MODE"
}
choose_destination() {
    echo "========== DESTINAZIONE ANDROID =========="
    echo "  1) Emulatore Android"
    echo "  2) Dispositivo Android reale (USB)"
    printf "Scelta [1-2]: "
    read -r answer
    case "$answer" in
        1) DESTINATION="emulator" ;;
        2) DESTINATION="device" ;;
        *) fail "Scelta non valida." ;;
    esac
}

select_physical_device() {
    "$ADB" start-server >/dev/null 2>&1 || fail "Impossibile avviare ADB."
    local devices=()
    while IFS= read -r serial; do
        [ -n "$serial" ] && devices+=("$serial")
    done < <("$ADB" devices | awk 'NR > 1 && $2 == "device" && $1 !~ /^emulator-/ {print $1}')

    [ "${#devices[@]}" -gt 0 ] || {
        "$ADB" devices -l
        fail "Nessun dispositivo Android autorizzato. Collegare il dispositivo via USB e autorizzare il debug USB."
    }

    if [ "${#devices[@]}" -eq 1 ]; then
        DEVICE="${devices[0]}"
    else
        echo "Dispositivi Android collegati:"
        local i
        for ((i=0; i<${#devices[@]}; i++)); do
            printf "  %d) %s\n" "$((i+1))" "${devices[$i]}"
        done
        printf "Seleziona il dispositivo [1-%d]: " "${#devices[@]}"
        read -r answer
        [[ "$answer" =~ ^[0-9]+$ ]] || fail "Selezione non valida."
        (( answer >= 1 && answer <= ${#devices[@]} )) || fail "Selezione fuori intervallo."
        DEVICE="${devices[$((answer-1))]}"
    fi
}

start_emulator() {
    [ -x "$EMULATOR" ] || fail "Emulatore Android non trovato: $EMULATOR"
    "$EMULATOR" -list-avds | grep -Fxq "$AVD_NAME" || {
        echo "AVD disponibili:"
        "$EMULATOR" -list-avds
        fail "AVD '$AVD_NAME' non trovato. Impostare ANDROID_AVD_NAME con un AVD esistente."
    }

    "$ADB" start-server >/dev/null 2>&1 || fail "Impossibile avviare ADB."
    DEVICE="$("$ADB" devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" {print $1; exit}')"

    if [ -z "$DEVICE" ]; then
        if pgrep -f "emulator.*-avd.*$AVD_NAME" >/dev/null 2>&1; then
            echo "Emulatore in avvio: $AVD_NAME"
        else
            mkdir -p "$HOME/.android"
            echo "Avvio emulatore: $AVD_NAME"
            nohup "$EMULATOR" -avd "$AVD_NAME" >"$LOG_FILE" 2>&1 </dev/null &
        fi
    else
        echo "Emulatore già attivo: $DEVICE"
    fi

    echo "Attendo l'avvio completo di Android..."
    local boot=""
    local i
    for ((i=1; i<=180; i++)); do
        DEVICE="$("$ADB" devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" {print $1; exit}')"
        if [ -n "$DEVICE" ]; then
            boot="$("$ADB" -s "$DEVICE" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
            [ "$boot" = "1" ] && break
        fi
        if (( i % 5 == 0 )); then
            printf '  attesa avvio Android: %d/180\n' "$i"
        fi
        sleep 2
    done

    [ "$boot" = "1" ] || {
        [ ! -f "$LOG_FILE" ] || tail -n 50 "$LOG_FILE"
        fail "Android non ha completato l'avvio."
    }
}

target_from_abi() {
    case "$1" in
        arm64-v8a) TARGET="aarch64-linux-android" ;;
        x86_64) TARGET="x86_64-linux-android" ;;
        armeabi-v7a) TARGET="armv7-linux-androideabi" ;;
        x86) TARGET="i686-linux-android" ;;
        *) fail "ABI Android non supportata: $1" ;;
    esac
}

choose_build_mode
choose_destination

echo
echo "========== CONTROLLO AMBIENTE ANDROID =========="
[ -x "$ADB" ] || fail "adb non trovato: $ADB. Verificare ANDROID_HOME."
[ -x "$JDK/bin/java" ] || fail "JDK 17 non trovato: $JDK."
JAVA_SPEC_VERSION="$("$JDK/bin/java" -XshowSettings:properties -version 2>&1 | awk -F'= ' '/java.specification.version =/ {print $2; exit}')"
[ "$JAVA_SPEC_VERSION" = "17" ] || fail "È richiesto JDK 17, ma '$JDK' usa Java ${JAVA_SPEC_VERSION:-sconosciuta}. Impostare ANDROID_JDK_HOME su un JDK 17."
[ -d "$NDK" ] || fail "Android NDK non trovato: $NDK."
[ -d "$SDK/build-tools/$BUILD_TOOLS_VERSION" ] || fail "Android Build Tools $BUILD_TOOLS_VERSION non trovati."
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
command -v cargo-apk2 >/dev/null 2>&1 || fail "cargo-apk2 non installato. Installarlo con: cargo install --locked cargo-apk2 --version 1.5.0."
command -v rustup >/dev/null 2>&1 || fail "rustup non trovato."
[ -f "$PHOTO" ] || fail "Foto dell'interfaccia non trovata: $PHOTO."
[ -f "$ICON" ] || fail "Icona dell'app non trovata: $ICON."

if command -v magick >/dev/null 2>&1; then
    IMAGE_TOOL="magick"
elif command -v convert >/dev/null 2>&1; then
    IMAGE_TOOL="convert"
else
    fail "ImageMagick non trovato. Installarlo con: sudo apt install imagemagick."
fi

export ANDROID_HOME="$SDK"
export ANDROID_NDK_ROOT="$NDK"
export JAVA_HOME="$JDK"
export CARGO_TARGET_DIR
export PATH="$JAVA_HOME/bin:$HOME/.cargo/bin:$SDK/platform-tools:$SDK/emulator:$SDK/build-tools/$BUILD_TOOLS_VERSION:$PATH"
mkdir -p "$CARGO_TARGET_DIR" "$HOME/.android" || fail "Impossibile creare le cartelle di lavoro."

if [ "$BUILD_MODE" = "release" ]; then
    export CARGO_APK_RELEASE_KEYSTORE="${CARGO_APK_RELEASE_KEYSTORE:-$HOME/.android/debug.keystore}"
    export CARGO_APK_RELEASE_KEYSTORE_PASSWORD="${CARGO_APK_RELEASE_KEYSTORE_PASSWORD:-android}"
    [ -f "$CARGO_APK_RELEASE_KEYSTORE" ] ||
        fail "Keystore per Android Release non trovato: $CARGO_APK_RELEASE_KEYSTORE. Esegui prima una build Debug oppure configura CARGO_APK_RELEASE_KEYSTORE."
fi

if [ "$DESTINATION" = "emulator" ]; then
    start_emulator
else
    select_physical_device
fi

ABI="$("$ADB" -s "$DEVICE" shell getprop ro.product.cpu.abi 2>/dev/null | tr -d '\r')"
[ -n "$ABI" ] || fail "Impossibile rilevare l'ABI del dispositivo $DEVICE."
target_from_abi "$ABI"
rustup target list --installed | grep -Fxq "$TARGET" ||
    fail "Target Rust mancante: eseguire rustup target add $TARGET."

echo "Destinazione: $DESTINATION"
echo "Dispositivo:  $DEVICE"
echo "ABI Android:  $ABI"
echo "Target Rust:  $TARGET"
echo "Modalità:     $BUILD_MODE"
echo "NDK:          $ANDROID_NDK_ROOT"
echo "JDK:          $JAVA_HOME"
echo "Artefatti:    $CARGO_TARGET_DIR"

# Genera in un file temporaneo e sostituisce la risorsa solo se il contenuto è cambiato.
# In questo modo una normale build non sporca il working tree di Git/VS Code.
generate_icon() {
    local output="$1"
    shift
    local temporary

    temporary="$(mktemp "${output}.XXXXXX")" || fail "Impossibile creare un file temporaneo per $output."
    if ! "$IMAGE_TOOL" "$ICON" "$@" "PNG:$temporary"; then
        rm -f -- "$temporary"
        fail "Generazione icona non riuscita: $output."
    fi

    if [ -f "$output" ] && cmp -s "$temporary" "$output"; then
        rm -f -- "$temporary"
    else
        chmod 644 "$temporary" || {
            rm -f -- "$temporary"
            fail "Impossibile impostare i permessi di $output."
        }
        mv -f -- "$temporary" "$output" || {
            rm -f -- "$temporary"
            fail "Impossibile aggiornare $output."
        }
    fi
}

echo
echo "========== GENERAZIONE ICONE ANDROID =========="
for spec in "mdpi 48" "hdpi 72" "xhdpi 96" "xxhdpi 144" "xxxhdpi 192"; do
    read -r density pixels <<< "$spec"
    mkdir -p "$ANDROID_RES/mipmap-$density"
    generate_icon "$ANDROID_RES/mipmap-$density/ic_launcher.png" \
        -resize "${pixels}x${pixels}^" -gravity center -extent "${pixels}x${pixels}"
done
mkdir -p "$ANDROID_RES/mipmap-anydpi-v26" "$ANDROID_RES/drawable-nodpi" "$ANDROID_RES/values"
generate_icon "$ANDROID_RES/drawable-nodpi/ic_launcher_foreground.png" \
    -resize "432x432^" -gravity center -extent 432x432

echo
echo "========== COMPILAZIONE APK =========="
APK_BUILD_ARGS=(build --target "$TARGET" --lib)
[ "$BUILD_MODE" = "release" ] && APK_BUILD_ARGS+=(--release)
if ! (cd "$REPO_DIR/apps/native" && cargo apk2 "${APK_BUILD_ARGS[@]}"); then
    fail "Compilazione Android non riuscita."
fi

APK_DIR="$CARGO_TARGET_DIR/$BUILD_MODE/apk"
APK="$APK_DIR/ciao-gui-native.apk"
[ -f "$APK" ] || fail "APK $BUILD_MODE non trovato: $APK."
echo "APK creato: $APK"

echo
echo "========== INSTALLAZIONE E AVVIO =========="
"$ADB" -s "$DEVICE" shell am force-stop "$APP_ID" >/dev/null 2>&1 || true
"$ADB" -s "$DEVICE" install -r "$APK" || fail "Installazione dell'APK non riuscita."
"$ADB" -s "$DEVICE" shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
"$ADB" -s "$DEVICE" shell wm dismiss-keyguard >/dev/null 2>&1 || true

# Registra automaticamente logcat per riconoscere una chiusura/crash durante l'avvio.
LOGCAT_FILE="$HOME/.android/Ciao-GUI-android-$BUILD_MODE-$(date +%Y%m%d-%H%M%S).log"
LOGCAT_START="$(date '+%m-%d %H:%M:%S.000')"
"$ADB" -s "$DEVICE" logcat -T "$LOGCAT_START" -v threadtime >"$LOGCAT_FILE" 2>&1 &
LOGCAT_PID=$!
stop_logcat() {
    if [ -n "${LOGCAT_PID:-}" ]; then
        kill "$LOGCAT_PID" >/dev/null 2>&1 || true
        wait "$LOGCAT_PID" 2>/dev/null || true
        LOGCAT_PID=""
    fi
}
trap stop_logcat EXIT
sleep 1

"$ADB" -s "$DEVICE" shell am start -W -n "$APP_COMPONENT" ||
    fail "Avvio di Ciao-GUI non riuscito. Log Android: $LOGCAT_FILE."

sleep 5
APP_PID="$("$ADB" -s "$DEVICE" shell pidof "$APP_ID" 2>/dev/null | tr -d '\r' | awk '{print $1}')"
RESUMED_ACTIVITY="$("$ADB" -s "$DEVICE" shell dumpsys activity activities 2>/dev/null |
    grep -E 'topResumedActivity|mResumedActivity' | grep -F "$APP_ID" | head -n 1 || true)"
stop_logcat

if [ -z "$APP_PID" ] || [ -z "$RESUMED_ACTIVITY" ]; then
    echo
    if [ -z "$APP_PID" ]; then
        echo "ERRORE: il processo Ciao-GUI è terminato durante l'avvio."
    else
        echo "ERRORE: il processo Ciao-GUI esiste, ma la sua Activity non è in primo piano."
    fi
    echo "Diagnostica automatica Android (logcat): $LOGCAT_FILE"
    echo "----- Errori Android pertinenti -----"
    CRASH_LINES="$(grep -Ei 'Ciao-GUI|ciao_gui|AndroidRuntime|RustStdoutStderr|FATAL EXCEPTION|Fatal signal|SIGABRT|SIGSEGV|SIGBUS|linker|dlopen|cannot locate symbol|NativeActivity|libc:|DynCodeLoading|SecurityException|InMemoryDexClassLoader|DexClassLoader|AppBindFlags|Process .* exited' "$LOGCAT_FILE" | tail -n 120 || true)"
    if [ -n "$CRASH_LINES" ]; then
        printf '%s\n' "$CRASH_LINES"
    else
        tail -n 120 "$LOGCAT_FILE"
    fi
    echo
    echo "----- Stato Activity Android -----"
    "$ADB" -s "$DEVICE" shell dumpsys activity activities 2>&1 |
        grep -E 'topResumedActivity|mResumedActivity|mCurrentFocus|ResumedActivity' | tail -n 20 || true
    echo
    echo "----- Storico delle uscite del processo -----"
    "$ADB" -s "$DEVICE" shell dumpsys activity exit-info "$APP_ID" 2>&1 | tail -n 80 || true
    fail "L'app non è rimasta in primo piano. Il log completo è stato salvato in $LOGCAT_FILE."
fi

echo
echo "Ciao-GUI avviata e in primo piano su $DEVICE (PID $APP_PID)."
echo "Log Android: $LOGCAT_FILE."
