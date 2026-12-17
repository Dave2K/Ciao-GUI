#!/usr/bin/env bash
# Compila e avvia l'app nativa desktop su macOS.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
[[ "$(uname -s)" == "Darwin" ]] || fail "Questo script va eseguito su macOS."
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/Ciao-GUI-build"
CARGO_TARGET_DIR="$BUILD_ROOT/macos/native/cargo"
[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory build assente. Esegui prima: bash scripts/setup-build.sh"
[[ -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.lock non trovato."

export CARGO_TARGET_DIR
echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE
case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_ARGS=(--release); PROFILE_NAME="Release" ;;
    2) PROFILE_ARGS=(); PROFILE_NAME="Debug" ;;
    *) fail "Scelta non valida." ;;
esac

cd "$REPO_DIR"
echo "Avvio Ciao-GUI macOS ($PROFILE_NAME)"
if [[ "$PROFILE_NAME" == "Release" ]]; then
    cargo run --locked --release --package ciao-gui-native --bin ciao-gui
else
    cargo run --locked --package ciao-gui-native --bin ciao-gui
fi
