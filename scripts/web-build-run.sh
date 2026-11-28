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
    printf "Modalità selezionata: %s\\n" "$BUILD_MODE"
}
choose_build_mode
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
command -v trunk >/dev/null 2>&1 || fail "Trunk non trovato. Installarlo con: cargo install trunk."

export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/source/linux/Ciao-GUI}"
mkdir -p "$CARGO_TARGET_DIR" || fail "Impossibile creare $CARGO_TARGET_DIR."
cd "$REPO_DIR/apps/web" || fail "Impossibile accedere ad apps/web."

echo "========== CIAO-GUI WEB =========="
echo "Modalità:  $BUILD_MODE"
echo "Artefatti: $CARGO_TARGET_DIR"
if [ "$BUILD_MODE" = "release" ]; then
    trunk build --release
else
    trunk serve --open
fi
