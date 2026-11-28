#!/usr/bin/env bash
# Compila, installa e avvia Ciao-GUI su iOS.
# Chiede se usare il simulatore Xcode oppure un iPhone/iPad reale.
# Eseguire da qualsiasi directory: bash scripts/iphone-build-run.sh


SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
IOS_DIR="$REPO_DIR/apps/native/ios"
PROJECT="$IOS_DIR/Ciao-GUI.xcodeproj"
SCHEME="Ciao-GUI"
BUNDLE_ID="com.dave2k.ciaogui"

# Sorgenti nel repository condiviso; build, target Cargo e DerivedData sul disco locale macOS.
WORK_DIR="$HOME/source/macos/Ciao-GUI"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$WORK_DIR/target}"
DERIVED_DATA_DIR="$WORK_DIR/ios-derived"
LOG_DIR="$WORK_DIR/logs"
PACKAGE_DIR="$WORK_DIR/packages"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

choose_build_mode() {
    local selected=0 key

    echo "========== MODALITÀ DI COMPILAZIONE =========="
    echo "Usa ↑/↓ per scegliere e Invio per confermare."

    while true; do
        if [ "$selected" -eq 0 ]; then
            printf '\r\033[2K  \033[7m> Debug\033[0m\n'
            printf '\r\033[2K    Release\n'
        else
            printf '\r\033[2K    Debug\n'
            printf '\r\033[2K  \033[7m> Release\033[0m\n'
        fi

        IFS= read -rsn1 key || fail "Impossibile leggere la selezione dal terminale."
        if [[ "$key" == $'\033' ]]; then
            IFS= read -rsn2 key || true
            case "$key" in
                '[A') selected=0 ;;
                '[B') selected=1 ;;
            esac
            printf '\033[2A'
        elif [[ -z "$key" ]]; then
            break
        fi
    done

    if [ "$selected" -eq 0 ]; then
        BUILD_MODE="debug"
    else
        BUILD_MODE="release"
    fi
    printf '\nModalità selezionata: %s\n' "$BUILD_MODE"
}

choose_build_mode
if [ "$BUILD_MODE" = "release" ]; then
    CONFIGURATION="Release"
else
    CONFIGURATION="Debug"
fi

[ "$(uname -s)" = "Darwin" ] || fail "Questo script deve essere eseguito su macOS."
for tool in xcodebuild xcrun cargo rustup python3; do
    command -v "$tool" >/dev/null 2>&1 || fail "$tool non trovato."
done
[ -f "$IOS_DIR/project.yml" ] || fail "Manca apps/native/ios/project.yml."
[ -f "$IOS_DIR/build_for_ios_with_cargo.bash" ] || fail "Manca lo script Rust per iOS."
rustup target list --installed | grep -Fxq aarch64-apple-ios ||
    fail "Target Rust device mancante: rustup target add aarch64-apple-ios."
mkdir -p "$CARGO_TARGET_DIR" "$DERIVED_DATA_DIR" "$LOG_DIR" "$PACKAGE_DIR" ||
    fail "Impossibile creare le cartelle di lavoro."
export CARGO_TARGET_DIR

echo "========== DESTINAZIONE IPHONE =========="
echo "  1) Simulatore iOS"
echo "  2) iPhone/iPad reale"
printf "Scelta [1-2]: "
read -r MODE
case "$MODE" in
    1) MODE="simulator" ;;
    2) MODE="device" ;;
    *) fail "Scelta non valida." ;;
esac

echo
echo "========== PROGETTO XCODE =========="
if [ ! -d "$PROJECT" ]; then
    if command -v xcodegen >/dev/null 2>&1; then
        XCODEGEN="$(command -v xcodegen)"
    elif [ -x "$HOME/.local/bin/xcodegen" ]; then
        XCODEGEN="$HOME/.local/bin/xcodegen"
    else
        fail "Progetto Xcode assente e XcodeGen non trovato."
    fi
    (cd "$IOS_DIR" && "$XCODEGEN" generate --spec project.yml) ||
        fail "Generazione del progetto Xcode non riuscita."
