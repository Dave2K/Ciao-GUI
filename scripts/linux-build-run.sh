#!/usr/bin/env bash
# Compila e avvia Ciao-GUI per Linux desktop.
# Eseguire da qualsiasi directory: bash scripts/linux-build-run.sh

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/$(basename -- "$REPO_DIR")-build"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux}"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

choose_build_mode() {
    echo "========== MODALITÀ DI COMPILAZIONE =========="
    echo "  1) Debug"
    echo "  2) Release"
    printf "Scelta [1-2]: "
    read -r answer
    case "$answer" in
        1) BUILD_MODE="debug" ;;
        2) BUILD_MODE="release" ;;
        *) fail "Scelta non valida." ;;
    esac
    printf 'Modalità selezionata: %s\n' "$BUILD_MODE"
}
[ "$(uname -s)" = "Linux" ] || fail "Questo script deve essere eseguito su Linux."
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
choose_build_mode
mkdir -p "$CARGO_TARGET_DIR" || fail "Impossibile creare $CARGO_TARGET_DIR."

export CARGO_TARGET_DIR
echo "========== CIAO-GUI LINUX DESKTOP =========="
echo "Repository: $REPO_DIR"
echo "Modalità:   $BUILD_MODE"
echo "Artefatti:  $CARGO_TARGET_DIR"
cd "$REPO_DIR" || fail "Impossibile accedere al repository."
if [ "$BUILD_MODE" = "release" ]; then
    cargo run --release -p ciao-gui-native
else
    cargo run -p ciao-gui-native
fi
