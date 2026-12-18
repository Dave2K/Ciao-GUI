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

iconutil -c icns -o "$APP_BUNDLE/Contents/Resources/AppIcon.icns" "$ICONSET_DIR"
rm -rf "$ICONSET_DIR"

cp -p "$APP_EXECUTABLE" "$APP_BUNDLE/Contents/MacOS/ciao-gui"
cat > "$APP_BUNDLE/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>ciao-gui</string>
    <key>CFBundleIconFile</key>
    <string>AppIcon</string>
    <key>CFBundleIdentifier</key>
    <string>com.dave2k.ciaogui</string>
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

echo "Bundle creato: $APP_BUNDLE"
echo "Avvio Ciao-GUI macOS ($PROFILE_NAME)"
# LaunchServices carica così l'icona ICNS nel Dock e in Finder.
open -n -W "$APP_BUNDLE"
