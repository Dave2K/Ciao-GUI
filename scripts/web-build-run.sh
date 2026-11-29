#!/usr/bin/env bash
# Avvia il server Web in Debug oppure genera i file ottimizzati in Release.
# Eseguire da qualsiasi directory: bash scripts/web-build-run.sh

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"

fail() { printf "\nERRORE: %s\n" "$*" >&2; exit 1; }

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
choose_build_mode
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
command -v trunk >/dev/null 2>&1 || fail "Trunk non trovato. Installarlo con: cargo install trunk."

BUILD_ROOT="$(dirname -- "$REPO_DIR")/$(basename -- "$REPO_DIR")-build"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux}"
WEB_DIST_DIR="$BUILD_ROOT/linux/web-dist"
mkdir -p "$CARGO_TARGET_DIR" "$WEB_DIST_DIR" || fail "Impossibile creare le cartelle di build."
cd "$REPO_DIR/apps/web" || fail "Impossibile accedere ad apps/web."

echo "========== CIAO-GUI WEB =========="
echo "Modalità:  $BUILD_MODE"
echo "Artefatti Cargo: $CARGO_TARGET_DIR"
echo "Output Web:      $WEB_DIST_DIR"
if [ "$BUILD_MODE" = "release" ]; then
    trunk build --release --dist "$WEB_DIST_DIR"
else
    trunk serve --open --dist "$WEB_DIST_DIR"
fi
