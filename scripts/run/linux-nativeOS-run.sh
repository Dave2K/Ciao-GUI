#!/usr/bin/env bash
# Seleziona il profilo Native Linux e avvia Ciao-GUI.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
cd "$REPO_DIR"

if (($# > 1)); then
    fail "Uso: $0 [debug|release]"
fi

PROFILE="${1:-}"
if [[ -z "$PROFILE" ]]; then
    printf 'Profilo Native Linux da avviare:\n'
    printf '  1) Debug\n'
    printf '  2) Release\n'
    read -r -p 'Scelta [1-2]: ' choice
    case "$choice" in
        1|debug|Debug|DEBUG) PROFILE="debug" ;;
        2|release|Release|RELEASE) PROFILE="release" ;;
        *) fail "Scelta non valida: $choice" ;;
    esac
fi

case "$PROFILE" in
    debug|Debug|DEBUG)
        PROFILE="debug"
        CARGO_ARGS=(run --locked --package ciao-gui-native --bin ciao-gui)
        ;;
    release|Release|RELEASE)
        PROFILE="release"
        CARGO_ARGS=(run --locked --release --package ciao-gui-native --bin ciao-gui)
        ;;
    *) fail "Profilo non valido: $PROFILE (usare debug oppure release)." ;;
esac

export CARGO_TARGET_DIR="$REPO_DIR/build/linux/native/cargo"
export CIAO_GUI_LOG_DIR="$REPO_DIR/build/linux/native/logs/$PROFILE"
exec bash scripts/build/linux-native-cargo.sh "${CARGO_ARGS[@]}"
