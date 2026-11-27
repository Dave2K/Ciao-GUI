#!/usr/bin/env bash
# Build iOS per iPhone/iPad reali. Installa e avvia con devicectl quando possibile;
# per dispositivi iOS legacy non disponibili in CoreDevice prepara un IPA firmato.
# Eseguire dalla root del repository: bash scripts/ios-build-install.sh

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
IOS_DIR="$REPO_DIR/apps/native/ios"
PROJECT="$IOS_DIR/Ciao-GUI.xcodeproj"
SCHEME="Ciao-GUI"
CONFIGURATION="\${IOS_CONFIGURATION:-Debug}"
BUNDLE_ID="com.dave2k.ciaogui"

# Gli artefatti rimangono sul disco locale della VM macOS, mai in QEMU_SOURCE.
WORK_DIR="$HOME/source/macos/Ciao-GUI"
CARGO_TARGET_DIR="$WORK_DIR/target"
DERIVED_DATA_DIR="$WORK_DIR/ios-derived"
PACKAGE_DIR="$WORK_DIR/packages"
LOG_DIR="$WORK_DIR/logs"
BUILD_LOG="$LOG_DIR/ios-device-build.log"
INSTALL_LOG="$LOG_DIR/ios-device-install.log"
IPA_PATH="$PACKAGE_DIR/Ciao-GUI-$CONFIGURATION.ipa"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

[[ "$(uname -s)" == "Darwin" ]] || fail "Eseguire questo script nella VM macOS."
for tool in xcodebuild xcrun cargo rustup python3 codesign security ditto; do
    command -v "$tool" >/dev/null 2>&1 || fail "$tool non trovato."
done

[[ -f "$IOS_DIR/project.yml" ]] || fail "Manca apps/native/ios/project.yml."
[[ -f "$IOS_DIR/build_for_ios_with_cargo.bash" ]] || fail "Manca lo script Cargo iOS."
[[ -f "$IOS_DIR/Assets.xcassets/AppIcon.appiconset/AppIcon.png" ]] || fail "Manca l'icona AppIcon iOS."
rustup target list --installed | grep -Fxq aarch64-apple-ios ||
    fail "Target Rust mancante: eseguire rustup target add aarch64-apple-ios."

mkdir -p "$CARGO_TARGET_DIR" "$DERIVED_DATA_DIR" "$PACKAGE_DIR" "$LOG_DIR"

echo "========== PROGETTO XCODE =========="
if [[ ! -d "$PROJECT" ]]; then
    if command -v xcodegen >/dev/null 2>&1; then
        XCODEGEN="$(command -v xcodegen)"
    elif [[ -x "$HOME/.local/bin/xcodegen" ]]; then
        XCODEGEN="$HOME/.local/bin/xcodegen"
    else
        fail "Progetto Xcode assente e XcodeGen non trovato."
    fi
    (cd "$IOS_DIR" && "$XCODEGEN" generate --spec project.yml)
else
    echo "Progetto Xcode già generato: non lo rigenero per conservare la firma locale."
fi
[[ -d "$PROJECT" ]] || fail "Generazione progetto Xcode non riuscita."
xcodebuild -list -project "$PROJECT" -scheme "$SCHEME" >/dev/null 2>&1 ||
    fail "Scheme Xcode Ciao-GUI non valido."

echo
echo "========== CERTIFICATO E TEAM =========="
IDENTITIES="$(security find-identity -v -p codesigning 2>&1 || true)"
printf '%s\n' "$IDENTITIES"
printf '%s\n' "$IDENTITIES" | grep -q 'Apple Development:' ||
    fail "Certificato Apple Development assente. Configurare Xcode > Settings > Accounts."

SETTINGS="$(xcodebuild -project "$PROJECT" -scheme "$SCHEME" -configuration "$CONFIGURATION" -destination 'generic/platform=iOS' -showBuildSettings 2>/dev/null)" ||
    fail "Lettura impostazioni Xcode non riuscita."
TEAM_ID="\${IOS_DEVELOPMENT_TEAM:-$(printf '%s\n' "$SETTINGS" | awk -F ' = ' '/^[[:space:]]*DEVELOPMENT_TEAM = / {gsub(/[[:space:]]/, "", $2); if ($2 != "") {print $2; exit}}')}"
[[ -n "$TEAM_ID" ]] || {
    open -a Xcode "$PROJECT" >/dev/null 2>&1 || true
    fail "DEVELOPMENT_TEAM non configurato in Xcode > Signing & Capabilities."
}
echo "Team Apple: $TEAM_ID"
echo "Configurazione: $CONFIGURATION"
echo "Target Rust: aarch64-apple-ios"
echo "Artefatti locali: $WORK_DIR"

