#!/usr/bin/env bash
# Compila e avvia Ciao-GUI per macOS.
# Eseguire da qualsiasi directory: bash scripts/macos-build-run.sh

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
BUILD_MODE="${BUILD_MODE:-debug}"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/source/macos/Ciao-GUI/target}"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

[ "$(uname -s)" = "Darwin" ] || fail "Questo script deve essere eseguito su macOS."
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
case "$BUILD_MODE" in debug|release) ;; *) fail "BUILD_MODE deve essere debug oppure release." ;; esac
mkdir -p "$CARGO_TARGET_DIR" || fail "Impossibile creare $CARGO_TARGET_DIR."

export CARGO_TARGET_DIR
echo "========== CIAO-GUI MACOS DESKTOP =========="
echo "Repository: $REPO_DIR"
echo "Modalità:   $BUILD_MODE"
echo "Artefatti:  $CARGO_TARGET_DIR"
cd "$REPO_DIR" || fail "Impossibile accedere al repository."
if [ "$BUILD_MODE" = "release" ]; then
    cargo run --release -p ciao-gui-native
else
    cargo run -p ciao-gui-native
fi
