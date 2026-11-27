#!/bin/bash

# Avvia Ciao-GUI nel simulatore iOS configurato per la VM macOS.
# La build Xcode resta in ~/source/macos/Ciao-GUI, fuori dal repository condiviso.
# È possibile sovrascrivere i percorsi/il simulatore tramite variabili d'ambiente.

IOS_DERIVED_DIR="${IOS_DERIVED_DIR:-$HOME/source/macos/Ciao-GUI/ios-derived}"
APP="$IOS_DERIVED_DIR/Build/Products/Debug-iphonesimulator/Ciao-GUI.app"
SIMULATOR="${SIMULATOR:-BA0CCA86-76EC-4975-AC89-B7FA6022EA8F}"

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}

if [ ! -d "$APP" ]; then
    fail "App non trovata: $APP
Esegui prima la build iOS Simulator da Xcode."
fi

if ! command -v xcrun >/dev/null 2>&1; then
    fail "xcrun non trovato. Verifica l'installazione di Xcode e xcode-select."
fi

echo "--- Avvio simulatore iOS ---"
if ! xcrun simctl list devices | grep -F "$SIMULATOR" | grep -q "(Booted)"; then
    xcrun simctl boot "$SIMULATOR"
    if [ $? -ne 0 ]; then
        fail "Impossibile avviare il simulatore $SIMULATOR."
    fi
fi

xcrun simctl bootstatus "$SIMULATOR" -b
if [ $? -ne 0 ]; then
    fail "Il simulatore non ha completato l'avvio."
fi

open -a Simulator
if [ $? -ne 0 ]; then
    fail "Impossibile aprire l'app Simulator."
fi

echo "--- Identificazione app ---"
BUNDLE_ID=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$APP/Info.plist")
if [ -z "$BUNDLE_ID" ]; then
    fail "CFBundleIdentifier non trovato in $APP/Info.plist."
fi
echo "Bundle ID: $BUNDLE_ID"

echo "--- Installazione Ciao-GUI ---"
xcrun simctl install "$SIMULATOR" "$APP"
if [ $? -ne 0 ]; then
    fail "Installazione dell'app non riuscita."
fi

echo "--- Avvio Ciao-GUI ---"
xcrun simctl launch "$SIMULATOR" "$BUNDLE_ID"
if [ $? -ne 0 ]; then
    fail "Avvio dell'app non riuscito."
fi
