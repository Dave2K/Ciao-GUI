#!/usr/bin/env bash
# Compila Ciao-GUI per Android, installa l'APK nell'emulatore e avvia l'app.
# Da usare dalla root del repository con: bash scripts/android-build-install.sh

REPO_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
AVD_NAME="${ANDROID_AVD_NAME:-Medium_Phone_API_37.0}"
APP_ID="com.dave2k.ciaogui"
SDK="${ANDROID_HOME:-$HOME/Android/Sdk}"
NDK="$SDK/ndk/30.0.16248370"
JDK="/usr/lib/jvm/java-17-openjdk-amd64"
TARGET="x86_64-linux-android"
CARGO_TARGET_DIR="$HOME/source/linux/Ciao-GUI"
ADB="$SDK/platform-tools/adb"
EMULATOR="$SDK/emulator/emulator"
LOG_FILE="$HOME/.android/Ciao-GUI-emulator.log"
PHOTO="$REPO_DIR/apps/native/ui/assets/MIA FOTO CON OCCHIO GRANDE.jpg"
ICON="$REPO_DIR/assets/branding/Robot italiano sorridente in primo piano ritagliato.png"
ANDROID_RES="$REPO_DIR/apps/native/android-res"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    return 1
}

main() {
    echo "========== CONTROLLO AMBIENTE ANDROID =========="

    if [[ ! -x "$ADB" ]]; then
        fail "adb non trovato: $ADB"
        return 1
    fi
    if [[ ! -x "$EMULATOR" ]]; then
        fail "emulator non trovato: $EMULATOR"
        return 1
    fi
    if [[ ! -x "$JDK/bin/java" ]]; then
        fail "JDK 17 non trovato: $JDK"
        return 1
    fi
    if [[ ! -d "$NDK" ]]; then
        fail "Android NDK non trovato: $NDK"
        return 1
    fi
    if ! command -v cargo-apk2 >/dev/null 2>&1; then
        fail "cargo-apk2 non installato. Installarlo una volta con: cargo install --locked cargo-apk2 --version 1.5.0"
        return 1
    fi
    if ! rustup target list --installed | grep -Fxq "$TARGET"; then
        fail "Target Rust mancante. Installarlo una volta con: rustup target add $TARGET"
        return 1
    fi
    if [[ ! -f "$PHOTO" ]]; then
        fail "Foto dell'interfaccia non trovata: $PHOTO"
        return 1
    fi
    if [[ ! -f "$ICON" ]]; then
        fail "Icona dell'app non trovata: $ICON"
        return 1
    fi
    if command -v magick >/dev/null 2>&1; then
        IMAGE_TOOL="magick"
    elif command -v convert >/dev/null 2>&1; then
        IMAGE_TOOL="convert"
    else
        fail "ImageMagick non trovato. Installarlo una volta con: sudo apt install imagemagick"
        return 1
    fi

    export ANDROID_HOME="$SDK"
    export ANDROID_NDK_ROOT="$NDK"
    export JAVA_HOME="$JDK"
    export CARGO_TARGET_DIR
    export PATH="$JAVA_HOME/bin:$HOME/.cargo/bin:$SDK/platform-tools:$SDK/emulator:$SDK/build-tools/36.0.0:$PATH"

    mkdir -p "$CARGO_TARGET_DIR" "$HOME/.android"

    echo "JDK: $("$JAVA_HOME/bin/java" -version 2>&1 | head -n 1)"
    echo "NDK: $ANDROID_NDK_ROOT"
    echo "Target: $TARGET"
    echo "Artefatti: $CARGO_TARGET_DIR"

    echo
    echo "========== GENERAZIONE ICONE ANDROID =========="
    for spec in "mdpi 48" "hdpi 72" "xhdpi 96" "xxhdpi 144" "xxxhdpi 192"; do
        read -r density pixels <<< "$spec"
        mkdir -p "$ANDROID_RES/mipmap-$density"
        "$IMAGE_TOOL" "$ICON" -resize "${pixels}x${pixels}^" -gravity center -extent "${pixels}x${pixels}" "$ANDROID_RES/mipmap-$density/ic_launcher.png"
    done

    # Icona adattiva Android 8+: disegno centrato nella safe zone e sfondo crema.
    mkdir -p "$ANDROID_RES/mipmap-anydpi-v26" "$ANDROID_RES/drawable-nodpi" "$ANDROID_RES/values"
    "$IMAGE_TOOL" "$ICON" -resize "285x285^" -gravity center -extent 285x285 -background "#fffdf7" -gravity center -extent 432x432 "$ANDROID_RES/drawable-nodpi/ic_launcher_foreground.png"

    echo "========== COMPILAZIONE APK =========="
    if ! (cd "$REPO_DIR/apps/native" && cargo apk2 build --target "$TARGET" --lib); then
        fail "Compilazione Android non riuscita."
        return 1
    fi

    APK="$(find "$CARGO_TARGET_DIR" -type f -path '*/apk/*.apk' -name 'ciao-gui-native.apk' -print -quit)"
    if [[ -z "$APK" ]]; then
        fail "Compilazione completata ma non trovo ciao-gui-native.apk sotto $CARGO_TARGET_DIR."
        return 1
    fi
    echo "APK creato: $APK"

    echo
    echo "========== CONTROLLO SMARTPHONE VIRTUALE =========="
    adb start-server >/dev/null

    DEVICE="$(adb devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" {print $1; exit}')"
    if [[ -z "$DEVICE" ]]; then
        if ! "$EMULATOR" -list-avds | grep -Fxq "$AVD_NAME"; then
            echo "AVD disponibili:"
            "$EMULATOR" -list-avds
            fail "AVD '$AVD_NAME' non trovato."
            return 1
        fi

        echo "Avvio dello smartphone virtuale: $AVD_NAME"
        nohup "$EMULATOR" -avd "$AVD_NAME" >"$LOG_FILE" 2>&1 </dev/null &
    else
        echo "Smartphone virtuale già attivo: $DEVICE"
    fi

    echo "Attendo che Android completi l'avvio..."
    BOOT=""
    for i in $(seq 1 180); do
        DEVICE="$(adb devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" {print $1; exit}')"
        if [[ -n "$DEVICE" ]]; then
            BOOT="$(adb -s "$DEVICE" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
            [[ "$BOOT" == "1" ]] && break
        fi
        if (( i % 5 == 0 )); then
            printf '  attesa avvio Android: %d/180\n' "$i"
        fi
        sleep 2
    done

    if [[ "$BOOT" != "1" ]]; then
        [[ -f "$LOG_FILE" ]] && tail -n 50 "$LOG_FILE"
        fail "Android non ha completato l'avvio."
        return 1
    fi

    echo "Android pronto: $DEVICE"
    echo "ABI: $(adb -s "$DEVICE" shell getprop ro.product.cpu.abi | tr -d '\r')"

    echo
    echo "========== INSTALLAZIONE APK =========="
    adb -s "$DEVICE" shell am force-stop "$APP_ID" >/dev/null 2>&1
    if ! adb -s "$DEVICE" install -r "$APK"; then
        fail "Installazione dell'APK non riuscita."
        return 1
    fi

    echo
    echo "========== AVVIO CIAO-GUI =========="
    bash "$REPO_DIR/scripts/android-run.sh"
}

main "$@"
