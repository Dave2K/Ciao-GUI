#!/usr/bin/env bash
# Configura il Client ID OAuth Google Drive di tipo iOS usato dalla build iOS.
# Il Client ID è un identificativo pubblico: non richiede un Client Secret.

set -Eeuo pipefail
umask 077

fail() {
    printf 'ERRORE: %s\n' "$*" >&2
    exit 1
}

[[ "$(uname -s)" == "Darwin" ]] || fail "Questo script va eseguito su macOS."

APP_DIR="$HOME/Library/Application Support/com.Dave2K.Ciao-GUI"
CLIENT_ID_FILE="$APP_DIR/google-drive-ios-client-id"
TMP_FILE=""

cleanup() {
    [[ -z "$TMP_FILE" ]] || rm -f -- "$TMP_FILE"
}
trap cleanup EXIT INT TERM

read_existing() {
    if [[ -f "$CLIENT_ID_FILE" ]]; then
        tr -d '\r\n' < "$CLIENT_ID_FILE"
    fi
}

mkdir -p "$APP_DIR" || fail "Impossibile creare la cartella di configurazione."
chmod 700 "$APP_DIR"

existing_id="$(read_existing)"
printf '\nConfigurazione Google Drive per iOS — Ciao-GUI\n'
printf 'File: %s\n\n' "$CLIENT_ID_FILE"
printf 'Inserisci il Client ID del client OAuth di tipo iOS creato in Google Cloud.\n'
printf 'Non usare il Client ID Desktop. Il Client Secret non è richiesto.\n\n'

if [[ -n "$existing_id" ]]; then
    printf 'Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): '
else
    printf 'Client ID OAuth iOS: '
fi
IFS= read -r entered_id
client_id="${entered_id:-$existing_id}"

[[ -n "$client_id" ]] || fail "Il Client ID è obbligatorio. Il file esistente non è stato modificato."
[[ "$client_id" != *[[:space:]]* ]] || fail "Il Client ID contiene spazi o caratteri di a-capo."
[[ "$client_id" == *.apps.googleusercontent.com ]] || fail "Il valore non ha il suffisso previsto per un Client ID Google."

# Scrive prima un file temporaneo nella stessa directory e poi lo sostituisce
# atomicamente: un'interruzione non lascia un file di configurazione parziale.
TMP_FILE="$(mktemp "$APP_DIR/.google-drive-ios-client-id.XXXXXX")"
printf '%s\n' "$client_id" > "$TMP_FILE"
chmod 600 "$TMP_FILE"
mv -f -- "$TMP_FILE" "$CLIENT_ID_FILE"
TMP_FILE=""
chmod 600 "$CLIENT_ID_FILE"

printf '\nClient ID OAuth iOS salvato correttamente.\n'
printf 'Percorso: %s\n' "$CLIENT_ID_FILE"
printf 'Permessi: cartella 700, file 600.\n'
printf 'Il Client ID resta sul Mac come input di build; non viene aggiunto al repository.\n'
printf 'Per compilare e installare l’app, esegui: bash scripts/run/run-iOS.sh\n\n'
