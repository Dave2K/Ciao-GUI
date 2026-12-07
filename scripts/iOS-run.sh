#!/usr/bin/env bash
# Compila Ciao-GUI per un simulatore o un iPhone collegato, poi la installa e la avvia.
# XcodeGen, Xcode e gli strumenti di gestione iOS sono disponibili solo su macOS.
set -Eeuo pipefail

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."
}

[[ "$(uname -s)" == "Darwin" ]] || fail "Questo script va eseguito su macOS con Xcode installato."

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
IOS_DIR="$REPO_DIR/apps/native/ios"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build"
DERIVED_DATA="$BUILD_ROOT/ios/xcode"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/ios/cargo}"

require_command xcodebuild
require_command xcrun
require_command python3
require_command openssl

# Una task dedicata può fissare il profilo tramite CIAO_IOS_PROFILE.
# Senza variabile resta disponibile la scelta interattiva, usata anche dalla task Debug.
if [[ -n "${CIAO_IOS_PROFILE:-}" ]]; then
    case "$CIAO_IOS_PROFILE" in
        Release|Debug) CONFIGURATION="$CIAO_IOS_PROFILE" ;;
        *) fail "CIAO_IOS_PROFILE deve essere Release oppure Debug." ;;
    esac
    echo "Profilo imposto dalla task: $CONFIGURATION"
else
    echo "Profilo di esecuzione:"
    echo "  1) Release"
    echo "  2) Debug"
    read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE
    case "${PROFILE_CHOICE:-1}" in
        1) CONFIGURATION="Release" ;;
        2) CONFIGURATION="Debug" ;;
        *) fail "Scelta del profilo non valida." ;;
    esac
fi

# Permette di scegliere tra il simulatore e un iPhone fisico collegato al Mac.
echo
echo "Destinazione iOS:"
echo "  1) Simulatore"
echo "  2) iPhone collegato"
read -r -p "Seleziona [1/2] (default 1): " DESTINATION_CHOICE
case "${DESTINATION_CHOICE:-1}" in
    1) DESTINATION_KIND="simulator" ;;
    2) DESTINATION_KIND="device" ;;
    *) fail "Scelta della destinazione non valida." ;;
esac

cd "$IOS_DIR"
XCODE_PROJECT="$IOS_DIR/Ciao-GUI.xcodeproj"
if command -v xcodegen >/dev/null 2>&1; then
    # Rigenera il progetto a partire da project.yml per tenere aggiornate le impostazioni.
    xcodegen generate --spec project.yml --project "$XCODE_PROJECT"
elif [[ -d "$XCODE_PROJECT" ]]; then
    # Se XcodeGen non c'è, riusa un progetto già generato in precedenza.
    echo "XcodeGen non trovato: riuso il progetto Xcode già generato."
else
    fail "XcodeGen non trovato. Installalo con Homebrew: brew install xcodegen"
fi

# Crea uno scheme condiviso anche quando viene riutilizzato un progetto vecchio.
python3 "$IOS_DIR/ensure_debug_scheme.py" "$XCODE_PROJECT"

DEVICE_ROWS=()
DEVICE_JSON=""
DEVICE_ID=""
DEVICE_NAME=""
DEVICE_STATE=""
DEVICE_VERSION=""
INSTALL_METHOD=""
STAGING_DIR=""

# Rimuove i file temporanei creati da questo script, anche se una fase fallisce.
cleanup() {
    [[ -z "$DEVICE_JSON" ]] || rm -f -- "$DEVICE_JSON"
    [[ -z "$STAGING_DIR" ]] || rm -rf -- "$STAGING_DIR"
}
trap cleanup EXIT

