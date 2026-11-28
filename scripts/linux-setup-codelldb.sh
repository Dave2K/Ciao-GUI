#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

if [[ ! -r /etc/os-release ]]; then
    echo "Errore: impossibile identificare la distribuzione Linux." >&2
    exit 1
fi
# shellcheck disable=SC1091
source /etc/os-release
if [[ "${ID:-}" != "ubuntu" || "${VERSION_CODENAME:-}" != "resolute" ]]; then
    echo "Errore: questo setup è predisposto per Ubuntu/Kubuntu 26.04 (resolute)." >&2
    echo "Sistema rilevato: ${PRETTY_NAME:-sconosciuto} (${VERSION_CODENAME:-codename assente})." >&2
    exit 1
fi

case "$(dpkg --print-architecture)" in
    amd64) ;;
    *) echo "Errore: questo setup è predisposto per architettura amd64." >&2; exit 1 ;;
esac

command -v sudo >/dev/null 2>&1 || { echo "Errore: sudo non è disponibile." >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Errore: python3 non è disponibile." >&2; exit 1; }
sudo -v

KEY_FINGERPRINT="6084F3CF814B57C1CF12EFD515CF4D18AF4F7421"
KEYRING="/etc/apt/keyrings/apt-llvm.gpg"
SOURCE_FILE="/etc/apt/sources.list.d/llvm-23.list"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf -- "$TMP_DIR"' EXIT

sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg

curl -fsSL https://apt.llvm.org/llvm-snapshot.gpg.key -o "$TMP_DIR/llvm-snapshot.gpg.key"
ACTUAL_FINGERPRINT="$(gpg --show-keys --with-colons "$TMP_DIR/llvm-snapshot.gpg.key" | awk -F: '$1 == "fpr" { print $10; exit }')"
if [[ "$ACTUAL_FINGERPRINT" != "$KEY_FINGERPRINT" ]]; then
    echo "Errore: fingerprint della chiave apt.llvm.org non corrispondente; repo non configurato." >&2
    exit 1
fi

gpg --dearmor --yes --output "$TMP_DIR/apt-llvm.gpg" "$TMP_DIR/llvm-snapshot.gpg.key"
sudo install -d -m 0755 /etc/apt/keyrings
sudo install -m 0644 "$TMP_DIR/apt-llvm.gpg" "$KEYRING"
printf '%s\n' "deb [signed-by=${KEYRING}] https://apt.llvm.org/resolute/ llvm-toolchain-resolute-23 main" > "$TMP_DIR/llvm-23.list"
sudo install -m 0644 "$TMP_DIR/llvm-23.list" "$SOURCE_FILE"

sudo apt-get update
sudo apt-get install -y lldb-23

LLDB_SERVER="/usr/lib/llvm-23/bin/lldb-server"
if [[ ! -x "$LLDB_SERVER" ]]; then
    echo "Errore: lldb-server 23 non trovato nel percorso previsto: $LLDB_SERVER" >&2
    exit 1
fi
SERVER_VERSION="$("$LLDB_SERVER" version 2>&1)"
if ! grep -Eq '23([.]|$)' <<<"$SERVER_VERSION"; then
    echo "Errore: versione lldb-server inattesa: $SERVER_VERSION" >&2
    exit 1
fi

SETTINGS_FILE="$REPO_ROOT/.vscode/settings.json"
mkdir -p "$(dirname -- "$SETTINGS_FILE")"
python3 - "$SETTINGS_FILE" "$LLDB_SERVER" <<'PY'
import json
import pathlib
import re
import sys

settings_path = pathlib.Path(sys.argv[1])
server_path = sys.argv[2]
text = settings_path.read_text(encoding="utf-8") if settings_path.exists() else "{}\n"
pattern = re.compile(r'(?m)^([ \\t]*"lldb\\.server"\\s*:\\s*)("(?:\\\\.|[^"\\\\])*")')
replacement = lambda match: match.group(1) + json.dumps(server_path)
text, count = pattern.subn(replacement, text, count=1)
if count == 0:
    if re.search(r'(?m)^\\s*"lldb\\.server"\\s*:', text):
        raise SystemExit("La voce lldb.server esiste ma non ha un valore stringa riconoscibile; settings.json non modificato.")
    brace = text.find("{")
    if brace < 0:
        raise SystemExit("settings.json non contiene un oggetto JSON; file non modificato.")
    text = text[: brace + 1] + '\\n    "lldb.server": ' + json.dumps(server_path) + "," + text[brace + 1 :]
if not text.endswith("\n"):
    text += "\n"
settings_path.write_text(text, encoding="utf-8")
PY

# Keep the host-specific VS Code setting local to this checkout, not in Git.
EXCLUDE_FILE="$(git -C "$REPO_ROOT" rev-parse --git-path info/exclude)"
if [[ "$EXCLUDE_FILE" != /* ]]; then
    EXCLUDE_FILE="$REPO_ROOT/$EXCLUDE_FILE"
fi
mkdir -p "$(dirname -- "$EXCLUDE_FILE")"
touch "$EXCLUDE_FILE"
if ! grep -Fqx '/.vscode/settings.json' "$EXCLUDE_FILE"; then
    printf '%s\n' '/.vscode/settings.json' >> "$EXCLUDE_FILE"
fi

echo
echo "Configurazione completata."
echo "LLDB server: $SERVER_VERSION"
echo "VS Code userà $LLDB_SERVER soltanto in questo workspace Linux."
echo "Ricarica la finestra di VS Code e premi F5."
