#!/usr/bin/env bash
# Avvia il backend Google Drive locale (Linux) e il server Trunk per il client Web.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
require_command() { command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."; }

case "$(uname -s)" in
    Linux) HOST_OS="linux" ;;
    Darwin) HOST_OS="macos" ;;
    *) fail "Sistema non supportato. Su Windows usa scripts/run/webOS-run.ps1." ;;
esac

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
WEB_DIR="$REPO_DIR/sources/apps/web"
BUILD_ROOT="$REPO_DIR/build"
CARGO_TARGET_DIR="$BUILD_ROOT/$HOST_OS/web/cargo"
TRUNK_BUILD_DIST="$BUILD_ROOT/$HOST_OS/web/artifacts/dist"
WEB_LOG_ROOT="$BUILD_ROOT/$HOST_OS/web/logs"

[[ -d "$CARGO_TARGET_DIR" && -d "$TRUNK_BUILD_DIST" ]] || fail "Directory Web assenti. Esegui prima: python3 scripts/setup/setup-build.py"
[[ -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.lock non trovato."
export CARGO_TARGET_DIR TRUNK_BUILD_DIST

require_command cargo
require_command rustup
require_command trunk
TRUNK_VERSION="$(trunk --version | awk '{print $2}')"
if [[ ! "$TRUNK_VERSION" =~ ^([0-9]+)\.([0-9]+)\.([0-9]+)$ ]]; then
    fail "Impossibile interpretare la versione Trunk: $TRUNK_VERSION"
fi
TRUNK_MAJOR=$((10#${BASH_REMATCH[1]}))
TRUNK_MINOR=$((10#${BASH_REMATCH[2]}))
TRUNK_PATCH=$((10#${BASH_REMATCH[3]}))
if (( TRUNK_MAJOR < 0 || (TRUNK_MAJOR == 0 && TRUNK_MINOR < 22) || (TRUNK_MAJOR == 0 && TRUNK_MINOR == 22 && TRUNK_PATCH < 2) )); then
    fail "Trunk >=0.22.2 richiesto. Trovata: $TRUNK_VERSION. Aggiorna con: cargo install trunk --locked"
fi
rustup target list --installed | grep -Fxq "wasm32-unknown-unknown" || fail "Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown"

PROFILE="${1:-}"
if [[ -z "$PROFILE" ]]; then
    echo "Profilo Web:"
    echo "  1) Release"
    echo "  2) Debug (simboli DWARF)"
    read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE
    case "${PROFILE_CHOICE:-1}" in
        1) PROFILE="--release" ;;
        2) PROFILE="--debug" ;;
        *) fail "Scelta non valida." ;;
    esac
fi

API_PID=""
API_LOG="$WEB_LOG_ROOT/debug/google-drive-server.log"
cleanup_api() {
    if [[ -n "$API_PID" ]] && kill -0 "$API_PID" 2>/dev/null; then
        kill "$API_PID" 2>/dev/null || true
        wait "$API_PID" 2>/dev/null || true
    fi
}
trap cleanup_api EXIT

if [[ "$HOST_OS" == "linux" ]]; then
    require_command curl
    mkdir -p "$(dirname -- "$API_LOG")"

    if curl --silent --fail http://127.0.0.1:8081/api/health >/dev/null 2>&1; then
        echo "Backend Google Drive già attivo su http://127.0.0.1:8081"
    else
        echo "Compilazione backend Google Drive locale..."
        cargo build --locked --package ciao-gui-web-server
        API_BINARY="$CARGO_TARGET_DIR/debug/ciao-gui-web-server"
        [[ -x "$API_BINARY" ]] || fail "Backend compilato ma binario non trovato: $API_BINARY"
        "$API_BINARY" >"$API_LOG" 2>&1 &
        API_PID=$!

        API_READY=0
        for _ in {1..50}; do
            if curl --silent --fail http://127.0.0.1:8081/api/health >/dev/null 2>&1; then
                API_READY=1
                break
            fi
            if ! kill -0 "$API_PID" 2>/dev/null; then
                break
            fi
            sleep 0.1
        done

        if [[ "$API_READY" -ne 1 ]]; then
            echo "Log backend:"
            cat "$API_LOG" 2>/dev/null || true
            fail "Backend Google Drive non si è avviato su 127.0.0.1:8081."
        fi
        echo "Backend Google Drive avviato su http://127.0.0.1:8081"
        echo "Log backend: $API_LOG"
    fi
else
    echo "Backend Google Drive locale automatico disponibile per ora soltanto su Kubuntu/Linux."
fi

case "$PROFILE" in
    --release|release)
        PROFILE_NAME="release"
        TRUNK_CONFIG="Trunk.toml"
        TRUNK_ARGS=(--release)
        ;;
    --debug|debug)
        PROFILE_NAME="debug"
        TRUNK_CONFIG="Trunk.debug.toml"
        TRUNK_ARGS=()
        ;;
    *) fail "Parametro non valido: $PROFILE. Usa --release oppure --debug." ;;
esac

WEB_LOG_DIR="$WEB_LOG_ROOT/$PROFILE_NAME"
mkdir -p "$WEB_LOG_DIR"
export CIAO_GUI_LOG_DIR="$WEB_LOG_DIR"
TRUNK_LOG="$WEB_LOG_DIR/trunk.log"
: > "$TRUNK_LOG"

cd "$WEB_DIR"
echo "Avvio Web ${PROFILE_NAME^} su http://127.0.0.1:8080"
echo "Log Trunk: $TRUNK_LOG"
trunk --config "$TRUNK_CONFIG" serve "${TRUNK_ARGS[@]}" 2>&1 | tee -a "$TRUNK_LOG"
