#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$BASH_SOURCE")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/.." && pwd)"

if [[ ! -r /etc/os-release ]]; then
    echo "Errore: impossibile identificare la distribuzione Linux." >&2
    exit 1
fi
# shellcheck disable=SC1091
source /etc/os-release
if [[ "$ID" != "ubuntu" ]]; then
    echo "Errore: questo setup richiede una distribuzione Ubuntu o derivata." >&2
    echo "Sistema rilevato: $PRETTY_NAME ($ID)." >&2
    exit 1
fi

# apt.llvm.org currently publishes Ubuntu packages for Resolute (26.04),
# but has not yet published a Stonking (26.10) suite. Stonking is newer;
# use the latest published Ubuntu feed only for the isolated LLDB 23 packages.
case "$VERSION_CODENAME" in
    resolute)
        LLVM_REPO_CODENAME="resolute"
        ;;
    stonking)
        LLVM_REPO_CODENAME="resolute"
        echo "Ubuntu 26.10 (stonking): apt.llvm.org non pubblica ancora un feed dedicato."
        echo "Userò il feed LLVM 23 di Ubuntu 26.04 solo per installare LLDB 23."
        echo "L'installazione verrà bloccata se APT richiede rimozioni o downgrade."
        ;;
    *)
        echo "Errore: nessun feed LLVM 23 verificato per $PRETTY_NAME ($VERSION_CODENAME)." >&2
        echo "Non verrà modificata la configurazione dei repository." >&2
        exit 1
        ;;
esac

case "$(dpkg --print-architecture)" in
    amd64) ;;
    *) echo "Errore: questo setup è predisposto per architettura amd64." >&2; exit 1 ;;
esac

command -v sudo >/dev/null 2>&1 || { echo "Errore: sudo non è disponibile." >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "Errore: python3 non è disponibile." >&2; exit 1; }
sudo -v

# Configura Cargo e prepara la directory di build condivisa per Linux.
bash "$SCRIPT_DIR/prepare-build.sh"
BUILD_ROOT="$(dirname -- "$REPO_ROOT")/$(basename -- "$REPO_ROOT")-build"
ARTIFACTS_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/linux}"
if [[ -d "$REPO_ROOT/target" ]]; then
    echo "Errore: esiste ancora $REPO_ROOT/target." >&2
    echo "Rimuovi la vecchia cartella target dal repository e rilancia lo script." >&2
    exit 1
fi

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
printf '%s\n' "deb [signed-by=$KEYRING] https://apt.llvm.org/$LLVM_REPO_CODENAME/ llvm-toolchain-$LLVM_REPO_CODENAME-23 main" > "$TMP_DIR/llvm-23.list"
sudo install -m 0644 "$TMP_DIR/llvm-23.list" "$SOURCE_FILE"

sudo apt-get update

# Avoid the known package-file collision between apt.llvm.org liblldb-22
# and liblldb-23 over /etc/lldb/lldbinit.
if dpkg-query -S /etc/lldb/lldbinit >/dev/null 2>&1; then
    echo "Errore: /etc/lldb/lldbinit è già gestito da un pacchetto installato." >&2
    dpkg-query -S /etc/lldb/lldbinit >&2 || true
    echo "Non installo LLDB 23 per non sovrascrivere file di un altro pacchetto." >&2
    exit 1
fi

# No removals, no downgrades, and no broad LLVM metapackages.
sudo apt-get --no-remove install -y lldb-23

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
pattern = re.compile(r'(?m)^([ \t]*"lldb\.server"\s*:\s*)("(?:\\.|[^"\\])*")')
replacement = lambda match: match.group(1) + json.dumps(server_path)
text, count = pattern.subn(replacement, text, count=1)
if count == 0:
    if re.search(r'(?m)^\s*"lldb\.server"\s*:', text):
        raise SystemExit("La voce lldb.server esiste ma non ha un valore stringa riconoscibile; settings.json non modificato.")
    brace = text.find("{")
    if brace < 0:
        raise SystemExit("settings.json non contiene un oggetto JSON; file non modificato.")
    text = text[: brace + 1] + '\n    "lldb.server": ' + json.dumps(server_path) + "," + text[brace + 1 :]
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
