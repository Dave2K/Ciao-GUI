#!/usr/bin/env bash
# Verifica il clone Ciao-GUI e sincronizza il branch richiesto in fast-forward.
set -Eeuo pipefail

clear

readonly DEFAULT_BRANCH="da-sistemare"
readonly EXPECTED_REPOSITORY="Dave2K/Ciao-GUI"

fail() {
    printf '\nERRORE: %s\n' "$*" >&2
    exit 1
}

usage() {
    cat <<'USAGE'
Uso: ./scripts/chk-pull.sh [-b BRANCH|--branch BRANCH] [-h|--help]

Senza -b/--branch sincronizza il branch da-sistemare.
Con -b/--branch passa al branch remoto richiesto e lo sincronizza.
USAGE
}

BRANCH="$DEFAULT_BRANCH"
while (($#)); do
    case "$1" in
        -b|--branch)
            (($# >= 2)) || fail "parametro mancante dopo $1"
            [[ -n "$2" ]] || fail "nome branch vuoto"
            BRANCH="$2"
            shift 2
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            fail "opzione o argomento non riconosciuto: $1"
            ;;
    esac
done

git check-ref-format --branch "$BRANCH" >/dev/null 2>&1 || fail "nome branch non valido: $BRANCH"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd "$SCRIPT_DIR" || fail "impossibile raggiungere la directory dello script"

printf '%s\n' "========================================="
printf '%s\n' " CIAO-GUI | CHECK-PULL"
printf '%s\n' "========================================="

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

printf '\n%s\n' "=== BRANCH RICHIESTO ==="
printf 'Branch: %s\n' "$BRANCH"

printf '\n%s\n' "=== CONTROLLO WORKING TREE ==="
STATUS="$(git status --porcelain=v1 --untracked-files=all)"
if [[ -n "$STATUS" ]]; then
    printf '%s\n' "$STATUS"
    fail "working tree non pulita; nessun fetch o cambio branch eseguito"
fi
printf '%s\n' "Pulita"

printf '\n%s\n' "=== FETCH ==="
git fetch origin || fail "fetch non riuscito; verificare rete o autenticazione"

REMOTE_REF="refs/remotes/origin/$BRANCH"
git show-ref --verify --quiet "$REMOTE_REF" || fail "branch origin/$BRANCH inesistente"

printf '\n%s\n' "=== CAMBIO BRANCH ==="
if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
    git switch "$BRANCH" || fail "impossibile passare al branch locale '$BRANCH'"
else
    git switch --track --create "$BRANCH" "origin/$BRANCH" || fail "impossibile creare il branch locale '$BRANCH' da origin/$BRANCH"
fi

git branch --set-upstream-to="origin/$BRANCH" "$BRANCH" >/dev/null || fail "impossibile impostare origin/$BRANCH come upstream"

printf '\n%s\n' "=== PULL FAST-FORWARD ==="
git pull --ff-only origin "$BRANCH" || fail "pull non riuscito; possibile divergenza del branch o errore di rete"

printf '\n%s\n' "=== VERIFICA RISULTATO ==="
CURRENT_BRANCH="$(git branch --show-current)"
[[ "$CURRENT_BRANCH" == "$BRANCH" ]] || fail "branch corrente inatteso: $CURRENT_BRANCH"

LOCAL_HEAD="$(git rev-parse HEAD)"
REMOTE_HEAD="$(git rev-parse "$REMOTE_REF")"
printf 'Branch:       %s\n' "$CURRENT_BRANCH"
printf 'HEAD locale:  %s\n' "$LOCAL_HEAD"
printf 'HEAD remoto:  %s\n' "$REMOTE_HEAD"
[[ "$LOCAL_HEAD" == "$REMOTE_HEAD" ]] || fail "HEAD locale e origin/$BRANCH non coincidono"

STATUS="$(git status --porcelain=v1 --untracked-files=all)"
if [[ -n "$STATUS" ]]; then
    printf '%s\n' "$STATUS"
    fail "working tree non pulita dopo il pull"
fi

printf '\n%s\n' "=== ULTIMI COMMIT ==="
git log -3 --oneline --decorate

printf '\nCHECK-PULL COMPLETATO\n'