if [[ "$DESTINATION_KIND" == "simulator" ]]; then
    # Legge l'elenco strutturato dei simulatori e tiene solo quelli disponibili.
    DEVICE_LIST="$(xcrun simctl list devices available --json)"
    while IFS= read -r DEVICE_ROW; do
        [[ -n "$DEVICE_ROW" ]] && DEVICE_ROWS+=("$DEVICE_ROW")
    done < <(python3 -c '
import json, sys
devices = json.load(sys.stdin).get("devices", {})
for runtime_devices in devices.values():
    for device in runtime_devices:
        if device.get("isAvailable", True):
            print("{}|{}|{}".format(device["udid"], device["name"], device["state"]))
' <<< "$DEVICE_LIST")
    ((${#DEVICE_ROWS[@]} > 0)) || fail "Nessun simulatore iOS disponibile in Xcode."

    echo
    echo "Simulatori iOS disponibili:"
    for index in "${!DEVICE_ROWS[@]}"; do
        IFS='|' read -r _ DEVICE_NAME DEVICE_STATE <<< "${DEVICE_ROWS[$index]}"
        printf '  %d) %s (%s)\n' "$((index + 1))" "$DEVICE_NAME" "$DEVICE_STATE"
    done
else
    # xcdevice elenca anche i dispositivi legacy che non supportano CoreDevice/devicectl.
    DEVICE_JSON="$(mktemp "${TMPDIR:-/tmp}/ciao-gui-ios-devices.XXXXXX")"
    xcrun xcdevice list > "$DEVICE_JSON" || \
        fail "Non riesco a leggere i dispositivi Xcode. Collega e sblocca l'iPhone, poi autorizza il Mac nella finestra di dialogo sul telefono."

    while IFS= read -r DEVICE_ROW; do
        [[ -n "$DEVICE_ROW" ]] && DEVICE_ROWS+=("$DEVICE_ROW")
    done < <(python3 -c '
import json, sys

with open(sys.argv[1], encoding="utf-8") as file:
    payload = json.load(file)

# xcdevice restituisce un array con i dispositivi fisici e i simulatori.
devices = payload if isinstance(payload, list) else payload.get("devices", [])
for device in devices:
    if device.get("simulator", False) or not device.get("available", False):
        continue
    if device.get("platform") != "com.apple.platform.iphoneos":
        continue

    device_id = device.get("identifier")
    if not device_id:
        continue

    name = device.get("name") or device.get("modelName") or "iPhone senza nome"
    version = device.get("operatingSystemVersion", "versione sconosciuta")
    print("{}|{}|{}".format(device_id, name, version))
' "$DEVICE_JSON")

    ((${#DEVICE_ROWS[@]} > 0)) || fail "Nessun iPhone fisico disponibile per Xcode. Verifica il passaggio USB alla VM, sblocca il telefono e autorizza il Mac. Puoi controllare l'elenco con 'xcrun xcdevice list'."

    echo
    echo "iPhone collegati o abbinati:"
    for index in "${!DEVICE_ROWS[@]}"; do
        IFS='|' read -r _ DEVICE_NAME DEVICE_VERSION <<< "${DEVICE_ROWS[$index]}"
        printf '  %d) %s — iOS %s\n' "$((index + 1))" "$DEVICE_NAME" "$DEVICE_VERSION"
    done
fi

read -r -p "Seleziona dispositivo [1-${#DEVICE_ROWS[@]}] (default 1): " DEVICE_CHOICE
DEVICE_CHOICE="${DEVICE_CHOICE:-1}"
[[ "$DEVICE_CHOICE" =~ ^[0-9]+$ ]] || fail "Selezione dispositivo non valida."
(( DEVICE_CHOICE >= 1 && DEVICE_CHOICE <= ${#DEVICE_ROWS[@]} )) || fail "Selezione dispositivo fuori intervallo."

if [[ "$DESTINATION_KIND" == "simulator" ]]; then
    IFS='|' read -r DEVICE_ID DEVICE_NAME DEVICE_STATE <<< "${DEVICE_ROWS[$((DEVICE_CHOICE - 1))]}"
    if [[ "$DEVICE_STATE" != "Booted" ]]; then
        xcrun simctl boot "$DEVICE_ID"
    fi
    xcrun simctl bootstatus "$DEVICE_ID" -b
    PRODUCT_PLATFORM="iphonesimulator"
else
    IFS='|' read -r DEVICE_ID DEVICE_NAME DEVICE_VERSION <<< "${DEVICE_ROWS[$((DEVICE_CHOICE - 1))]}"
    PRODUCT_PLATFORM="iphoneos"

    # CoreDevice/devicectl gestisce iOS 17+. Per iOS 15/16 serve ios-deploy.
    DEVICE_OS_MAJOR="${DEVICE_VERSION%%.*}"
    [[ "$DEVICE_OS_MAJOR" =~ ^[0-9]+$ ]] || fail "Non riesco a determinare la versione iOS del dispositivo: $DEVICE_VERSION"
    if (( DEVICE_OS_MAJOR < 17 )); then
        INSTALL_METHOD="ios-deploy"
        if [[ "$CONFIGURATION" == "Release" ]]; then
            command -v ios-deploy >/dev/null 2>&1 || \
                fail "Per iOS $DEVICE_VERSION installa ios-deploy nel macOS guest: brew install ios-deploy"
        fi
    else
        INSTALL_METHOD="devicectl"
    fi

    # Un iPhone reale richiede una firma di sviluppo associata a un team Xcode.
    # Il suffisso tra parentesi nel nome del certificato non è il Team ID:
    # il Team ID si ricava dal profilo di provisioning o dalle impostazioni Xcode.
    REQUESTED_TEAM="${DEVELOPMENT_TEAM:-}"
    PROFILE_UUID=""
    PROFILE_TEAM=""
    if [[ "$INSTALL_METHOD" == "ios-deploy" ]]; then
        # Riusa il profilo creato da Xcode GUI, evitando di chiedere a xcodebuild
        # di autenticarsi di nuovo al portale Apple per la firma automatica.
        PROFILE_MATCH="$(python3 -c '
import datetime
import fnmatch
import glob
import os
import plistlib
import subprocess
import sys

requested_team, device_id, bundle_id, derived_data = sys.argv[1:]
normalize_id = lambda value: value.replace("-", "").lower()
profile_dirs = [
    os.path.expanduser("~/Library/MobileDevice/Provisioning Profiles"),
    os.path.expanduser("~/Library/Developer/Xcode/UserData/Provisioning Profiles"),
]
profile_paths = []
for directory in profile_dirs:
    for extension in ("mobileprovision", "provisionprofile"):
        profile_paths.extend(glob.glob(os.path.join(directory, "*." + extension)))

# Cerca anche il profilo incorporato nel bundle compilato da Xcode GUI.
derived_data_roots = [
    derived_data,
    os.path.expanduser("~/Library/Developer/Xcode/DerivedData"),
]
for directory in derived_data_roots:
    profile_paths.extend(glob.glob(os.path.join(
        directory, "**", "Build", "Products", "*-iphoneos",
        "Ciao-GUI.app", "embedded.mobileprovision"
    ), recursive=True))

matches = []

for path in dict.fromkeys(profile_paths):
    try:
        try:
            decoded = subprocess.run(
                ["security", "cms", "-D", "-i", path],
                check=True,
                capture_output=True,
            ).stdout
        except (OSError, subprocess.CalledProcessError):
            # Alcune versioni di macOS/Xcode non decodificano i profili gestiti
            # da Xcode con `security cms`; OpenSSL estrae lo stesso CMS firmato.
            decoded = subprocess.run(
                ["openssl", "cms", "-verify", "-noverify", "-inform", "DER", "-in", path],
                check=True,
                capture_output=True,
            ).stdout
        profile = plistlib.loads(decoded)
    except (OSError, subprocess.CalledProcessError, plistlib.InvalidFileException):
        continue

    profile_teams = profile.get("TeamIdentifier", [])
    if not profile_teams or (requested_team and requested_team not in profile_teams):
        continue
    provisioned_devices = profile.get("ProvisionedDevices", [])
    if normalize_id(device_id) not in {normalize_id(value) for value in provisioned_devices}:
        continue

    application_id = profile.get("Entitlements", {}).get("application-identifier", "")
    prefix, separator, app_pattern = application_id.partition(".")
    app_prefixes = profile.get("ApplicationIdentifierPrefix", [])
    if not separator or prefix not in app_prefixes or not fnmatch.fnmatchcase(bundle_id, app_pattern):
        continue

    expiration = profile.get("ExpirationDate")
    if expiration is not None:
        if expiration.tzinfo is None:
            expiration = expiration.replace(tzinfo=datetime.timezone.utc)
        if expiration <= datetime.datetime.now(datetime.timezone.utc):
            continue

    matches.append((
        profile.get("UUID", ""),
        profile_teams[0],
        expiration or datetime.datetime.max.replace(tzinfo=datetime.timezone.utc),
    ))

if matches:
    matches.sort(key=lambda item: item[2], reverse=True)
    print(matches[0][0] + "|" + matches[0][1])
' "$REQUESTED_TEAM" "$DEVICE_ID" "com.dave2k.ciaogui" "$DERIVED_DATA")"
        if [[ -n "$PROFILE_MATCH" ]]; then
            IFS='|' read -r PROFILE_UUID PROFILE_TEAM <<< "$PROFILE_MATCH"
            if [[ -z "$REQUESTED_TEAM" ]]; then
                DEVELOPMENT_TEAM="$PROFILE_TEAM"
            fi
            echo "Profilo Xcode gestito trovato: $PROFILE_UUID"
        else
            echo "Nessun provisioning profile locale trovato; proverò la firma automatica di Xcode."
        fi
    fi

    if [[ -z "${DEVELOPMENT_TEAM:-}" ]]; then
        # Usa il team già selezionato nel progetto Xcode come fallback.
        DEVELOPMENT_TEAM="$(env -u DEVELOPMENT_TEAM xcodebuild \
            -project "$XCODE_PROJECT" \
            -scheme Ciao-GUI \
            -configuration "$CONFIGURATION" \
            -showBuildSettings 2>/dev/null |
            sed -n 's/^[[:space:]]*DEVELOPMENT_TEAM = //p' | head -n 1)"
    fi

    [[ "$DEVELOPMENT_TEAM" =~ ^[A-Z0-9]{10}$ ]] || \
        fail "Team ID non trovato. Seleziona un Personal Team in Xcode > Signing & Capabilities."
    echo "Team ID di sviluppo: $DEVELOPMENT_TEAM"
fi

echo
echo "Build Ciao-GUI iOS $CONFIGURATION per $DEVICE_NAME"
# Xcode passa la destinazione al build helper, che sceglie il target Rust corretto.
XCODEBUILD_ARGS=(
    -project "$XCODE_PROJECT"
    -scheme Ciao-GUI
    -configuration "$CONFIGURATION"
    -destination "id=$DEVICE_ID"
    -derivedDataPath "$DERIVED_DATA"
    "CARGO_TARGET_DIR=$CARGO_TARGET_DIR"
)

if [[ "$DESTINATION_KIND" == "device" ]]; then
    # Il profilo creato dal progetto è Xcode-managed: deve essere selezionato
    # dalla firma automatica, senza passarlo come profilo manuale.
    XCODEBUILD_ARGS+=(
        "DEVELOPMENT_TEAM=$DEVELOPMENT_TEAM"
        -allowProvisioningUpdates
        -allowProvisioningDeviceRegistration
        "CODE_SIGN_STYLE=Automatic"
    )
fi

xcodebuild "${XCODEBUILD_ARGS[@]}" build

APP_PATH="$DERIVED_DATA/Build/Products/${CONFIGURATION}-${PRODUCT_PLATFORM}/Ciao-GUI.app"
[[ -d "$APP_PATH" ]] || fail "App iOS compilata non trovata: $APP_PATH"

if [[ "$CONFIGURATION" == "Debug" ]]; then
    # Per i breakpoint l'avvio deve passare da Xcode/LLDB, non da devicectl o ios-deploy.
    echo "Build Debug completata per $DEVICE_NAME. Apro il progetto con lo scheme LLDB condiviso."
    open -a Xcode "$XCODE_PROJECT" || fail "Non riesco ad aprire Xcode. Apri $XCODE_PROJECT e avvia Ciao-GUI con Run (▶)."
    echo "In Xcode seleziona $DEVICE_NAME, verifica lo scheme Ciao-GUI (Debug) e premi Run (▶)."
    exit 0
fi

# Il build può trovarsi su un disco esterno. InstallCoordination del simulatore
# può fallire nel creare il trasferimento promesso da quel volume; ditto copia
# il bundle su un percorso temporaneo locale prima di passarlo agli strumenti Xcode.
# Su macOS /tmp punta al disco di sistema anche quando il repository è su /Volumes.
STAGING_DIR="$(mktemp -d "/tmp/ciao-gui-ios-app.XXXXXX")"
STAGED_APP_PATH="$STAGING_DIR/Ciao-GUI.app"
ditto "$APP_PATH" "$STAGED_APP_PATH"

if [[ "$DESTINATION_KIND" == "simulator" ]]; then
    open -a Simulator --args -CurrentDeviceUDID "$DEVICE_ID"
    xcrun simctl install "$DEVICE_ID" "$STAGED_APP_PATH"
    xcrun simctl launch "$DEVICE_ID" com.dave2k.ciaogui
else
    if [[ "$INSTALL_METHOD" == "ios-deploy" ]]; then
        # ios-deploy installa l'app da -b; -d aggiunge l'avvio tramite LLDB.
        # In Release installiamo senza debugger: su iOS 15 si apre poi l'icona
        # dell'app sull'iPhone. In Debug proviamo l'avvio LLDB e usiamo Xcode GUI
        # come fallback se la vecchia connessione di debug non parte.
        if [[ "$CONFIGURATION" == "Release" ]]; then
            ios-deploy --id "$DEVICE_ID" --bundle "$STAGED_APP_PATH" --no-wifi
        elif ! ios-deploy --id "$DEVICE_ID" --bundle "$STAGED_APP_PATH" --debug --justlaunch --no-wifi; then
            echo "Avviso: ios-deploy non è riuscito ad avviare Ciao-GUI tramite LLDB."
            echo "Apro Xcode per avviare la configurazione Debug."
            if open -a Xcode "$XCODE_PROJECT"; then
                echo "Xcode è aperto: verifica $DEVICE_NAME come destinazione e premi Run (▶)."
                exit 0
            fi
            fail "Avvio automatico non riuscito. Apri $XCODE_PROJECT in Xcode e premi Run (▶)."
        fi
    else
        xcrun devicectl device install app --device "$DEVICE_ID" "$STAGED_APP_PATH"
        xcrun devicectl device process launch --device "$DEVICE_ID" com.dave2k.ciaogui
    fi
fi

if [[ "$DESTINATION_KIND" == "device" && "$INSTALL_METHOD" == "ios-deploy" && "$CONFIGURATION" == "Release" ]]; then
    echo "Ciao-GUI iOS Release installata su $DEVICE_NAME. Apri l'app dall'iPhone."
else
    echo "Ciao-GUI iOS $CONFIGURATION avviata su $DEVICE_NAME."
fi
