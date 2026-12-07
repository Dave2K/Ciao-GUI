#!/usr/bin/env bash
# Compila l'applicazione Web e la serve in locale con Trunk.
# Lo script mantiene attivo il server e aggiorna la pagina quando cambiano i file.
set -Eeuo pipefail

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."
}

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
WEB_DIR="$REPO_DIR/apps/web"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build"

# Cargo e gli output finali Trunk sono separati dalle build desktop e restano fuori dal repository.
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/web}"
export TRUNK_BUILD_DIST="${TRUNK_BUILD_DIST:-$BUILD_ROOT/web/dist}"

require_command cargo
require_command rustup
if ! command -v trunk >/dev/null 2>&1; then
    fail "Trunk non è installato. Installalo con: cargo install trunk --locked"
fi

# Trunk compila il crate Rust per WebAssembly, quindi il target wasm deve essere presente.
if ! rustup target list --installed | grep -Fxq "wasm32-unknown-unknown"; then
    fail "Target WebAssembly mancante. Installalo con: rustup target add wasm32-unknown-unknown"
fi

echo "Profilo dell'applicazione Web:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE

case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_NAME="Release" ;;
    2) PROFILE_NAME="Debug" ;;
    *) fail "Scelta del profilo non valida." ;;
esac

cd "$WEB_DIR"
echo "Avvio Trunk ($PROFILE_NAME) in http://127.0.0.1:8080"
# `serve` compila e mantiene un server di sviluppo attivo; Ctrl+C lo arresta.
if [[ "$PROFILE_NAME" == "Release" ]]; then
    trunk serve --release
else
    trunk serve
fi
