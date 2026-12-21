#!/usr/bin/env bash
# Rimuove esclusivamente i metadati AppleDouble/Finder dal repository.
set -Eeuo pipefail
# Cronometra l'intero script, anche in caso di errore.
SECONDS=0
report_startup_duration() {
  local status=$?
  printf '[CIAO-GUI STARTUP] Durata [Pulizia metadati macOS]: %d s (exit %d)\n' "$SECONDS" "$status"
}
trap report_startup_duration EXIT

printf '\n=========================================\n'
printf ' CIAO-GUI WORKSPACE STARTUP | STEP 1/2\n'
printf ' VS CODE folderOpen -> cleanup script\n'
printf '=========================================\n'

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(git -C "$SCRIPT_DIR/../.." rev-parse --show-toplevel 2>/dev/null)" || {
  printf 'ERRORE: repository Git non trovato.\n' >&2
  exit 1
}
REPO_DIR="$(cd -- "$REPO_DIR" && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || {
  printf 'ERRORE: root repository inattesa: %s\n' "$REPO_DIR" >&2
  exit 1
}

removed=0
while IFS= read -r -d '' file; do
  rm -- "$file"
  printf 'Rimosso: %s\n' "${file#"$REPO_DIR"/}"
  ((removed += 1))
done < <(
  find "$REPO_DIR" -path "$REPO_DIR/.git" -prune -o \
    -type f \( -name '._*' -o -name '.DS_Store' \) -print0
)

printf 'Pulizia metadati macOS completata: %d file rimossi.\n' "$removed"
printf '[CIAO-GUI STARTUP] STEP 1/2 COMPLETATO\n'
