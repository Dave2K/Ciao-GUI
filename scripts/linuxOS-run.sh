#!/usr/bin/env bash
# Seleziona Debug o Release e avvia l'app Native Linux usando l'helper Cargo del progetto.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
[[ "$(uname -s)" == "Linux" ]] || fail "Questo script è riservato a Kubuntu/Linux."

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
[[ -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.lock non trovato."

printf 'Profilo Native Linux da avviare:\n'
printf '  1) Release (predefinito)\n'
printf '  2) Debug\n'
read -r -p "Seleziona [1/2]: " choice

case "${choice:-1}" in
    1)
        profile="release"
        profile_args=(--release)
        ;;
    2)
        profile="debug"
        profile_args=()
        ;;
    *)
        fail "Scelta non valida: $choice"
        ;;
esac

export CARGO_TARGET_DIR="$REPO_DIR/build/linux/native/cargo"
export CIAO_GUI_LOG_DIR="$REPO_DIR/build/linux/native/logs/$profile"

cd "$REPO_DIR"
printf 'Avvio Native Linux in profilo %s\n' "$profile"
exec bash scripts/build/linux-native-cargo.sh run --locked "${profile_args[@]}" --package ciao-gui-native --bin ciao-gui
