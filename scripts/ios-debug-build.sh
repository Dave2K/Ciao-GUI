#!/usr/bin/env bash
# Build iOS Debug bundles for simulator and device, ready for VS Code target selection.
set -Eeuo pipefail

fail() { printf '\nERRORE: %s\n' "$*" >&2; exit 1; }

MODE="${1:-iphonesimulator}"
case "$MODE" in
    simulator|iphonesimulator) MODE="iphonesimulator" ;;
    device|iphoneos) MODE="iphoneos" ;;
    *) fail "Target non valido: $MODE. Valori accettati: iphonesimulator oppure iphoneos." ;;
esac

[ "$(uname -s)" = "Darwin" ] || fail "Il debug iOS richiede macOS con Xcode."
export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin:$HOME/.local/bin:$PATH"
for tool in xcodebuild cargo; do
    command -v "$tool" >/dev/null 2>&1 || fail "$tool non trovato."
done

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
IOS_DIR="$REPO_DIR/apps/native/ios"
PROJECT="$IOS_DIR/Ciao-GUI.xcodeproj"
SCHEME="Ciao-GUI"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/$(basename -- "$REPO_DIR")-build"
WORK_DIR="$BUILD_ROOT/macos"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$WORK_DIR}"
DERIVED_DATA_DIR="$WORK_DIR/ios-derived"

[ -d "$PROJECT" ] || fail "Progetto Xcode non trovato: $PROJECT. Non lo rigenero per preservare la firma locale."
mkdir -p "$CARGO_TARGET_DIR" "$DERIVED_DATA_DIR"
export CARGO_TARGET_DIR

build_simulator() {
    local app="$DERIVED_DATA_DIR/Build/Products/Debug-iphonesimulator/Ciao-GUI.app"
    echo "Forzo la ricompilazione Rust per simulatore rimuovendo l'eseguibile precedente: $app/Ciao-GUI"
    rm -f "$app/Ciao-GUI"

    echo
    echo "========== BUILD DEBUG IOS SIMULATOR =========="
    xcodebuild \
        -project "$PROJECT" \
        -scheme "$SCHEME" \
        -configuration Debug \
        -sdk iphonesimulator \
        -destination 'generic/platform=iOS Simulator' \
        -derivedDataPath "$DERIVED_DATA_DIR" \
        CODE_SIGNING_ALLOWED=NO \
        build

    [ -d "$app" ] || fail "Bundle Debug del simulatore non creato: $app."
    echo "Bundle simulatore pronto: $app"
}

build_device() {
    local app="$DERIVED_DATA_DIR/Build/Products/Debug-iphoneos/Ciao-GUI.app"
    echo "Forzo la ricompilazione Rust per iPhone/iPad rimuovendo l'eseguibile precedente: $app/Ciao-GUI"
    rm -f "$app/Ciao-GUI"

    local team_id="${IOS_DEVELOPMENT_TEAM:-}"
    if [ -z "$team_id" ]; then
        local settings
        settings="$(xcodebuild \
            -project "$PROJECT" \
            -scheme "$SCHEME" \
            -configuration Debug \
            -destination 'generic/platform=iOS' \
            -showBuildSettings 2>/dev/null)" ||
            fail "Impossibile leggere le impostazioni Xcode."
        team_id="$(printf '%s\n' "$settings" | awk -F ' = ' '/^[[:space:]]*DEVELOPMENT_TEAM = / {gsub(/[[:space:]]/, "", $2); if ($2 != "") {print $2; exit}}')"
    fi
    [ -n "$team_id" ] || fail "DEVELOPMENT_TEAM non configurato in Xcode."

    echo
    echo "========== BUILD DEBUG IPHONE/IPAD REALE =========="
    xcodebuild \
        -project "$PROJECT" \
        -scheme "$SCHEME" \
        -configuration Debug \
        -sdk iphoneos \
        -destination 'generic/platform=iOS' \
        -derivedDataPath "$DERIVED_DATA_DIR" \
        -allowProvisioningUpdates \
        DEVELOPMENT_TEAM="$team_id" \
        CODE_SIGN_STYLE=Automatic \
        'CODE_SIGN_IDENTITY=Apple Development' \
        build

    [ -d "$app" ] || fail "Bundle Debug per iPhone/iPad non creato: $app."
    codesign --verify --deep --strict "$app" ||
        fail "Firma del bundle iOS non valida: $app."
    echo "Bundle dispositivo pronto: $app"
}

case "$MODE" in
    iphonesimulator) build_simulator ;;
    iphoneos) build_device ;;
esac

echo
echo "Build iOS Debug completate. Ora VS Code può selezionare simulatore o dispositivo."
