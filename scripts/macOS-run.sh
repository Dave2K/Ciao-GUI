#!/usr/bin/env bash
# Avvia la versione desktop su macOS con il profilo selezionato qui sotto.
# Lo script esegue Cargo direttamente e non richiede CodeLLDB.
set -Eeuo pipefail

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "Questo script va eseguito su macOS." >&2
    exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build"
# È possibile passare CARGO_TARGET_DIR dall'ambiente per cambiare destinazione.
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/macos}"

# Se non viene inserita una scelta, viene usata Release.
echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug desktop"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE

case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_NAME="Release" ;;
    2) PROFILE_NAME="Debug" ;;
    *) echo "Scelta non valida." >&2; exit 1 ;;
esac

cd "$REPO_DIR"
echo "Avvio Ciao-GUI macOS ($PROFILE_NAME)"
if [[ "$PROFILE_NAME" == "Release" ]]; then
    cargo run --release --package ciao-gui-native --bin ciao-gui-native
else
    cargo run --package ciao-gui-native --bin ciao-gui-native
fi
