#!/usr/bin/env bash
# Configura le credenziali OAuth Google Drive Web per il backend locale Ciao-GUI.
# Il Client Secret resta sul server Kubuntu e non viene inserito nel repository
# né inviato al frontend WebAssembly.

set -Eeuo pipefail
umask 077

fail() {
    printf 'ERRORE: %s\n' "$*" >&2
    exit 1
}

[[ "$(uname -s)" == "Linux" ]] || fail "Questo script va eseguito su Linux."
[[ -n "\${HOME:-}" ]] || fail "La variabile HOME non è disponibile."

if [[ -n "\${XDG_CONFIG_HOME:-}" && "$XDG_CONFIG_HOME" == /* ]]; then
    CONFIG_HOME="$XDG_CONFIG_HOME"
else
    CONFIG_HOME="$HOME/.config"
fi

APP_DIR="$CONFIG_HOME/ciao-gui"
CLIENT_ID_FILE="$APP_DIR/google-drive-web-client-id"
CLIENT_SECRET_FILE="$APP_DIR/google-drive-web-client-secret"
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

existing_id="$(read_existing "$CLIENT_ID_FILE")"
printf '\nConfigurazione Google Drive Web per Ciao-GUI (Linux)\n'
printf 'Cartella privata: %s\n\n' "$APP_DIR"
printf 'Inserisci il Client ID e il Client Secret del client OAuth di tipo Applicazione web.\n'
printf 'Il Client Secret viene richiesto senza mostrarlo e resta soltanto su Kubuntu.\n'
printf 'Invio senza digitare un valore mantiene il dato già salvato.\n\n'

if [[ -n "$existing_id" ]]; then
    printf 'Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): '
else
    printf 'Client ID OAuth Web: '
fi
IFS= read -r entered_id
client_id="\${entered_id:-$existing_id}"

[[ -n "$client_id" ]] || fail "Il Client ID è obbligatorio. Nessun file è stato modificato."
[[ ! "$client_id" =~ [[:space:]] ]] || fail "Il Client ID contiene spazi o caratteri di a-capo."
[[ "$client_id" == *.apps.googleusercontent.com ]] || fail "Il valore non ha il suffisso previsto per un Client ID Google."

existing_secret="$(read_existing "$CLIENT_SECRET_FILE")"
if [[ -n "$existing_secret" ]]; then
    printf 'Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): '
else
    printf 'Client Secret OAuth Web: '
fi
IFS= read -r -s entered_secret
printf '\n'
client_secret="\${entered_secret:-$existing_secret}"

[[ -n "$client_secret" ]] || fail "Il Client Secret è obbligatorio. Nessun file è stato modificato."
[[ ! "$client_secret" =~ [[:space:]] ]] || fail "Il Client Secret contiene spazi o caratteri di a-capo."

TMP_ID="$(mktemp "$APP_DIR/.google-drive-web-client-id.XXXXXX")"
TMP_SECRET="$(mktemp "$APP_DIR/.google-drive-web-client-secret.XXXXXX")"
printf '%s\n' "$client_id" > "$TMP_ID"
printf '%s\n' "$client_secret" > "$TMP_SECRET"
chmod 600 "$TMP_ID" "$TMP_SECRET"

mv -f -- "$TMP_ID" "$CLIENT_ID_FILE"
TMP_ID=""
mv -f -- "$TMP_SECRET" "$CLIENT_SECRET_FILE"
TMP_SECRET=""
chmod 600 "$CLIENT_ID_FILE" "$CLIENT_SECRET_FILE"

printf '\nCredenziali OAuth Web salvate correttamente.\n'
printf 'Client ID:     %s\n' "$CLIENT_ID_FILE"
printf 'Client Secret: %s\n' "$CLIENT_SECRET_FILE"
printf 'Permessi: cartella 700, entrambi i file 600.\n'
printf 'Il Client Secret non è stato mostrato né aggiunto al repository.\n'
printf 'Riavvia scripts/webOS-run.sh per avviare anche il backend Google Drive locale.\n\n'
