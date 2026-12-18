#!/bin/bash
# Configura le credenziali OAuth Google Drive per Ciao-GUI su macOS.
# Non modifica il repository e non mostra il Client Secret nel terminale.

set -Eeuo pipefail

umask 077

APP_DIR="${HOME}/Library/Application Support/com.Dave2K.Ciao-GUI"
CLIENT_ID_FILE="${APP_DIR}/google-drive-client-id"
CLIENT_SECRET_FILE="${APP_DIR}/google-drive-client-secret"
TMP_ID=""
TMP_SECRET=""

cleanup() {
    [[ -z "$TMP_ID" ]] || rm -f "$TMP_ID"
    [[ -z "$TMP_SECRET" ]] || rm -f "$TMP_SECRET"
}
trap cleanup EXIT INT TERM

read_existing() {
    local file="$1"
    if [[ -f "$file" ]]; then
        cat "$file"
    fi
}

mkdir -p "$APP_DIR"
chmod 700 "$APP_DIR"

printf '\nConfigurazione Google Drive per Ciao-GUI\n'
printf 'Cartella: %s\n\n' "$APP_DIR"
printf 'Incolla le credenziali del client OAuth di tipo Desktop app creato in Google Cloud.\n'
printf 'Lascia vuoto un campo per mantenere il valore già salvato.\n'
printf 'Le credenziali non vengono verificate con Google: puoi inserire valori errati per i test.\n\n'

existing_id="$(read_existing "$CLIENT_ID_FILE")"
if [[ -n "$existing_id" ]]; then
    printf 'Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): '
else
    printf 'Client ID: '
fi
IFS= read -r entered_id
client_id="${entered_id:-$existing_id}"

if [[ -z "$client_id" ]]; then
    printf '\nERRORE: il Client ID è obbligatorio. Nessun file è stato modificato.\n' >&2
    exit 1
fi
if [[ "$client_id" =~ [[:space:]] ]]; then
    printf '\nERRORE: il Client ID contiene spazi o caratteri di a-capo. Nessun file è stato modificato.\n' >&2
    exit 1
fi

existing_secret="$(read_existing "$CLIENT_SECRET_FILE")"
if [[ -n "$existing_secret" ]]; then
    printf 'Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): '
else
    printf 'Client Secret: '
fi
IFS= read -r -s entered_secret
printf '\n'
client_secret="${entered_secret:-$existing_secret}"

if [[ -z "$client_secret" ]]; then
    printf '\nERRORE: il Client Secret è obbligatorio. Nessun file è stato modificato.\n' >&2
    exit 1
fi
if [[ "$client_secret" =~ [[:space:]] ]]; then
    printf '\nERRORE: il Client Secret contiene spazi o caratteri di a-capo. Nessun file è stato modificato.\n' >&2
    exit 1
fi

# Prepara entrambi i file temporanei prima di sostituire quelli esistenti.
TMP_ID="$(mktemp "${APP_DIR}/.google-drive-client-id.XXXXXX")"
TMP_SECRET="$(mktemp "${APP_DIR}/.google-drive-client-secret.XXXXXX")"
printf '%s\n' "$client_id" > "$TMP_ID"
printf '%s\n' "$client_secret" > "$TMP_SECRET"
chmod 600 "$TMP_ID" "$TMP_SECRET"

mv -f "$TMP_ID" "$CLIENT_ID_FILE"
TMP_ID=""
mv -f "$TMP_SECRET" "$CLIENT_SECRET_FILE"
TMP_SECRET=""
chmod 600 "$CLIENT_ID_FILE" "$CLIENT_SECRET_FILE"

printf '\nConfigurazione salvata correttamente.\n'
printf 'File creati/aggiornati:\n  %s\n  %s\n' "$CLIENT_ID_FILE" "$CLIENT_SECRET_FILE"
printf 'Permessi: cartella 700, file 600.\n'
printf 'Ora avvia Ciao-GUI e scegli Esporta su Google Drive per completare il consenso nel browser.\n\n'
