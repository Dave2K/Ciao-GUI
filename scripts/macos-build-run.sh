#!/usr/bin/env bash
# Compila e avvia Ciao-GUI per macOS.
# Eseguire da qualsiasi directory: bash scripts/macos-build-run.sh

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/source/macos/Ciao-GUI/target}"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

choose_build_mode() {
    local selected=0 key

    echo "========== MODALITÀ DI COMPILAZIONE =========="
    echo "Usa ↑/↓ per scegliere e Invio per confermare."

    while true; do
        if [ "$selected" -eq 0 ]; then
            printf '\r\033[2K  \033[7m> Debug\033[0m\n'
            printf '\r\033[2K    Release\n'
        else
            printf '\r\033[2K    Debug\n'
            printf '\r\033[2K  \033[7m> Release\033[0m\n'
        fi

        IFS= read -rsn1 key || fail "Impossibile leggere la selezione dal terminale."
        if [[ "$key" == $'\033' ]]; then
            IFS= read -rsn2 key || true
            case "$key" in
                '[A') selected=0 ;;
                '[B') selected=1 ;;
            esac
            printf '\033[2A'
        elif [[ -z "$key" ]]; then
            break
        fi
    done

    if [ "$selected" -eq 0 ]; then
        BUILD_MODE="debug"
    else
        BUILD_MODE="release"
    fi
    printf '\nModalità selezionata: %s\n' "$BUILD_MODE"
}

[ "$(uname -s)" = "Darwin" ] || fail "Questo script deve essere eseguito su macOS."
command -v cargo >/dev/null 2>&1 || fail "Cargo non trovato."
choose_build_mode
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
