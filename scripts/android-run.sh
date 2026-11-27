#!/usr/bin/env bash
# Avvia lo smartphone virtuale Android e porta Ciao-GUI in primo piano.
set -Eeuo pipefail

AVD_NAME="${ANDROID_AVD_NAME:-Medium_Phone_API_37.0}"
APP_ID="com.dave2k.ciaogui"
APP_COMPONENT="${APP_ID}/android.app.NativeActivity"
ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
ADB="$ANDROID_HOME/platform-tools/adb"
EMULATOR="$ANDROID_HOME/emulator/emulator"
LOG_FILE="$HOME/.android/Ciao-GUI-emulator.log"

fail() {
    printf 'ERRORE: %s\n' "$*" >&2
    exit 1
}

[[ -x "$ADB" ]] || fail "adb non trovato: $ADB. Verifica Android SDK / ANDROID_HOME."
[[ -x "$EMULATOR" ]] || fail "emulator non trovato: $EMULATOR. Verifica Android SDK / ANDROID_HOME."

if ! "$EMULATOR" -list-avds | grep -Fxq "$AVD_NAME"; then
    printf 'AVD disponibili:\n'
    "$EMULATOR" -list-avds
    fail "dispositivo virtuale '$AVD_NAME' non trovato."
fi

export ANDROID_HOME
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"

mkdir -p "$(dirname "$LOG_FILE")"
adb start-server >/dev/null

device="$(adb devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" { print $1; exit }')"

if [[ -z "$device" ]]; then
    if pgrep -f "emulator.*-avd.*$AVD_NAME" >/dev/null 2>&1; then
        echo "Emulatore in avvio: $AVD_NAME"
    else
        echo "Avvio dello smartphone virtuale: $AVD_NAME"
        nohup "$EMULATOR" -avd "$AVD_NAME" >"$LOG_FILE" 2>&1 </dev/null &
    fi
else
    echo "Emulatore già attivo: $device"
fi

echo "Attendo l'avvio completo di Android..."
boot=""
for i in $(seq 1 180); do
    device="$(adb devices | awk '$1 ~ /^emulator-[0-9]+$/ && $2 == "device" { print $1; exit }')"

    if [[ -n "$device" ]]; then
        boot="$(adb -s "$device" shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
        [[ "$boot" == "1" ]] && break
    fi

    if (( i % 5 == 0 )); then
        printf '  ancora in attesa (%d/180)\n' "$i"
    fi
    sleep 2
done

[[ "$boot" == "1" ]] || {
    echo "Android non ha completato l'avvio."
    [[ -f "$LOG_FILE" ]] && tail -n 50 "$LOG_FILE"
    exit 1
}

echo "Android avviato su $device."
abi="$(adb -s "$device" shell getprop ro.product.cpu.abi | tr -d '\r')"
echo "Architettura: $abi"

if ! adb -s "$device" shell pm path "$APP_ID" | grep -q '^package:'; then
    fail "Ciao-GUI non è installata. Compilala e installala da apps/native con: cargo apk2 run --target x86_64-linux-android --lib"
fi

echo "Riattivo lo schermo dello smartphone virtuale..."
adb -s "$device" shell input keyevent KEYCODE_WAKEUP
adb -s "$device" shell wm dismiss-keyguard >/dev/null 2>&1 || true
adb -s "$device" shell input keyevent KEYCODE_HOME

echo "Avvio Ciao-GUI..."
adb -s "$device" shell am start -W -n "$APP_COMPONENT"

echo "Ciao-GUI avviata sullo smartphone virtuale."
