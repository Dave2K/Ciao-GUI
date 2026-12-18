#!/usr/bin/env bash
# Compila e avvia l'app nativa desktop su macOS dentro un bundle .app con icona.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
[[ "$(uname -s)" == "Darwin" ]] || fail "Questo script va eseguito su macOS."
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"

# Rust/LLVM devono scrivere su filesystem locale: il repository può essere su SMB.
# La directory locale coincide con la root usata dallo script iOS.
BUILD_ROOT="${CIAO_GUI_MACOS_BUILD_ROOT:-$HOME/Library/Developer/Ciao-GUI/Build}"
CARGO_TARGET_DIR="$BUILD_ROOT/macos/native/cargo"
mkdir -p "$CARGO_TARGET_DIR"
[[ -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.lock non trovato."

ICON_SOURCE="$REPO_DIR/assets/branding/Robot italiano sorridente in primo piano ritagliato.png"
[[ -f "$ICON_SOURCE" ]] || fail "Icona applicazione non trovata: $ICON_SOURCE"
for command in cargo sips iconutil open; do
    command -v "$command" >/dev/null 2>&1 || fail "Comando richiesto non trovato: $command"
done

# Il bundle viene creato sul disco locale del Mac, anche quando il repository
# è aperto da una condivisione SMB.
APP_ROOT="${CIAO_GUI_MACOS_APP_ROOT:-$BUILD_ROOT/macos/native}"
APP_BUNDLE="$APP_ROOT/Ciao-GUI.app"
ICONSET_DIR="$APP_ROOT/Ciao-GUI.iconset"

export CARGO_TARGET_DIR
echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE
case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_NAME="Release"; PROFILE_DIR="release" ;;
    2) PROFILE_NAME="Debug"; PROFILE_DIR="debug" ;;
    *) fail "Scelta non valida." ;;
esac

cd "$REPO_DIR"
echo "Compilazione Ciao-GUI macOS ($PROFILE_NAME)"
if [[ "$PROFILE_NAME" == "Release" ]]; then
    cargo build --locked --release --package ciao-gui-native --bin ciao-gui
else
    cargo build --locked --package ciao-gui-native --bin ciao-gui
fi
APP_EXECUTABLE="$CARGO_TARGET_DIR/$PROFILE_DIR/ciao-gui"
[[ -x "$APP_EXECUTABLE" ]] || fail "Eseguibile compilato non trovato: $APP_EXECUTABLE"

# iconutil richiede un iconset con le dimensioni standard macOS.
mkdir -p "$APP_ROOT"
rm -rf "$ICONSET_DIR" "$APP_BUNDLE"
mkdir -p "$ICONSET_DIR" "$APP_BUNDLE/Contents/MacOS" "$APP_BUNDLE/Contents/Resources"

while IFS=: read -r filename pixels; do
    sips -z "$pixels" "$pixels" "$ICON_SOURCE" --out "$ICONSET_DIR/$filename" >/dev/null
done <<'ICON_SIZES'
icon_16x16.png:16
icon_16x16@2x.png:32
icon_32x32.png:32
icon_32x32@2x.png:64
icon_128x128.png:128
icon_128x128@2x.png:256
icon_256x256.png:256
icon_256x256@2x.png:512
icon_512x512.png:512
icon_512x512@2x.png:1024
ICON_SIZES

# Il nome del file icona coincide con il nome del bundle .app.
# CFBundleIconFile fa riferimento al nome completo, inclusa l'estensione.
ICON_FILE="$APP_BUNDLE/Contents/Resources/Ciao-GUI.icns"
iconutil -c icns -o "$ICON_FILE" "$ICONSET_DIR"
rm -rf "$ICONSET_DIR"
[[ -s "$ICON_FILE" ]] || fail "iconutil non ha creato l'icona: $ICON_FILE"

cp -p "$APP_EXECUTABLE" "$APP_BUNDLE/Contents/MacOS/ciao-gui"
chmod 755 "$APP_BUNDLE/Contents/MacOS/ciao-gui"
cat > "$APP_BUNDLE/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key>
    <string>it</string>
    <key>CFBundleExecutable</key>
    <string>ciao-gui</string>
    <key>CFBundleIconFile</key>
    <string>Ciao-GUI.icns</string>
    <key>CFBundleIdentifier</key>
    <string>com.dave2k.ciaogui</string>
    <key>CFBundleInfoDictionaryVersion</key>
    <string>6.0</string>
    <key>CFBundleName</key>
    <string>Ciao-GUI</string>
    <key>CFBundleDisplayName</key>
    <string>Ciao-GUI</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleShortVersionString</key>
    <string>0.1.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
PLIST

# PkgInfo rende esplicito il tipo APPL anche ai componenti legacy di LaunchServices.
printf 'APPL????' > "$APP_BUNDLE/Contents/PkgInfo"

# Controlla struttura e proprietà prima di chiedere a LaunchServices di registrarla.
plutil -lint "$APP_BUNDLE/Contents/Info.plist" >/dev/null || fail "Info.plist del bundle non valido."
command -v file >/dev/null 2>&1 || fail "Comando 'file' non trovato."
file "$ICON_FILE" | grep -q 'Mac OS X icon' || fail "Il file generato non è riconosciuto come icona macOS: $ICON_FILE"
file "$APP_BUNDLE/Contents/MacOS/ciao-gui" | grep -q 'Mach-O' || fail "L'eseguibile nel bundle non è un binario Mach-O."

# Aggiorna la registrazione LaunchServices per evitare che resti memorizzata
# la precedente icona generica associata allo stesso bundle identifier.
LSREGISTER=""
for candidate in \
    "/System/Library/Frameworks/CoreServices.framework/Versions/A/Frameworks/LaunchServices.framework/Versions/A/Support/lsregister" \
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister"; do
    if [[ -x "$candidate" ]]; then
        LSREGISTER="$candidate"
        break
    fi
done
if [[ -n "$LSREGISTER" ]]; then
    "$LSREGISTER" -f "$APP_BUNDLE" || echo "AVVISO: registrazione LaunchServices non riuscita."
else
    echo "AVVISO: lsregister non trovato; macOS registrerà il bundle al primo avvio."
fi
touch "$APP_BUNDLE"

echo "Bundle creato: $APP_BUNDLE"
echo "Icona bundle: $ICON_FILE"
echo "Info.plist: valido"
echo "Avvio Ciao-GUI macOS ($PROFILE_NAME)"
open -n -W "$APP_BUNDLE"
