#!/usr/bin/env bash
# Esegue Cargo su Linux, registra stdout/stderr e mantiene l'output nel terminale.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
[[ "$(uname -s)" == "Linux" ]] || fail "Questo helper è riservato a Linux."
(($# > 0)) || fail "Specificare il comando Cargo e i relativi argomenti."

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"

PROFILE_DIR="debug"
for arg in "$@"; do
    [[ "$arg" == "--release" ]] && PROFILE_DIR="release"
done

LOG_DIR="${CIAO_GUI_LOG_DIR:-$REPO_DIR/build/linux/native/logs/$PROFILE_DIR}"
LOG_FILE="$LOG_DIR/cargo-build.log"
mkdir -p "$LOG_DIR"

{
    printf '\n[%s] cargo' "$(date --iso-8601=seconds)"
    printf ' %q' "$@"
    printf '\n'
} >> "$LOG_FILE"

set +e
cargo "$@" 2>&1 | tee -a "$LOG_FILE"
PIPE_STATUS=("${PIPESTATUS[@]}")
CARGO_STATUS="${PIPE_STATUS[0]}"
TEE_STATUS="${PIPE_STATUS[1]}"

if (( CARGO_STATUS == 0 && TEE_STATUS == 0 )); then
    printf '[%s] Esito Cargo: OK\n' "$(date --iso-8601=seconds)" | tee -a "$LOG_FILE"
else
    printf '[%s] Esito Cargo: cargo=%s tee=%s\n' "$(date --iso-8601=seconds)" "$CARGO_STATUS" "$TEE_STATUS" | tee -a "$LOG_FILE"
fi

if (( CARGO_STATUS != 0 )); then
    exit "$CARGO_STATUS"
fi
exit "$TEE_STATUS"
