#!/usr/bin/env bash
# Build a Debug app bundle for the selected iOS debugging target.
set -Eeuo pipefail

fail() { printf '\nERRORE: %s\n' "$*" >&2; exit 1; }

MODE="${1:-}"
case "$MODE" in
    simulator|device) ;;
    *) fail "Uso: $0 simulator|device" ;;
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
WORK_DIR="$HOME/source/macos/Ciao-GUI"
CARGO_TARGET_DIR="$WORK_DIR/target"
DERIVED_DATA_DIR="$WORK_DIR/ios-derived"

[ -d "$PROJECT" ] || fail "Progetto Xcode non trovato: $PROJECT. Non lo rigenero per preservare la firma locale."
mkdir -p "$CARGO_TARGET_DIR" "$DERIVED_DATA_DIR"
export CARGO_TARGET_DIR

case "$MODE" in
    simulator)
        echo "========== BUILD DEBUG IPHONE SIMULATOR =========="
        xcodebuild \
            -project "$PROJECT" \
            -scheme "$SCHEME" \
            -configuration Debug \
            -sdk iphonesimulator \
            -destination 'generic/platform=iOS Simulator' \
            -derivedDataPath "$DERIVED_DATA_DIR" \
            CODE_SIGNING_ALLOWED=NO \
            build
        APP="$DERIVED_DATA_DIR/Build/Products/Debug-iphonesimulator/Ciao-GUI.app"
        ;;
    device)
        echo "========== BUILD DEBUG IPHONE/IPAD =========="
        TEAM_ID="${IOS_DEVELOPMENT_TEAM:-}"
        if [ -z "$TEAM_ID" ]; then
            SETTINGS="$(xcodebuild \
                -project "$PROJECT" \
                -scheme "$SCHEME" \
                -configuration Debug \
                -destination 'generic/platform=iOS' \
                -showBuildSettings 2>/dev/null)" ||
                fail "Impossibile leggere le impostazioni Xcode."
            TEAM_ID="$(printf '%s\n' "$SETTINGS" | awk -F ' = ' '/^[[:space:]]*DEVELOPMENT_TEAM = / {gsub(/[[:space:]]/, "", $2); if ($2 != "") {print $2; exit}}')"
        fi
        [ -n "$TEAM_ID" ] || fail "DEVELOPMENT_TEAM non configurato in Xcode."

        xcodebuild \
            -project "$PROJECT" \
            -scheme "$SCHEME" \
            -configuration Debug \
            -sdk iphoneos \
            -destination 'generic/platform=iOS' \
            -derivedDataPath "$DERIVED_DATA_DIR" \
            -allowProvisioningUpdates \
            DEVELOPMENT_TEAM="$TEAM_ID" \
            CODE_SIGN_STYLE=Automatic \
            'CODE_SIGN_IDENTITY=Apple Development' \
            build
        APP="$DERIVED_DATA_DIR/Build/Products/Debug-iphoneos/Ciao-GUI.app"
        ;;
esac

[ -d "$APP" ] || fail "Bundle Debug non creato: $APP."
printf '\nBundle pronto per VS Code: %s\n' "$APP"
