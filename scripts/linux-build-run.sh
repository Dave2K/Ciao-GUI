#!/usr/bin/env bash
# Compila e avvia Ciao-GUI per Linux desktop.
# Eseguire da qualsiasi directory: bash scripts/linux-build-run.sh

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/source/linux/Ciao-GUI}"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

[ "$(uname -s)" = "Linux" ] || fail "Questo script deve essere eseguito su Linux."
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
mkdir -p "$CARGO_TARGET_DIR" || fail "Impossibile creare $CARGO_TARGET_DIR."

export CARGO_TARGET_DIR
echo "========== CIAO-GUI LINUX DESKTOP =========="
echo "Repository: $REPO_DIR"
echo "Artefatti:  $CARGO_TARGET_DIR"
cd "$REPO_DIR" || fail "Impossibile accedere al repository."
cargo run -p ciao-gui-native
