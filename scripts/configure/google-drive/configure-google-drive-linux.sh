#!/usr/bin/env bash
# Configura le credenziali OAuth Google Drive Desktop per Ciao-GUI su Linux.
# Non avvia l'app, non contatta Google e non modifica il portachiavi.

set -Eeuo pipefail
umask 077

fail() {
    printf 'ERRORE: %s\n' "$*" >&2
    exit 1
}

[[ "$(uname -s)" == "Linux" ]] || fail "Questo script va eseguito su Linux."
[[ -n "${HOME:-}" ]] || fail "La variabile HOME non è disponibile."

# ProjectDirs rispetta XDG_CONFIG_HOME quando è assoluto; altrimenti usa ~/.config.
if [[ -n "${XDG_CONFIG_HOME:-}" && "$XDG_CONFIG_HOME" == /* ]]; then
    CONFIG_HOME="$XDG_CONFIG_HOME"
else
    CONFIG_HOME="$HOME/.config"
fi

APP_DIR="$CONFIG_HOME/ciao-gui"
CLIENT_ID_FILE="$APP_DIR/google-drive-client-id"
CLIENT_SECRET_FILE="$APP_DIR/google-drive-client-secret"
TMP_ID=""
TMP_SECRET=""

cleanup() {
    [[ -z "$TMP_ID" ]] || rm -f -- "$TMP_ID"
    [[ -z "$TMP_SECRET" ]] || rm -f -- "$TMP_SECRET"
}
trap cleanup EXIT INT TERM

read_existing() {
    local file="$1"
    if [[ -f "$file" ]]; then
        tr -d '\r\n' < "$file"
    fi
}

mkdir -p "$APP_DIR" || fail "Impossibile creare la cartella di configurazione."
chmod 700 "$APP_DIR"

printf '\nConfigurazione Google Drive per Ciao-GUI (Linux)\n'
printf 'Cartella: %s\n\n' "$APP_DIR"
printf 'Inserisci le credenziali del client OAuth di tipo Desktop app.\n'
printf 'Un valore nuovo sostituisce quello esistente; Invio mantiene quello attuale.\n'
printf 'I valori non vengono verificati con Google: sono ammessi anche valori errati per i test.\n\n'

existing_id="$(read_existing "$CLIENT_ID_FILE")"
if [[ -n "$existing_id" ]]; then
    printf 'Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): '
else
    printf 'Client ID: '
fi
IFS= read -r entered_id
client_id="${entered_id:-$existing_id}"

[[ -n "$client_id" ]] || fail "Il Client ID è obbligatorio. Nessun file è stato modificato."
[[ ! "$client_id" =~ [[:space:]] ]] || fail "Il Client ID contiene spazi o caratteri di a-capo. Nessun file è stato modificato."

existing_secret="$(read_existing "$CLIENT_SECRET_FILE")"
if [[ -n "$existing_secret" ]]; then
    printf 'Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): '
else
    printf 'Client Secret: '
fi
IFS= read -r -s entered_secret
printf '\n'
client_secret="${entered_secret:-$existing_secret}"

[[ -n "$client_secret" ]] || fail "Il Client Secret è obbligatorio. Nessun file è stato modificato."
[[ ! "$client_secret" =~ [[:space:]] ]] || fail "Il Client Secret contiene spazi o caratteri di a-capo. Nessun file è stato modificato."

# Prepara entrambi i file temporanei prima di sostituire quelli esistenti.
TMP_ID="$(mktemp "$APP_DIR/.google-drive-client-id.XXXXXX")"
TMP_SECRET="$(mktemp "$APP_DIR/.google-drive-client-secret.XXXXXX")"
printf '%s\n' "$client_id" > "$TMP_ID"
printf '%s\n' "$client_secret" > "$TMP_SECRET"
chmod 600 "$TMP_ID" "$TMP_SECRET"

mv -f -- "$TMP_ID" "$CLIENT_ID_FILE"
TMP_ID=""
mv -f -- "$TMP_SECRET" "$CLIENT_SECRET_FILE"
TMP_SECRET=""
chmod 600 "$CLIENT_ID_FILE" "$CLIENT_SECRET_FILE"

printf '\nConfigurazione Desktop salvata correttamente.\n'
printf 'File creati/aggiornati:\n  %s\n  %s\n' "$CLIENT_ID_FILE" "$CLIENT_SECRET_FILE"
printf 'Permessi: cartella 700, file 600.\n'
printf 'I valori sono stati salvati localmente senza contattare Google.\n'
printf 'Il portachiavi e il refresh token esistente non sono stati modificati.\n'
printf 'Ora avvia Ciao-GUI e scegli Esporta su Google Drive per eseguire il test OAuth.\n\n'
