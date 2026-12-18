#!/usr/bin/env bash
# Configura il Client ID OAuth Google Drive di tipo Web per Ciao-GUI.
# Il Client ID è pubblico: non viene richiesto né salvato alcun Client Secret.

set -Eeuo pipefail
umask 077

fail() {
    printf 'ERRORE: %s\n' "$*" >&2
    exit 1
}

[[ "$(uname -s)" == "Linux" ]] || fail "Questo script va eseguito su Linux."
[[ -n "${HOME:-}" ]] || fail "La variabile HOME non è disponibile."

# Usa lo stesso percorso XDG impiegato dalla configurazione Google Drive Linux.
if [[ -n "${XDG_CONFIG_HOME:-}" && "$XDG_CONFIG_HOME" == /* ]]; then
    CONFIG_HOME="$XDG_CONFIG_HOME"
else
    CONFIG_HOME="$HOME/.config"
fi

APP_DIR="$CONFIG_HOME/ciao-gui"
CLIENT_ID_FILE="$APP_DIR/google-drive-web-client-id"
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
printf '\nConfigurazione Google Drive Web per Ciao-GUI (Linux)\n'
printf 'File: %s\n\n' "$CLIENT_ID_FILE"
printf 'Inserisci il Client ID del client OAuth di tipo Applicazione web creato in Google Cloud.\n'
printf 'Non usare il Client ID Desktop o iOS. Il Client Secret non è richiesto.\n'
printf 'Invio senza digitare un valore mantiene il Client ID già salvato.\n\n'

if [[ -n "$existing_id" ]]; then
    printf 'Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): '
else
    printf 'Client ID OAuth Web: '
fi
IFS= read -r entered_id
client_id="${entered_id:-$existing_id}"

[[ -n "$client_id" ]] || fail "Il Client ID è obbligatorio. Il file esistente non è stato modificato."
[[ ! "$client_id" =~ [[:space:]] ]] || fail "Il Client ID contiene spazi o caratteri di a-capo."
[[ "$client_id" == *.apps.googleusercontent.com ]] || fail "Il valore non ha il suffisso previsto per un Client ID Google."

# Scrive in un temporaneo nella stessa directory e sostituisce il file atomicamente.
TMP_FILE="$(mktemp "$APP_DIR/.google-drive-web-client-id.XXXXXX")"
printf '%s\n' "$client_id" > "$TMP_FILE"
chmod 600 "$TMP_FILE"
mv -f -- "$TMP_FILE" "$CLIENT_ID_FILE"
TMP_FILE=""
chmod 600 "$CLIENT_ID_FILE"

printf '\nClient ID OAuth Web salvato correttamente.\n'
printf 'Percorso: %s\n' "$CLIENT_ID_FILE"
printf 'Permessi: cartella 700, file 600.\n'
printf 'È stato salvato soltanto il Client ID; nessun Client Secret o token è stato richiesto.\n'
printf 'Questa configurazione prepara il valore per la futura integrazione OAuth Web: i pulsanti Google Drive Web non sono ancora implementati.\n\n'