else
    echo "Progetto Xcode già generato: conservo la configurazione locale di firma."
fi
[ -d "$PROJECT" ] || fail "Progetto Xcode non trovato: $PROJECT."
xcodebuild -list -project "$PROJECT" >/dev/null 2>&1 ||
    fail "Progetto Xcode non valido o non leggibile."

select_simulator() {
    local json="$LOG_DIR/ios-simulators.json"
    xcrun simctl list devices available -j >"$json" ||
        fail "Impossibile leggere l'elenco dei simulatori iOS."

    local simulators=()
    while IFS='|' read -r name udid state; do
        [ -n "$udid" ] && simulators+=("$name|$udid|$state")
    done < <(python3 - "$json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    data = json.load(source)
for runtime, devices in data.get("devices", {}).items():
    if ".iOS-" not in runtime:
        continue
    for device in devices:
        if device.get("isAvailable", True):
            print("{}|{}|{}".format(device.get("name", "iPhone"), device.get("udid", ""), device.get("state", "Shutdown")))
PY
)

    [ "${#simulators[@]}" -gt 0 ] || fail "Nessun simulatore iOS disponibile in Xcode."

    if [ -n "${IOS_SIMULATOR_UDID:-}" ]; then
        SIMULATOR_UDID="$IOS_SIMULATOR_UDID"
        SIMULATOR_NAME="$SIMULATOR_UDID"
        return
    fi

    echo "Simulatori iOS disponibili:"
    local i
    for ((i=0; i<${#simulators[@]}; i++)); do
        IFS='|' read -r name udid state <<< "${simulators[$i]}"
        printf "  %d) %s — %s\n" "$((i+1))" "$name" "$state"
    done
    printf "Seleziona il simulatore [1-%d]: " "${#simulators[@]}"
    read -r answer
    [[ "$answer" =~ ^[0-9]+$ ]] || fail "Selezione non valida."
    (( answer >= 1 && answer <= ${#simulators[@]} )) || fail "Selezione fuori intervallo."
    IFS='|' read -r SIMULATOR_NAME SIMULATOR_UDID SIMULATOR_STATE <<< "${simulators[$((answer-1))]}"
}

run_simulator() {
    select_simulator
    local build_log="$LOG_DIR/ios-simulator-build.log"
    local app="$DERIVED_DATA_DIR/Build/Products/$CONFIGURATION-iphonesimulator/Ciao-GUI.app"

    local simulator_target
    if [ "$(uname -m)" = "arm64" ]; then
        simulator_target="aarch64-apple-ios-sim"
    else
        simulator_target="x86_64-apple-ios"
    fi
    rustup target list --installed | grep -Fxq "$simulator_target" ||
        fail "Target Rust simulatore mancante: rustup target add $simulator_target."

    echo
    echo "========== AVVIO SIMULATORE =========="
    if ! xcrun simctl list devices | grep -F "$SIMULATOR_UDID" | grep -q "(Booted)"; then
        xcrun simctl boot "$SIMULATOR_UDID" || fail "Avvio del simulatore non riuscito."
    fi
    xcrun simctl bootstatus "$SIMULATOR_UDID" -b ||
        fail "Il simulatore non ha completato l'avvio."
    open -a Simulator || fail "Impossibile aprire Simulator."

    echo
    echo "========== COMPILAZIONE SIMULATORE =========="
    if ! xcodebuild \
        -project "$PROJECT" \
        -scheme "$SCHEME" \
        -configuration "$CONFIGURATION" \
        -sdk iphonesimulator \
        -destination "platform=iOS Simulator,id=$SIMULATOR_UDID" \
        -derivedDataPath "$DERIVED_DATA_DIR" \
        CODE_SIGNING_ALLOWED=NO \
        build >"$build_log" 2>&1; then
        tail -n 80 "$build_log" || true
        fail "Build iOS Simulator non riuscita. Log: $build_log."
    fi

    [ -d "$app" ] || fail "App del simulatore non trovata: $app."
    echo
    echo "========== INSTALLAZIONE E AVVIO =========="
    xcrun simctl install "$SIMULATOR_UDID" "$app" ||
        fail "Installazione nel simulatore non riuscita."
    xcrun simctl launch "$SIMULATOR_UDID" "$BUNDLE_ID" ||
        fail "Avvio di Ciao-GUI nel simulatore non riuscito."
    echo "Ciao-GUI avviata nel simulatore $SIMULATOR_NAME."
}

select_device() {
    local json="$LOG_DIR/xcdevice-list.json"
    xcrun xcdevice list >"$json" ||
        fail "Impossibile leggere i dispositivi iOS da Xcode."

    local devices=()
    while IFS='|' read -r name identifier; do
        [ -n "$identifier" ] && devices+=("$name|$identifier")
    done < <(python3 - "$json" <<'PY'
import json, sys
with open(sys.argv[1], encoding="utf-8") as source:
    data = json.load(source)
for device in data:
    if device.get("platform") == "com.apple.platform.iphoneos" and device.get("available") is True:
        print("{}|{}".format(device.get("name", "iPhone"), device.get("identifier", "")))
PY
)

    [ "${#devices[@]}" -gt 0 ] || fail "Nessun iPhone/iPad reale disponibile in Xcode. Collegare e sbloccare il dispositivo."

    if [ -n "${IOS_DEVICE_NAME:-}" ]; then
        local entry name identifier
        for entry in "${devices[@]}"; do
            IFS='|' read -r name identifier <<< "$entry"
            if [ "$name" = "$IOS_DEVICE_NAME" ] || [ "$identifier" = "$IOS_DEVICE_NAME" ]; then
                DEVICE_NAME="$name"
                DEVICE_ID="$identifier"
                return
            fi
        done
        fail "Dispositivo '$IOS_DEVICE_NAME' non trovato tra quelli disponibili."
    fi

    if [ "${#devices[@]}" -eq 1 ]; then
        IFS='|' read -r DEVICE_NAME DEVICE_ID <<< "${devices[0]}"
        return
    fi

    echo "Dispositivi iOS disponibili:"
    local i
    for ((i=0; i<${#devices[@]}; i++)); do
        IFS='|' read -r name identifier <<< "${devices[$i]}"
        printf "  %d) %s — %s\n" "$((i+1))" "$name" "$identifier"
    done
    printf "Seleziona il dispositivo [1-%d]: " "${#devices[@]}"
    read -r answer
    [[ "$answer" =~ ^[0-9]+$ ]] || fail "Selezione non valida."
    (( answer >= 1 && answer <= ${#devices[@]} )) || fail "Selezione fuori intervallo."
    IFS='|' read -r DEVICE_NAME DEVICE_ID <<< "${devices[$((answer-1))]}"
}

create_ipa() {
    local app="$DERIVED_DATA_DIR/Build/Products/$CONFIGURATION-iphoneos/Ciao-GUI.app"
    local ipa="$PACKAGE_DIR/Ciao-GUI-$CONFIGURATION.ipa"
    local temp_dir
    temp_dir="$(mktemp -d "$PACKAGE_DIR/ipa-tmp.XXXXXX")" ||
        fail "Impossibile creare la cartella temporanea per l'IPA."
    mkdir -p "$temp_dir/Payload" || fail "Impossibile preparare l'IPA."
    ditto "$app" "$temp_dir/Payload/Ciao-GUI.app" || fail "Copia dell'app nell'IPA non riuscita."
    rm -f "$ipa"
    (cd "$temp_dir" && /usr/bin/zip -qr "$ipa" Payload) || fail "Creazione IPA non riuscita."
    rm -rf "$temp_dir"
    [ -s "$ipa" ] || fail "IPA non creato."
    echo "$ipa"
}

run_device() {
    local build_log="$LOG_DIR/ios-device-build.log"
    local install_log="$LOG_DIR/ios-device-install.log"
    local app="$DERIVED_DATA_DIR/Build/Products/$CONFIGURATION-iphoneos/Ciao-GUI.app"

    select_device

    echo
    echo "========== CERTIFICATO E TEAM =========="
    local identities
    identities="$(security find-identity -v -p codesigning 2>&1 || true)"
    printf '%s\n' "$identities"
    printf '%s\n' "$identities" | grep -q 'Apple Development:' ||
        fail "Certificato Apple Development assente. Configurare Xcode > Settings > Accounts."

    local settings team_id
    settings="$(xcodebuild -project "$PROJECT" -scheme "$SCHEME" -configuration "$CONFIGURATION" -destination 'generic/platform=iOS' -showBuildSettings 2>/dev/null)" ||
        fail "Lettura impostazioni Xcode non riuscita."
    team_id="${IOS_DEVELOPMENT_TEAM:-$(printf '%s\n' "$settings" | awk -F ' = ' '/^[[:space:]]*DEVELOPMENT_TEAM = / {gsub(/[[:space:]]/, "", $2); if ($2 != "") {print $2; exit}}')}"
    [ -n "$team_id" ] || fail "DEVELOPMENT_TEAM non configurato nel progetto Xcode. Configurare Signing & Capabilities."

    echo "Dispositivo: $DEVICE_NAME"
    echo "Team Apple:  $team_id"
    echo "Target Rust: aarch64-apple-ios"
    echo "Artefatti:   $WORK_DIR"

    echo
    echo "========== COMPILAZIONE IPHONE/IPAD =========="
    if ! xcodebuild \
        -project "$PROJECT" \
        -scheme "$SCHEME" \
        -configuration "$CONFIGURATION" \
        -sdk iphoneos \
        -destination 'generic/platform=iOS' \
        -derivedDataPath "$DERIVED_DATA_DIR" \
        -allowProvisioningUpdates \
        DEVELOPMENT_TEAM="$team_id" \
        CODE_SIGN_STYLE=Automatic \
        'CODE_SIGN_IDENTITY=Apple Development' \
        build >"$build_log" 2>&1; then
        tail -n 80 "$build_log" || true
        fail "Build iOS device non riuscita. Log: $build_log."
    fi

    [ -d "$app" ] && [ -f "$app/Ciao-GUI" ] || fail "Bundle Ciao-GUI.app non trovato: $app."
    file "$app/Ciao-GUI"
    lipo "$app/Ciao-GUI" -verify_arch arm64 || fail "Binario senza architettura arm64."
    local app_bundle_id
    app_bundle_id="$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$app/Info.plist")"
    [ "$app_bundle_id" = "$BUNDLE_ID" ] || fail "Bundle ID inatteso: $app_bundle_id."
    codesign --verify --deep --strict "$app" || fail "Firma dell'app non valida."

    echo
    echo "========== INSTALLAZIONE E AVVIO =========="
    if xcrun devicectl device install app --device "$DEVICE_ID" "$app" >"$install_log" 2>&1; then
        cat "$install_log"
        if xcrun devicectl device process launch --device "$DEVICE_ID" "$BUNDLE_ID"; then
            echo "Ciao-GUI installata e avviata su $DEVICE_NAME."
            return
        fi
        echo "Installazione riuscita; avvio automatico non disponibile."
    else
        tail -n 35 "$install_log" || true
        echo "Installazione automatica tramite CoreDevice non disponibile."
    fi

    local ipa
    ipa="$(create_ipa)" || fail "Creazione dell'IPA non riuscita."
    open -a Xcode "$PROJECT" >/dev/null 2>&1 || true
    cat <<EOF2

Build firmata completata. Per installare manualmente:
1. In Xcode aprire Window > Devices and Simulators.
2. Selezionare $DEVICE_NAME.
3. In Installed Apps premere + e scegliere:
   $ipa
4. Avviare Ciao-GUI dalla schermata Home.

EOF2
}

echo
echo "========== CIAO-GUI IOS =========="
echo "Repository: $REPO_DIR"
echo "Modalità:   $CONFIGURATION"
echo "Artefatti:  $WORK_DIR"

if [ "$MODE" = "simulator" ]; then
    run_simulator
else
    run_device
fi