echo
echo "========== COMPILAZIONE IOS DEVICE =========="
if ! CARGO_TARGET_DIR="$CARGO_TARGET_DIR" xcodebuild \
    -project "$PROJECT" \
    -scheme "$SCHEME" \
    -configuration "$CONFIGURATION" \
    -sdk iphoneos \
    -destination 'generic/platform=iOS' \
    -derivedDataPath "$DERIVED_DATA_DIR" \
    -allowProvisioningUpdates \
    DEVELOPMENT_TEAM="$TEAM_ID" \
    CODE_SIGN_STYLE=Automatic \
    'CODE_SIGN_IDENTITY=Apple Development' \
    build >"$BUILD_LOG" 2>&1; then
    tail -n 80 "$BUILD_LOG" || true
    fail "Build iOS fallita. Log: $BUILD_LOG"
fi

APP="$DERIVED_DATA_DIR/Build/Products/$CONFIGURATION-iphoneos/Ciao-GUI.app"
[[ -d "$APP" && -f "$APP/Ciao-GUI" ]] || fail "Bundle Ciao-GUI.app non trovato: $APP"
file "$APP/Ciao-GUI"
lipo -verify_arch arm64 "$APP/Ciao-GUI" || fail "Binario senza architettura arm64."
APP_BUNDLE_ID=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$APP/Info.plist")
[[ "$APP_BUNDLE_ID" == "$BUNDLE_ID" ]] || fail "Bundle ID inatteso: $APP_BUNDLE_ID."
codesign --verify --deep --strict "$APP" || fail "Firma dell'app non valida."

echo
echo "========== CREAZIONE IPA =========="
TMP_PACKAGE="$(mktemp -d "$PACKAGE_DIR/ipa-tmp.XXXXXX")"
trap 'rm -rf "$TMP_PACKAGE"' EXIT
mkdir -p "$TMP_PACKAGE/Payload"
ditto "$APP" "$TMP_PACKAGE/Payload/Ciao-GUI.app"
rm -f "$IPA_PATH"
(cd "$TMP_PACKAGE" && /usr/bin/zip -qr "$IPA_PATH" Payload)
[[ -s "$IPA_PATH" ]] || fail "Creazione IPA non riuscita."
echo "IPA pronto: $IPA_PATH"

echo
echo "========== RILEVAMENTO IPHONE =========="
DEVICE_NAME="\${IOS_DEVICE_NAME:-}"
XCDEVICE_JSON="$LOG_DIR/xcdevice-list.json"
if xcrun xcdevice list >"$XCDEVICE_JSON" 2>/dev/null && [[ -z "$DEVICE_NAME" ]]; then
    DEVICE_NAME="$(python3 - "$XCDEVICE_JSON" <<'PY'
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as source:
        devices = json.load(source)
except Exception:
    sys.exit(1)
phones = [d for d in devices if d.get("platform") == "com.apple.platform.iphoneos" and d.get("available") is True]
if len(phones) == 1:
    print(phones[0].get("name", ""))
elif len(phones) > 1:
    print("Più iPhone disponibili: impostare IOS_DEVICE_NAME.", file=sys.stderr)
    for d in phones:
        print("  " + d.get("name", "(senza nome)"), file=sys.stderr)
    sys.exit(2)
else:
    sys.exit(1)
PY
)" || true
fi

if [[ -n "$DEVICE_NAME" ]]; then
    echo "iPhone rilevato da Xcode: $DEVICE_NAME"
    echo "========== TENTATIVO INSTALLAZIONE AUTOMATICA =========="
    if xcrun devicectl device install app --device "$DEVICE_NAME" "$APP" >"$INSTALL_LOG" 2>&1; then
        cat "$INSTALL_LOG"
        if xcrun devicectl device process launch --device "$DEVICE_NAME" "$BUNDLE_ID"; then
            echo "Ciao-GUI installata e avviata su $DEVICE_NAME."
            exit 0
        fi
        echo "App installata; avvio automatico non riuscito."
    else
        tail -n 35 "$INSTALL_LOG" || true
        echo "Installazione automatica non disponibile tramite CoreDevice."
    fi
else
    echo "Nessun iPhone fisico disponibile in xcdevice."
fi

echo
echo "========== INSTALLAZIONE MANUALE CON XCODE =========="
open -a Xcode "$PROJECT" >/dev/null 2>&1 || true
cat <<EOF2
La build è riuscita e il pacchetto IPA è pronto.

Per installarlo:
1. In Xcode aprire Window > Devices and Simulators.
2. Selezionare l'iPhone nella colonna Devices.
3. In Installed Apps premere il pulsante +.
4. Selezionare:
   $IPA_PATH
5. Dopo l'installazione, avviare Ciao-GUI dalla schermata Home dell'iPhone.

La build Xcode e gli artefatti Cargo sono rimasti sul disco locale della VM macOS.
EOF2

echo
echo "========== BUILD E IPA COMPLETATI =========="
