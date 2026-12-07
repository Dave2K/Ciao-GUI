#!/usr/bin/env bash
# Avvia la versione desktop su Linux. Non avvia un debugger: sceglie solo il
# profilo Cargo, che determina ottimizzazioni e simboli disponibili.
set -Eeuo pipefail

if [[ "$(uname -s)" != "Linux" ]]; then
    echo "Questo script va eseguito su Linux." >&2
    exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build"
# Cargo colloca poi il binario in `debug/` o `release/` dentro questa cartella.
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux/desktop}"

# La scelta vuota equivale a Release, così Invio accetta il valore predefinito.
echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE

case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_NAME="Release" ;;
    2) PROFILE_NAME="Debug" ;;
    *) echo "Scelta non valida." >&2; exit 1 ;;
esac

cd "$REPO_DIR"
echo "Avvio Ciao-GUI Linux ($PROFILE_NAME)"
if [[ "$PROFILE_NAME" == "Release" ]]; then
    cargo run --release --package ciao-gui-native --bin ciao-gui-native
else
    cargo run --package ciao-gui-native --bin ciao-gui-native
fi
