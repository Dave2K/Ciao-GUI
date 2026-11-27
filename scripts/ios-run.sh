#!/usr/bin/env bash
# Avvia Ciao-GUI su un iPhone reale; per dispositivi non gestibili da CoreDevice
# apre Xcode e indica l'avvio manuale dall'icona su iPhone.
# Eseguire dalla root del repository: bash scripts/ios-run.sh
# Dispositivo specifico: IOS_DEVICE_NAME="Nome iPhone" bash scripts/ios-run.sh

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT="$REPO_DIR/apps/native/ios/Ciao-GUI.xcodeproj"
BUNDLE_ID="com.dave2k.ciaogui"
DEVICE_NAME="\${IOS_DEVICE_NAME:-}"
WORK_DIR="$HOME/source/macos/Ciao-GUI"
LOG_DIR="$WORK_DIR/logs"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

[[ "$(uname -s)" == "Darwin" ]] || fail "Eseguire questo script nella VM macOS."
command -v xcrun >/dev/null 2>&1 || fail "xcrun non trovato."
[[ -d "$PROJECT" ]] || fail "Progetto Xcode non trovato. Eseguire prima scripts/ios-build-install.sh."
mkdir -p "$LOG_DIR"

echo "========== RILEVAMENTO IPHONE =========="
if [[ -z "$DEVICE_NAME" ]]; then
    XCDEVICE_JSON="$LOG_DIR/xcdevice-list.json"
    if xcrun xcdevice list >"$XCDEVICE_JSON" 2>/dev/null; then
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
fi

if [[ -z "$DEVICE_NAME" ]]; then
    open -a Xcode "$PROJECT" >/dev/null 2>&1 || true
    fail "Nessun iPhone fisico disponibile in xcdevice. Verificare cavo, sblocco e autorizzazione."
fi

echo "iPhone rilevato da Xcode: $DEVICE_NAME"
echo
echo "========== AVVIO CIAO-GUI =========="
if xcrun devicectl device process launch --device "$DEVICE_NAME" --terminate-existing "$BUNDLE_ID"; then
    echo "Ciao-GUI avviata su $DEVICE_NAME."
else
    echo
    echo "CoreDevice non riesce a controllare questo iPhone."
    open -a Xcode "$PROJECT" >/dev/null 2>&1 || true
    cat <<EOF2
Per questo iPhone, devicectl risulta unavailable.
Se Ciao-GUI è già installata, avviala toccando la sua icona sulla schermata Home.
Per aggiornarla, eseguire:
  bash scripts/ios-build-install.sh
e seguire le istruzioni per installare l'IPA tramite Devices and Simulators.
EOF2
fi

echo
echo "========== FINE =========="
