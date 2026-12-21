#!/usr/bin/env bash
# Esegue uno script del progetto con Bash >= 4 installato tramite Homebrew.
# Questo wrapper resta compatibile con il Bash 3.2 incluso in macOS.
set -e

if ! command -v brew >/dev/null 2>&1; then
  echo "Homebrew non trovato. Eseguire prima la task 30 UPDATE - Aggiorna ambiente." >&2
  exit 1
fi

BASH_PREFIX="$(brew --prefix bash 2>/dev/null || true)"
BASH_BIN="$BASH_PREFIX/bin/bash"
if [ ! -x "$BASH_BIN" ]; then
  echo "Bash Homebrew non installato. Eseguire la task 30 UPDATE - Aggiorna ambiente." >&2
  exit 1
fi

BASH_MAJOR="$("$BASH_BIN" -c 'printf "%s" "${BASH_VERSINFO[0]}"')"
case "$BASH_MAJOR" in
  ''|*[!0-9]*) echo "Impossibile verificare la versione di Bash: $BASH_BIN" >&2; exit 1 ;;
  *) [ "$BASH_MAJOR" -ge 4 ] || { echo "Bash >= 4 richiesto; rilevato major $BASH_MAJOR" >&2; exit 1; } ;;
esac

exec "$BASH_BIN" "$@"
