#!/usr/bin/env bash
# Collaudo isolato del backend Google Drive Web e dell'helper OAuth su Kubuntu.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$ROOT"

fail() { printf 'FAIL: %s\n' "$*" >&2; exit 1; }
pass() { printf 'PASS: %s\n' "$*"; }

[[ "$(git branch --show-current)" == "da-sistemare" ]] || fail "eseguire sul branch da-sistemare"
command -v cargo >/dev/null 2>&1 || fail "cargo non disponibile"
command -v bash >/dev/null 2>&1 || fail "bash non disponibile"
command -v python3 >/dev/null 2>&1 || fail "python3 non disponibile"
command -v stat >/dev/null 2>&1 || fail "stat non disponibile"

export CARGO_TARGET_DIR="$ROOT/build/linux/web/cargo"

echo "===== 1/3 TEST BACKEND GOOGLE DRIVE WEB ====="
cargo test --locked --package ciao-gui-web-server
pass "test unitari backend: HTTP health, CORS, origine non autorizzata, anti-CSRF, limite body, endpoint e selezione backup"

echo
echo "===== 2/3 HELPER OAUTH IN AMBIENTE ISOLATO ====="
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
mkdir -p "$TMP/home"
export HOME="$TMP/home"
export XDG_CONFIG_HOME="$TMP/xdg"

HELPER="$ROOT/scripts/configure-google-drive-web-linux.sh"
bash -n "$HELPER" || fail "sintassi helper OAuth non valida"

TEST_ID="test-client-id.apps.googleusercontent.com"
TEST_SECRET="test-secret-not-a-real-credential"
printf '%s\n%s\n' "$TEST_ID" "$TEST_SECRET" | bash "$HELPER" >"$TMP/configure-first.out"
APP_DIR="$XDG_CONFIG_HOME/ciao-gui"
ID_FILE="$APP_DIR/google-drive-web-client-id"
SECRET_FILE="$APP_DIR/google-drive-web-client-secret"

[[ -f "$ID_FILE" && -f "$SECRET_FILE" ]] || fail "helper non ha creato entrambi i file"
[[ "$(cat "$ID_FILE")" == "$TEST_ID" ]] || fail "Client ID salvato in modo errato"
[[ "$(cat "$SECRET_FILE")" == "$TEST_SECRET" ]] || fail "Client Secret salvato in modo errato"
[[ "$(stat -c '%a' "$APP_DIR")" == "700" ]] || fail "permessi directory diversi da 700"
[[ "$(stat -c '%a' "$ID_FILE")" == "600" ]] || fail "permessi Client ID diversi da 600"
[[ "$(stat -c '%a' "$SECRET_FILE")" == "600" ]] || fail "permessi Client Secret diversi da 600"
! grep -Fq "$TEST_SECRET" "$TMP/configure-first.out" || fail "Client Secret esposto nell'output"
pass "creazione credenziali fittizie, permessi 700/600 e Secret non esposto"

printf '\n\n' | bash "$HELPER" >"$TMP/configure-keep.out"
[[ "$(cat "$ID_FILE")" == "$TEST_ID" ]] || fail "Invio non ha mantenuto il Client ID"
[[ "$(cat "$SECRET_FILE")" == "$TEST_SECRET" ]] || fail "Invio non ha mantenuto il Client Secret"
! grep -Fq "$TEST_SECRET" "$TMP/configure-keep.out" || fail "Client Secret esposto nell'output di mantenimento"
pass "mantenimento delle credenziali esistenti con Invio"

if printf 'invalid-client-id\n' | bash "$HELPER" >"$TMP/configure-invalid.out" 2>&1; then
    fail "helper ha accettato un Client ID non valido"
fi
[[ "$(cat "$ID_FILE")" == "$TEST_ID" ]] || fail "input non valido ha alterato il Client ID esistente"
[[ "$(cat "$SECRET_FILE")" == "$TEST_SECRET" ]] || fail "input non valido ha alterato il Client Secret esistente"
pass "rifiuto input non valido senza alterare le credenziali esistenti"

[[ -z "$(find "$APP_DIR" -maxdepth 1 -type f -name '.*.??????' -print -quit)" ]] || fail "file temporanei residui nell'area credenziali"
pass "nessun file temporaneo residuo"

echo
echo "===== 3/3 CONTROLLO STATICO DEL CONTRATTO BACKEND ====="
python3 - "$ROOT" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
source = (root / "sources/apps/web-server/src/main.rs").read_text()
checks = {
    "backend in ascolto soltanto su loopback": 'const LISTEN_ADDRESS: &str = "127.0.0.1:8081";' in source,
    "endpoint health presente": 'method == "GET" && path == "/api/health"' in source,
    "endpoint configurazione presente": '("GET", "/api/config")' in source,
    "endpoint stato Drive presente": '("GET", "/api/drive/status")' in source,
    "endpoint import/export presenti": '("POST", "/api/drive/export")' in source and '("POST", "/api/drive/import")' in source,
    "Client Secret letto solo dal backend": 'fn read_client_secret()' in source and "CIAO_GUI_GOOGLE_WEB_CLIENT_SECRET" in source,
    "refresh token conservato tramite keyring": "fn save_refresh_token(" in source and ".set_password(token)" in source,
}
for label, ok in checks.items():
    print(("PASS" if ok else "FAIL") + ": " + label)
if not all(checks.values()):
    raise SystemExit(1)
PY
pass "contratto statico backend"

echo
echo "LIMITI: nessuna chiamata OAuth reale, nessun accesso al Google Drive dell'utente e nessun trasferimento remoto."
echo "ESITO: test backend, helper OAuth isolato e controlli statici completati."
