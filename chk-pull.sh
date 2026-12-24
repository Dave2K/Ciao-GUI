#!/usr/bin/env bash
# Sincronizza il clone Ciao-GUI con origin/da-sistemare in modalità fast-forward.
set -Eeuo pipefail

clear

readonly EXPECTED_BRANCH="da-sistemare"
readonly EXPECTED_REPOSITORY="Dave2K/Ciao-GUI"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$SCRIPT_DIR" || fail "impossibile raggiungere la directory dello script"

printf '%s\n' "========================================="
printf '%s\n' " CIAO-GUI | CHECK-PULL"
printf '%s\n' "========================================="

# Verifica che lo script sia eseguito dentro il clone Git previsto.
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail "la directory non appartiene a un repository Git"
REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT" || fail "impossibile raggiungere la root Git"

printf '\n%s\n' "=== CONTROLLO REPOSITORY ==="
printf 'Root: %s\n' "$REPO_ROOT"

ORIGIN_URL="$(git remote get-url origin 2>/dev/null)" || fail "remote 'origin' assente"
case "$ORIGIN_URL" in
    "https://github.com/${EXPECTED_REPOSITORY}.git"|"https://github.com/${EXPECTED_REPOSITORY}"|"git@github.com:${EXPECTED_REPOSITORY}.git"|"ssh://git@github.com/${EXPECTED_REPOSITORY}.git")
        printf 'Remote origin: %s\n' "$ORIGIN_URL"
        ;;
    *)
        fail "remote origin inatteso: $ORIGIN_URL"
        ;;
esac

printf '\n%s\n' "=== CONTROLLO BRANCH ==="
CURRENT_BRANCH="$(git branch --show-current)"
printf '%s\n' "$CURRENT_BRANCH"
[[ "$CURRENT_BRANCH" == "$EXPECTED_BRANCH" ]] || fail "branch corrente diverso da '$EXPECTED_BRANCH'"

printf '\n%s\n' "=== CONTROLLO WORKING TREE ==="
STATUS="$(git status --porcelain=v1 --untracked-files=all)"
if [[ -n "$STATUS" ]]; then
    printf '%s\n' "$STATUS"
    fail "working tree non pulita; nessuna modifica locale è stata toccata"
fi
printf '%s\n' "Pulita"

printf '\n%s\n' "=== SINCRONIZZAZIONE ==="
git pull --ff-only origin "$EXPECTED_BRANCH" || fail "pull non riuscito; verificare rete, autenticazione o divergenza dei branch"

printf '\n%s\n' "=== VERIFICA RISULTATO ==="
CURRENT_BRANCH="$(git branch --show-current)"
[[ "$CURRENT_BRANCH" == "$EXPECTED_BRANCH" ]] || fail "il branch è cambiato durante la sincronizzazione"

LOCAL_HEAD="$(git rev-parse HEAD)"
REMOTE_HEAD="$(git rev-parse "origin/$EXPECTED_BRANCH")"
printf 'HEAD locale:  %s\n' "$LOCAL_HEAD"
printf 'HEAD remoto:  %s\n' "$REMOTE_HEAD"
[[ "$LOCAL_HEAD" == "$REMOTE_HEAD" ]] || fail "HEAD locale e origin/$EXPECTED_BRANCH non coincidono"

STATUS="$(git status --porcelain=v1 --untracked-files=all)"
if [[ -n "$STATUS" ]]; then
    printf '%s\n' "$STATUS"
    fail "la working tree non è pulita dopo il pull"
fi

printf '\n%s\n' "=== ULTIMI COMMIT ==="
git log -3 --oneline --decorate

printf '\n%s\n' "CHECK-PULL COMPLETATO"
