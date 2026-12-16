#!/usr/bin/env bash
# Avvia il server Trunk in una cache isolata per il sistema operativo corrente.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
require_command() { command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."; }

case "$(uname -s)" in
    Linux) HOST_OS="linux" ;;
    Darwin) HOST_OS="macos" ;;
    *) fail "Sistema non supportato. Su Windows usa scripts/webOS-run.ps1." ;;
esac

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
WEB_DIR="$REPO_DIR/apps/web"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/Ciao-GUI-build"
CARGO_TARGET_DIR="$BUILD_ROOT/$HOST_OS/web/cargo"
TRUNK_BUILD_DIST="$BUILD_ROOT/$HOST_OS/web/dist"

[[ -d "$CARGO_TARGET_DIR" && -d "$TRUNK_BUILD_DIST" ]] || fail "Directory Web assenti. Esegui prima: bash scripts/setup-build.sh"
[[ -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.lock non trovato."
export CARGO_TARGET_DIR TRUNK_BUILD_DIST

require_command cargo
require_command rustup
require_command trunk
TRUNK_VERSION="$(trunk --version | awk '{print $2}')"
[[ "$TRUNK_VERSION" == "0.22.2" ]] || fail "Versione Trunk richiesta: 0.22.2. Trovata: $TRUNK_VERSION. Installa con: cargo install trunk --version 0.22.2 --locked"
rustup target list --installed | grep -Fxq "wasm32-unknown-unknown" || fail "Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown"

PROFILE="\${1:-}"
if [[ -z "$PROFILE" ]]; then
    echo "Profilo Web:"
    echo "  1) Release"
    echo "  2) Debug (simboli DWARF)"
    read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE
    case "\${PROFILE_CHOICE:-1}" in
        1) PROFILE="--release" ;;
        2) PROFILE="--debug" ;;
        *) fail "Scelta non valida." ;;
    esac
fi

cd "$WEB_DIR"
case "$PROFILE" in
    --release|release) echo "Avvio Web Release su http://127.0.0.1:8080"; trunk --config Trunk.toml serve --release ;;
    --debug|debug) echo "Avvio Web Debug su http://127.0.0.1:8080"; trunk --config Trunk.debug.toml serve ;;
    *) fail "Parametro non valido: $PROFILE. Usa --release oppure --debug." ;;
esac
