#!/usr/bin/env bash
# Avvia VS Code con CARGO_TARGET_DIR corretto per rust-analyzer e per l'host corrente.
set -Eeuo pipefail

fail() { printf 'ERRORE: %s\n' "$*" >&2; exit 1; }

case "$(uname -s)" in
    Linux) HOST_OS="linux" ;;
    Darwin) HOST_OS="macos" ;;
    *) fail "Sistema non supportato: $(uname -s)." ;;
esac

command -v git >/dev/null 2>&1 || fail "Git non è installato o non è nel PATH."
command -v pgrep >/dev/null 2>&1 || fail "Il comando pgrep non è disponibile: impossibile verificare che VS Code sia chiuso."
command -v code >/dev/null 2>&1 || fail "CLI 'code' non trovata nel PATH. Abilitare il comando CLI di Visual Studio Code e riprovare."

# VS Code eredita l'ambiente dalla prima istanza: non riutilizzare un processo già aperto.
if pgrep -x code >/dev/null 2>&1 || pgrep -x Code >/dev/null 2>&1; then
    fail "VS Code è già in esecuzione. Chiudere tutte le finestre e i processi VS Code, quindi rilanciare questo script."
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(git -C "$SCRIPT_DIR/.." rev-parse --show-toplevel 2>/dev/null)" || fail "La cartella dello script non appartiene a un repository Git."
REPO_DIR="$(cd -- "$REPO_DIR" && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "La root del repository deve chiamarsi Ciao-GUI: $REPO_DIR"

BUILD_ROOT="$REPO_DIR/build"
CARGO_ROOT="$BUILD_ROOT/target"
[[ -d "$CARGO_ROOT" ]] || fail "Directory Cargo Native non trovata: $CARGO_ROOT. Eseguire prima scripts/setup-build.sh."
[[ -d "$CARGO_ROOT/rust-analyzer" ]] || fail "Directory rust-analyzer non trovata: $CARGO_ROOT/rust-analyzer. Eseguire prima scripts/setup-build.sh."

export CARGO_TARGET_DIR="$CARGO_ROOT"
if [[ "$HOST_OS" == "linux" ]]; then
    WORKSPACE_FILE="$REPO_DIR/Ciao-GUI.Kubuntu.code-workspace"
else
    WORKSPACE_FILE="$REPO_DIR/Ciao-GUI.macOS.code-workspace"
fi
[[ -f "$WORKSPACE_FILE" ]] || fail "Workspace VS Code non trovato: $WORKSPACE_FILE"
printf 'Avvio VS Code per %s\n' "$HOST_OS"
printf 'Workspace=%s\n' "$WORKSPACE_FILE"
printf 'CARGO_TARGET_DIR=%s\n' "$CARGO_TARGET_DIR"
exec code --new-window "$WORKSPACE_FILE"
