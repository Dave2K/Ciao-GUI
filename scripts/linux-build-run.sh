#!/usr/bin/env bash
# Compila la Release Linux desktop e avvia l'applicazione.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux/desktop}"

if ! command -v cargo >/dev/null 2>&1; then
    echo "ERRORE: Cargo non è installato o non è presente nel PATH." >&2
    exit 1
fi

cd "$REPO_DIR"

echo "==> Compilazione Release Linux desktop"
echo "Repository: $REPO_DIR"
echo "Directory build: $CARGO_TARGET_DIR"

cargo build --release --package ciao-gui-native --bin ciao-gui-native

APP="$CARGO_TARGET_DIR/release/ciao-gui-native"
if [[ ! -x "$APP" ]]; then
    echo "ERRORE: eseguibile Release non trovato: $APP" >&2
    exit 1
fi

echo "==> Avvio Ciao-GUI"
exec "$APP"
