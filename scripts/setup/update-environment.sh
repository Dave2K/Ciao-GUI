#!/usr/bin/env bash
# Aggiorna i componenti richiesti da Ciao-GUI sull'host corrente.
# Non esegue un aggiornamento generale del sistema operativo.
set -Eeuo pipefail

HOST="$(uname -s)"
case "$HOST" in Linux) HOST_LABEL="Kubuntu/Linux";; Darwin) HOST_LABEL="macOS";; *) echo "Su Windows usare update-environment.ps1" >&2; exit 1;; esac
command -v rustup >/dev/null 2>&1 || { echo "rustup non trovato: installare prima Rust dal sito ufficiale https://rustup.rs/." >&2; exit 1; }
command -v cargo >/dev/null 2>&1 || { echo "Cargo non trovato." >&2; exit 1; }

ROOT="$(cd -- "$(dirname -- "$0")/../.." && pwd -P)"

ok() { echo "[OK] $*"; PASS=$((PASS+1)); }
warn() { echo "[AVVISO] $*"; WARN=$((WARN+1)); }
fail() { echo "[ERRORE] $*"; FAIL=$((FAIL+1)); }
has() { command -v "$1" >/dev/null 2>&1; }
section() { printf '\n==== %s ====\n' "$*"; }

check_playwright() {
  section "Playwright e Chromium per Web E2E"
  case "$(uname -s)" in
    Linux) E2E_VENV="$ROOT/build/linux/web-e2e-venv" ;;
    Darwin)
      echo "Playwright non è ancora prerequisito macOS: web-e2e non è integrato nella suite macOS."
      return
      ;;
    *) warn "Host non supportato per il controllo Playwright"; return ;;
  esac
  E2E_PYTHON="$E2E_VENV/bin/python"
  if [ ! -x "$E2E_PYTHON" ]; then
    fail "Virtualenv E2E non trovato: $E2E_PYTHON (eseguire la task 30 UPDATE)"
    return
  fi
  PW_VERSION="$("$E2E_PYTHON" -c 'from importlib.metadata import version; print(version("playwright"))' 2>/dev/null || true)"
  if [ -n "$PW_VERSION" ]; then
    ok "Playwright Python $PW_VERSION ($E2E_VENV)"
  else
    fail "Pacchetto Playwright mancante nel virtualenv E2E (eseguire la task 30 UPDATE)"
    return
  fi
  CHROMIUM_PATH="$("$E2E_PYTHON" -c 'from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()' 2>/dev/null || true)"
  if [ -n "$CHROMIUM_PATH" ] && [ -x "$CHROMIUM_PATH" ]; then
    ok "Chromium Playwright presente: $CHROMIUM_PATH"
  else
    fail "Chromium Playwright mancante nel virtualenv E2E (eseguire la task 30 UPDATE)"
  fi
}

check_rust() {
  section "Git, Rust e workspace"
  has git && ok "$(git --version)" || warn "Git non trovato nel PATH"
  if ! has rustup || ! has cargo || ! has rustc; then warn "Rust/rustup incompleto"; return; fi
  RV="$(rustc --version | awk '{print $2}')"
  RV_OK="$(awk -v version="$RV" 'BEGIN { split(version, v, "."); if ((v[1]+0) > 1 || ((v[1]+0) == 1 && (v[2]+0) >= 95)) print "yes"; else print "no" }')"
  [ "$RV_OK" = yes ] && ok "rustc $RV (MSRV 1.95)" || fail "rustc $RV inferiore alla MSRV"
  ok "$(cargo --version)"
  ACTIVE="$(rustup show active-toolchain 2>/dev/null || true)"
  case "$ACTIVE" in *stable*) ok "Toolchain attiva: $ACTIVE";; *) warn "Toolchain attiva non stable: $ACTIVE";; esac
  echo "Aggiornamenti Rust disponibili:"
  rustup check 2>&1 | sed 's/^/  /' || warn "rustup check non riuscito"
  COMP="$(rustup component list --installed 2>/dev/null || true)"
  echo "$COMP" | grep -q '^rustfmt-' && ok "rustfmt installato" || warn "rustfmt mancante"
  echo "$COMP" | grep -q '^clippy-' && ok "clippy installato" || warn "clippy mancante"
  rustup target list --installed | grep -Fxq wasm32-unknown-unknown && ok "Target WebAssembly presente" || warn "Target WebAssembly mancante"
  (cd "$ROOT" && cargo metadata --locked --no-deps --format-version 1 >/dev/null 2>&1) && ok "Workspace Cargo/Cargo.lock coerenti" || fail "cargo metadata --locked non riuscito"
  if has trunk; then
    TV="$(trunk --version 2>&1 | awk '{print $2}')"
    [ "$TV" = 0.22.2 ] && ok "Trunk 0.22.2" || warn "Trunk $TV; richiesto 0.22.2"
  else warn "Trunk non installato"; fi
  if has code; then
    EXTS="$(code --list-extensions 2>/dev/null || true)"
    for EXT in openai.chatgpt rust-lang.rust-analyzer Slint.slint vadimcn.vscode-lldb ms-vscode.wasm-dwarf-debugging; do
      printf '%s\n' "$EXTS" | grep -Fixq "$EXT" && ok "Estensione $EXT" || warn "Estensione VS Code mancante: $EXT"
    done
  else warn "CLI code assente: estensioni VS Code non controllate"; fi
}

check_linux() {
  section "Integrità Kubuntu/Linux"
  if has dpkg; then
    AUDIT="$(dpkg --audit 2>&1 || true)"
    [ -z "$AUDIT" ] && ok "dpkg senza pacchetti incompleti" || fail "dpkg segnala pacchetti incompleti: $AUDIT"
  fi
  if has apt-get; then
    if apt-get check >/dev/null 2>&1; then
      ok "APT dipendenze coerenti"
    elif [ "$(id -u)" -ne 0 ] && has sudo && sudo -n apt-get check >/dev/null 2>&1; then
      ok "APT dipendenze coerenti (verifica sudo non interattiva)"
    elif [ "$(id -u)" -ne 0 ]; then
      warn "Controllo dipendenze APT non verificabile senza privilegi root (sudo -n non disponibile)"
    else
      fail "APT rileva dipendenze non soddisfatte"
    fi
  fi
  if has systemctl; then
    if FAILED_UNITS="$(systemctl --failed --no-legend --plain 2>/dev/null)"; then
      [ -z "$FAILED_UNITS" ] && ok "Nessuna unità systemd in stato failed" || warn "Unità systemd failed: $(echo "$FAILED_UNITS" | tr '\n' ' ')"
    else
      warn "Impossibile interrogare lo stato delle unità systemd"
    fi
  fi
  if has journalctl; then
    journalctl --verify >/dev/null 2>&1 && ok "Journal systemd integro" || warn "journalctl --verify segnala errori o non può leggere tutti i journal"
  fi
  PKGS="build-essential pkg-config git curl libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev libwayland-dev libxkbcommon-dev libfontconfig-dev openjdk-17-jdk"
  MISSING=""
  for PKG in $PKGS; do
    dpkg-query -W -f='${db:Status-Status}' "$PKG" 2>/dev/null | grep -qx installed || MISSING="$MISSING $PKG"
  done
  [ -z "$MISSING" ] && ok "Pacchetti APT richiesti installati" || warn "Pacchetti APT mancanti:$MISSING"
  read -r -a PKG_ARRAY <<< "$PKGS"
  if APT_SIMULATION="$(apt-get -s install --only-upgrade "${PKG_ARRAY[@]}" 2>&1)"; then
    UPGRADES="$(printf '%s\n' "$APT_SIMULATION" | awk '/^Inst / {print $2}')"
    [ -z "$UPGRADES" ] && ok "Nessun aggiornamento APT rilevato per i pacchetti richiesti" || warn "Aggiornamenti APT: $(echo "$UPGRADES" | tr '\n' ' ')"
  else
    APT_REASON="$(printf '%s\n' "$APT_SIMULATION" | tail -n 3 | tr '\n' ' ')"
    warn "Simulazione aggiornamenti APT non riuscita: $APT_REASON"
  fi

  section "Android SDK, NDK e JDK"
  SDK="${ANDROID_HOME:-}"
  [ -n "$SDK" ] || SDK="${ANDROID_SDK_ROOT:-}"
  [ -n "$SDK" ] || SDK="$HOME/Android/Sdk"
  [ -d "$SDK" ] && ok "Android SDK: $SDK" || warn "Android SDK non trovato: $SDK"
  NDK="${ANDROID_NDK_ROOT:-}"
  [ -n "$NDK" ] || NDK="${NDK_HOME:-}"
  [ -n "$NDK" ] || NDK="$SDK/ndk/30.0.16248370"
  if [ -f "$NDK/source.properties" ]; then
    NV="$(awk -F ' = ' '/^Pkg.Revision = / {print $2; exit}' "$NDK/source.properties")"
    [ "$NV" = 30.0.16248370 ] && ok "NDK r30 $NV" || warn "NDK rilevato $NV; riferimento 30.0.16248370"
  else warn "NDK non trovato: $NDK"; fi
  if [ -n "${ANDROID_JAVA_HOME:-}" ]; then JAVA_BIN="$ANDROID_JAVA_HOME/bin/java"; JAVAC_BIN="$ANDROID_JAVA_HOME/bin/javac"; else JAVA_BIN="$(command -v java 2>/dev/null || true)"; JAVAC_BIN="$(command -v javac 2>/dev/null || true)"; fi
  if [ -x "$JAVA_BIN" ] && [ -x "$JAVAC_BIN" ]; then
    JV="$("$JAVA_BIN" -version 2>&1 | awk -F '"' '/version/ {split($2,a,"."); print a[1]}')"
    JCV="$("$JAVAC_BIN" -version 2>&1 | awk '{split($2,a,"."); print a[1]}')"
    [ "$JV" = 17 ] && [ "$JCV" = 17 ] && ok "JDK 17" || warn "JDK richiesto 17; rilevati java $JV / javac $JCV"
  else warn "JDK 17 non trovato"; fi
  ANDROID_CLI="$(command -v android 2>/dev/null || true)"
  [ -n "$ANDROID_CLI" ] || [ ! -x "$SDK/cmdline-tools/latest/bin/android" ] || ANDROID_CLI="$SDK/cmdline-tools/latest/bin/android"
  if [ -z "$ANDROID_CLI" ] && [ -d "$SDK/cmdline-tools" ]; then
    ANDROID_CLI="$(find "$SDK/cmdline-tools" -type f -name android -perm /111 -print -quit 2>/dev/null || true)"
  fi
  SDKMANAGER="$(command -v sdkmanager 2>/dev/null || true)"
  [ -n "$SDKMANAGER" ] || [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ] || SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"
  if [ -n "$ANDROID_CLI" ]; then
    ok "Android CLI disponibile"
  elif [ -n "$SDKMANAGER" ]; then
    warn "Android CLI non trovato; disponibile solo sdkmanager legacy (deprecato)"
  else
    warn "Android CLI e sdkmanager non trovati"
  fi
  [ -f "$SDK/platforms/android-37.0/android.jar" ] && ok "Android SDK Platform 37.0 presente" || warn "Android SDK Platform 37.0 assente (pacchetto Beta richiesto dal manifest)"
  [ -f "$SDK/build-tools/37.0.0/aapt2" ] && ok "Build-Tools 37.0.0 presenti" || warn "Build-Tools 37.0.0 assenti"
  ADB="$(command -v adb 2>/dev/null || true)"
  [ -n "$ADB" ] || [ ! -x "$SDK/platform-tools/adb" ] || ADB="$SDK/platform-tools/adb"
  [ -n "$ADB" ] && ok "ADB disponibile" || warn "ADB assente"
  EMU="$(command -v emulator 2>/dev/null || true)"
  [ -n "$EMU" ] || [ ! -x "$SDK/emulator/emulator" ] || EMU="$SDK/emulator/emulator"
  [ -n "$EMU" ] && ok "Emulator disponibile" || warn "Android Emulator assente"
  if [ -n "$EMU" ]; then
    AVD="${ANDROID_AVD_NAME:-}"
    [ -n "$AVD" ] || AVD=Medium_Phone_API_37.0
    "$EMU" -list-avds 2>/dev/null | grep -Fxq "$AVD" && ok "AVD $AVD presente" || warn "AVD $AVD assente (impostare ANDROID_AVD_NAME per un AVD alternativo)"
  fi
  echo "Gradle 9.3.1 viene scaricato e verificato da androidOS-run.sh in build/android/cache/tools/gradle al primo avvio."
  TARGETS="$(rustup target list --installed 2>/dev/null || true)"
  ANDROID_TARGETS_PRESENT=""
  for TARGET in aarch64-linux-android armv7-linux-androideabi x86_64-linux-android i686-linux-android; do
    if printf '%s\n' "$TARGETS" | grep -Fxq "$TARGET"; then
      ANDROID_TARGETS_PRESENT="$ANDROID_TARGETS_PRESENT $TARGET"
    fi
  done
  if [ -n "$ANDROID_TARGETS_PRESENT" ]; then
    ok "Target Rust Android installati:$ANDROID_TARGETS_PRESENT (il run script verifica l'ABI selezionata)"
  else
    warn "Nessun target Rust Android installato; androidOS-run.sh richiede il target specifico dell'ABI scelta"
  fi
}

check_macos() {
  section "Integrità macOS"
  if has diskutil; then
    echo "Verifica filesystem del volume di avvio (diskutil verifyVolume /)..."
    diskutil verifyVolume / && ok "Filesystem del volume verificato" || fail "diskutil verifyVolume / ha rilevato un errore"
  else warn "diskutil non disponibile"; fi
  DEV_DIR="$(xcode-select -p 2>/dev/null || true)"
  case "$DEV_DIR" in *.app/Contents/Developer) [ -x "$DEV_DIR/usr/bin/xcodebuild" ] && ok "Xcode completo selezionato: $DEV_DIR" || fail "xcodebuild non trovato in $DEV_DIR";; *) fail "Xcode completo non selezionato: $DEV_DIR";; esac
  if has brew; then
    BREW_BASH_PREFIX="$(brew --prefix bash 2>/dev/null || true)"
    BREW_BASH="$BREW_BASH_PREFIX/bin/bash"
    if [ -x "$BREW_BASH" ]; then
      BREW_BASH_VERSION="$("$BREW_BASH" --version 2>/dev/null | awk 'NR==1 {print $4}')"
      BREW_BASH_MAJOR="${BREW_BASH_VERSION%%.*}"
      case "$BREW_BASH_MAJOR" in
        ''|*[!0-9]*) fail "Impossibile determinare la versione di Bash Homebrew: $BREW_BASH_VERSION" ;;
        *) [ "$BREW_BASH_MAJOR" -ge 4 ] && ok "Bash Homebrew $BREW_BASH_VERSION (richiesto >= 4)" || fail "Bash Homebrew $BREW_BASH_VERSION obsoleto; richiesto >= 4" ;;
      esac
    else
      fail "Bash Homebrew non installato; eseguire la task 30 UPDATE - Verifica e aggiorna ambiente"
    fi
  else
    fail "Homebrew mancante: necessario per installare e aggiornare Bash moderno su macOS"
  fi
  has xcodegen && ok "XcodeGen: $(xcodegen --version 2>&1 | head -n1)" || warn "XcodeGen mancante"
  has python3 && ok "Python: $(python3 --version 2>&1)" || warn "Python 3 mancante"
  has openssl && ok "OpenSSL: $(openssl version 2>&1 | head -n1)" || warn "OpenSSL mancante"
  has ios-deploy && ok "ios-deploy presente (Release iOS 15/16)" || warn "ios-deploy assente (solo necessario per Release iOS 15/16)"
  TARGETS="$(rustup target list --installed 2>/dev/null || true)"
  echo "$TARGETS" | grep -Fxq aarch64-apple-ios && ok "Target iOS fisico presente" || warn "Target aarch64-apple-ios mancante"
  if [ "$(uname -m)" = x86_64 ]; then SIM=x86_64-apple-ios; else SIM=aarch64-apple-ios-sim; fi
  echo "$TARGETS" | grep -Fxq "$SIM" && ok "Target simulatore $SIM presente" || warn "Target simulatore $SIM mancante"
  if has brew; then
    OUTDATED="$(brew outdated --formula xcodegen ios-deploy 2>/dev/null || true)"
    [ -z "$OUTDATED" ] && ok "Formula Homebrew richieste aggiornate" || warn "Formula Homebrew aggiornabili: $(echo "$OUTDATED" | tr '\n' ' ')"
  else warn "Homebrew mancante"; fi
  if has softwareupdate; then echo "Aggiornamenti macOS/Apple (solo elenco):"; softwareupdate --list 2>&1 | sed 's/^/  /' || warn "softwareupdate --list non riuscito"; fi

  # Il repository macOS può risiedere su SMB: identifica il mount che contiene la root.
  if has mount && has git; then
    FS_TYPE="$(mount | awk -v path="$ROOT" '
      $2 == "on" {
        mountpoint = $3
        if (path == mountpoint || index(path, mountpoint "/") == 1) {
          options = $4
          sub(/^[(]/, "", options)
          sub(/,.*/, "", options)
          if (length(mountpoint) > best) {
            best = length(mountpoint)
            fs = options
          }
        }
      }
      END { print fs }
    ')"
    if [ "$FS_TYPE" = smbfs ]; then
      FILEMODE="$(git -C "$ROOT" config --local --get core.filemode 2>/dev/null || true)"
      case "$FILEMODE" in
        false) ok "Repository SMB: core.filemode=false configurato" ;;
        true) warn "Repository SMB: core.filemode=true; eseguire: git -C \"$ROOT\" config --local core.filemode false" ;;
        *) warn "Repository SMB: core.filemode non impostato; eseguire: git -C \"$ROOT\" config --local core.filemode false" ;;
      esac
    fi
  fi
}


run_environment_check() {
  PASS=0
  WARN=0
  FAIL=0
  printf 'Ciao-GUI | controllo ambiente | %s\nRepository: %s\n' "$(date '+%Y-%m-%d %H:%M:%S %Z')" "$ROOT"
  case "$(uname -s)" in Linux) check_linux;; Darwin) check_macos;; *) fail "Sistema non supportato: usare update-environment.sh su Linux o macOS";; esac
  check_playwright
  check_rust
  printf '\n==== Riepilogo controllo ambiente ====\nOK: %d | Avvisi: %d | Errori: %d\n' "$PASS" "$WARN" "$FAIL"
  [ "$FAIL" -eq 0 ]
}

echo
echo "==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ===="
PRECHECK_STATUS=0
run_environment_check || PRECHECK_STATUS=$?
echo "Verifica iniziale terminata (codice: $PRECHECK_STATUS)."

echo "Ciao-GUI | aggiornamento componenti | $HOST_LABEL"
echo
if [ "$HOST" = Linux ]; then
  cat <<'PLAN'
Verranno aggiornati/installati soltanto:
- pacchetti APT richiesti per Desktop e JDK 17;
- Rust stable, rustfmt, clippy e target WebAssembly;
- target Rust Android comuni: ARM64 per dispositivi e x86_64 per emulatori su host Intel/AMD;
- Trunk 0.22.2; Gradle 9.3.1 viene predisposto da run-androidOS.sh in build/android/tools/gradle;
- estensioni VS Code raccomandate, inclusa Codex ufficiale OpenAI (openai.chatgpt), se la CLI code è disponibile;
- Android CLI (oppure sdkmanager legacy), platform-tools, emulator, Android API 37.0 dal canale Beta,
  Build-Tools 37.0.0 e NDK r30 LTS.
PLAN
else
  cat <<'PLAN'
Verranno aggiornati/installati soltanto:
- formule Homebrew Bash (>= 4), XcodeGen, ios-deploy, Python 3 e OpenSSL;
- strumenti per test Web: Playwright e Chromium sono predisposti soltanto su Linux, dove lo step E2E è integrato;
- Rust stable, rustfmt, clippy, WebAssembly e target iOS per la Mac corrente;
- Trunk 0.22.2;
- estensioni VS Code raccomandate dal repository, inclusa Codex ufficiale OpenAI (openai.chatgpt), se la CLI code è disponibile.
Xcode e gli aggiornamenti di macOS restano gestiti dagli strumenti Apple.
PLAN
fi
echo
echo "Non saranno aggiornati tutti i pacchetti del sistema, non saranno rimossi file e non verranno eseguite riparazioni."
if [ "$HOST" = Linux ]; then
  command -v apt-get >/dev/null 2>&1 || { echo "apt-get non disponibile" >&2; exit 1; }
  command -v sudo >/dev/null 2>&1 || { echo "sudo non disponibile" >&2; exit 1; }
  echo
  echo "==> Pacchetti APT richiesti da Ciao-GUI"
  sudo apt-get update
  sudo apt-get install -y --no-install-recommends build-essential pkg-config git curl python3-venv libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev libwayland-dev libxkbcommon-dev libfontconfig-dev openjdk-17-jdk
else
  command -v brew >/dev/null 2>&1 || { echo "Homebrew non trovato. Installarlo dalla procedura ufficiale https://brew.sh/." >&2; exit 1; }
  echo
  echo "==> Aggiornamento Homebrew"
  brew update
  for FORMULA in bash xcodegen ios-deploy python openssl@3; do
    if brew list --formula --versions "$FORMULA" >/dev/null 2>&1; then
      if [ "$FORMULA" = bash ] && [ "$(uname -m)" = x86_64 ]; then
        # Homebrew Intel è Tier 3 e non pubblica nuove bottle: compilare Bash da sorgente.
        brew upgrade --build-from-source --formula "$FORMULA"
      else
        brew upgrade --formula "$FORMULA"
      fi
    else
      if [ "$FORMULA" = bash ] && [ "$(uname -m)" = x86_64 ]; then
        brew install --build-from-source --formula "$FORMULA"
      else
        brew install --formula "$FORMULA"
      fi
    fi
  done
  BREW_BASH="$(brew --prefix bash)/bin/bash"
  if [ ! -x "$BREW_BASH" ]; then
    echo "Bash Homebrew non trovato dopo l'installazione: $BREW_BASH" >&2
    exit 1
  fi
  BREW_BASH_VERSION="$("$BREW_BASH" --version 2>/dev/null | awk 'NR==1 {print $4}')"
  BREW_BASH_MAJOR="${BREW_BASH_VERSION%%.*}"
  case "$BREW_BASH_MAJOR" in
    ''|*[!0-9]*) echo "Versione Bash Homebrew non valida: $BREW_BASH_VERSION" >&2; exit 1 ;;
    *) [ "$BREW_BASH_MAJOR" -ge 4 ] || { echo "Bash >= 4 richiesto; rilevato $BREW_BASH_VERSION" >&2; exit 1; } ;;
  esac
  echo "Bash moderno disponibile: $BREW_BASH ($BREW_BASH_VERSION)"
fi

echo
echo "==> Aggiornamento rustup"
if rustup self update; then
  echo "rustup aggiornato."
else
  echo "AVVISO: rustup è gestito da un package manager esterno o non può auto-aggiornarsi; verificare con il gestore che lo ha installato." >&2
fi
echo
echo "==> Rust stable"
rustup update stable

STABLE_COMPONENTS="$(rustup component list --toolchain stable --installed)"
for COMPONENT in rustfmt clippy; do
  if printf '%s\n' "$STABLE_COMPONENTS" | grep -q "^${COMPONENT}-"; then
    echo "$COMPONENT già installato: download saltato."
  else
    rustup component add --toolchain stable "$COMPONENT"
  fi
done

STABLE_TARGETS="$(rustup target list --toolchain stable --installed)"
if printf '%s\n' "$STABLE_TARGETS" | grep -Fxq wasm32-unknown-unknown; then
  echo "Target wasm32-unknown-unknown già installato: download saltato."
else
  rustup target add --toolchain stable wasm32-unknown-unknown
fi
echo
echo "==> Trunk 0.22.2"
TRUNK_REQUIRED="trunk 0.22.2"
TRUNK_INSTALLED="$(trunk --version 2>/dev/null | awk 'NR==1 {print $2}' || true)"
if [ "$TRUNK_INSTALLED" = "0.22.2" ]; then
  echo "Trunk $TRUNK_INSTALLED già installato: nessuna reinstallazione."
else
  echo "Installazione Trunk 0.22.2 (versione rilevata: ${TRUNK_INSTALLED:-assente})."
  cargo +stable install --locked --version 0.22.2 --force trunk
fi

if [ "$HOST" = Linux ]; then
  echo
  echo "==> Ambiente Playwright per Web E2E Linux"
  SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
  REPO_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd -P)"
  E2E_VENV="$REPO_DIR/build/linux/web-e2e-venv"
  python3 -m venv "$E2E_VENV"
  "$E2E_VENV/bin/python" -m pip install --upgrade pip playwright
  sudo "$E2E_VENV/bin/python" -m playwright install-deps chromium
  "$E2E_VENV/bin/python" -m playwright install chromium
else
  echo
  echo "Playwright non viene predisposto su macOS: l'E2E Web non è ancora integrato nella suite macOS."
fi

get_marketplace_extension_versions() {
  python3 - <<'PY'
import json
import urllib.request

extensions = [
    "openai.chatgpt",
    "rust-lang.rust-analyzer",
    "slint.slint",
    "vadimcn.vscode-lldb",
    "ms-vscode.wasm-dwarf-debugging",
]
payload = {
    "filters": [
        {
            "criteria": [{"filterType": 7, "value": extension}],
            "pageNumber": 1,
            "pageSize": 1,
            "sortBy": 0,
            "sortOrder": 0,
        }
        for extension in extensions
    ],
    "assetTypes": [],
    "flags": 1,
}
request = urllib.request.Request(
    "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery",
    data=json.dumps(payload).encode(),
    headers={
        "Accept": "application/json;api-version=7.2-preview.1",
        "Content-Type": "application/json",
    },
    method="POST",
)
with urllib.request.urlopen(request, timeout=30) as response:
    result = json.load(response)
for item in result.get("results", []):
    for extension in item.get("extensions", []):
        extension_id = (
            extension.get("publisher", {}).get("publisherName", "")
            + "."
            + extension.get("extensionName", "")
        )
        versions = extension.get("versions", [])
        if extension_id and versions:
            print(f"{extension_id.lower()}|{versions[0].get('version', '')}")
PY
}

extension_version_at_least() {
  python3 - "$1" "$2" <<'PY'
import re
import sys

def version(value):
    match = re.match(r"^(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?(?:[-+].*)?$", value)
    return tuple(int(part or 0) for part in match.groups()) if match else None

installed, latest = map(version, sys.argv[1:3])
if installed is None or latest is None:
    raise SystemExit(2)
raise SystemExit(0 if installed >= latest else 1)
PY
}

EXTENSION_FAILURES=0
if command -v code >/dev/null 2>&1; then
  echo
  echo "==> Verifica/aggiornamento estensioni VS Code tramite confronto versioni"
  declare -A INSTALLED_EXTENSIONS=()
  while IFS= read -r LINE; do
    if [[ "$LINE" =~ ^([^@]+)@(.+)$ ]]; then
      INSTALLED_EXTENSIONS["${BASH_REMATCH[1],,}"]="${BASH_REMATCH[2]}"
    fi
  done < <(code --list-extensions --show-versions 2>/dev/null || true)

  declare -A MARKETPLACE_VERSIONS=()
  if MARKETPLACE_OUTPUT="$(get_marketplace_extension_versions 2>&1)"; then
    while IFS='|' read -r EXT VERSION; do
      [ -n "$EXT" ] && [ -n "$VERSION" ] && MARKETPLACE_VERSIONS["$EXT"]="$VERSION"
    done <<< "$MARKETPLACE_OUTPUT"
  else
    echo "AVVISO: Marketplace VS Code non consultabile; non verranno forzati aggiornamenti delle estensioni già installate. $MARKETPLACE_OUTPUT" >&2
  fi

  for EXT in openai.chatgpt rust-lang.rust-analyzer Slint.slint vadimcn.vscode-lldb ms-vscode.wasm-dwarf-debugging; do
    KEY="${EXT,,}"
    INSTALLED_VERSION="${INSTALLED_EXTENSIONS[$KEY]:-}"
    LATEST_VERSION="${MARKETPLACE_VERSIONS[$KEY]:-}"
    if [ -z "$INSTALLED_VERSION" ]; then
      if [ -n "$LATEST_VERSION" ]; then
        echo "==> Installazione $EXT@$LATEST_VERSION (estensione mancante)"
        code --install-extension "$EXT@$LATEST_VERSION" || EXTENSION_FAILURES=1
      else
        echo "==> Installazione $EXT (versione Marketplace non verificata)"
        code --install-extension "$EXT" || EXTENSION_FAILURES=1
      fi
      continue
    fi
    if [ -z "$LATEST_VERSION" ]; then
      echo "$EXT $INSTALLED_VERSION già installata; versione Marketplace non verificabile, aggiornamento saltato."
      continue
    fi
    if extension_version_at_least "$INSTALLED_VERSION" "$LATEST_VERSION"; then
      echo "$EXT $INSTALLED_VERSION è già aggiornata (Marketplace: $LATEST_VERSION): download saltato."
    else
      STATUS=$?
      if [ "$STATUS" -eq 1 ]; then
        echo "==> Aggiornamento $EXT da $INSTALLED_VERSION a $LATEST_VERSION"
        code --install-extension "$EXT@$LATEST_VERSION" || EXTENSION_FAILURES=1
      else
        echo "AVVISO: versione non confrontabile per $EXT (installata: $INSTALLED_VERSION; Marketplace: $LATEST_VERSION); download saltato." >&2
      fi
    fi
  done
else
  echo "AVVISO: CLI code assente; aggiornamento estensioni VS Code saltato." >&2
  EXTENSION_FAILURES=1
fi

if [ "$HOST" = Linux ]; then
  echo
  echo "==> Target Rust Android (ABI comuni: ARM64 e x86_64)"
  rustup target add --toolchain stable aarch64-linux-android x86_64-linux-android
  SDK="${ANDROID_HOME:-}"
  [ -n "$SDK" ] || SDK="${ANDROID_SDK_ROOT:-}"
  [ -n "$SDK" ] || SDK="$HOME/Android/Sdk"
  ANDROID_CLI="$(command -v android 2>/dev/null || true)"
  [ -n "$ANDROID_CLI" ] || [ ! -x "$SDK/cmdline-tools/latest/bin/android" ] || ANDROID_CLI="$SDK/cmdline-tools/latest/bin/android"
  if [ -z "$ANDROID_CLI" ] && [ -d "$SDK/cmdline-tools" ]; then
    ANDROID_CLI="$(find "$SDK/cmdline-tools" -type f -name android -perm /111 -print -quit 2>/dev/null || true)"
  fi
  SDKMANAGER="$(command -v sdkmanager 2>/dev/null || true)"
  [ -n "$SDKMANAGER" ] || [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ] || SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"

  if [ -n "$ANDROID_CLI" ]; then
    echo
    echo "==> Aggiornamento Android CLI"
    "$ANDROID_CLI" update
    echo
    echo "==> Gestione pacchetti tramite Android CLI"
    echo "Il comando sdkmanager --licenses non è necessario con questa CLI."
    echo
    echo "==> Installazione/aggiornamento pacchetti Android stabili"
    "$ANDROID_CLI" --sdk="$SDK" sdk install platform-tools emulator build-tools/37.0.0 ndk/30.0.16248370
    echo
    echo "==> Installazione/aggiornamento Android SDK Platform 37.0 (canale Beta)"
    "$ANDROID_CLI" --sdk="$SDK" sdk install --beta platforms/android-37.0
    echo
    echo "==> Aggiornamento Android SDK Command-line Tools"
    "$ANDROID_CLI" --sdk="$SDK" sdk install cmdline-tools/latest
  elif [ -n "$SDKMANAGER" ]; then
    echo
    echo "AVVISO: Android CLI non trovato; uso sdkmanager legacy, deprecato per la gestione dei pacchetti." >&2
    "$SDKMANAGER" --sdk_root="$SDK" --licenses
    "$SDKMANAGER" --sdk_root="$SDK" --install 'cmdline-tools;latest' 'platform-tools' 'emulator' 'build-tools;37.0.0' 'ndk;30.0.16248370'
    "$SDKMANAGER" --sdk_root="$SDK" --channel=1 --install 'platforms;android-37.0'
  else
    echo "AVVISO: Android CLI e sdkmanager non trovati; SDK/NDK non aggiornati. Installare gli Android SDK Command-line Tools e rilanciare." >&2
  fi
else
  echo
  echo "==> Target Rust iOS"
  if [ "$(uname -m)" = x86_64 ]; then rustup target add --toolchain stable x86_64-apple-ios; else rustup target add --toolchain stable aarch64-apple-ios-sim; fi
  rustup target add --toolchain stable aarch64-apple-ios
fi

echo
echo "Aggiornamento dei componenti gestiti da Ciao-GUI completato."
if [ "$EXTENSION_FAILURES" -ne 0 ]; then
  echo "AVVISO: uno o più aggiornamenti delle estensioni VS Code sono rimasti in sospeso; gli altri componenti sono stati comunque elaborati." >&2
fi
echo
echo "==== Verifica finale ambiente ===="
POSTCHECK_STATUS=0
run_environment_check || POSTCHECK_STATUS=$?
echo "Gli aggiornamenti generali del sistema operativo, Xcode e Visual Studio restano separati."
if [ "$POSTCHECK_STATUS" -ne 0 ]; then echo "ERRORE: la verifica finale ha rilevato errori (codice $POSTCHECK_STATUS)." >&2; exit "$POSTCHECK_STATUS"; fi
\t' read -r EXT VERSION; do
      [ -n "$EXT" ] && [ -n "$VERSION" ] && MARKETPLACE_VERSIONS["$EXT"]="$VERSION"
    done <<< "$MARKETPLACE_OUTPUT"
  else
    echo "AVVISO: Marketplace VS Code non consultabile; non verranno forzati aggiornamenti delle estensioni già installate. $MARKETPLACE_OUTPUT" >&2
  fi

  for EXT in openai.chatgpt rust-lang.rust-analyzer Slint.slint vadimcn.vscode-lldb ms-vscode.wasm-dwarf-debugging; do
    KEY="${EXT,,}"
    INSTALLED_VERSION="${INSTALLED_EXTENSIONS[$KEY]:-}"
    LATEST_VERSION="${MARKETPLACE_VERSIONS[$KEY]:-}"
    if [ -z "$INSTALLED_VERSION" ]; then
      if [ -n "$LATEST_VERSION" ]; then
        echo "==> Installazione $EXT@$LATEST_VERSION (estensione mancante)"
        code --install-extension "$EXT@$LATEST_VERSION" || EXTENSION_FAILURES=1
      else
        echo "==> Installazione $EXT (versione Marketplace non verificata)"
        code --install-extension "$EXT" || EXTENSION_FAILURES=1
      fi
      continue
    fi
    if [ -z "$LATEST_VERSION" ]; then
      echo "$EXT $INSTALLED_VERSION già installata; versione Marketplace non verificabile, aggiornamento saltato."
      continue
    fi
    if extension_version_at_least "$INSTALLED_VERSION" "$LATEST_VERSION"; then
      echo "$EXT $INSTALLED_VERSION è già aggiornata (Marketplace: $LATEST_VERSION): download saltato."
    else
      STATUS=$?
      if [ "$STATUS" -eq 1 ]; then
        echo "==> Aggiornamento $EXT da $INSTALLED_VERSION a $LATEST_VERSION"
        code --install-extension "$EXT@$LATEST_VERSION" || EXTENSION_FAILURES=1
      else
        echo "AVVISO: versione non confrontabile per $EXT (installata: $INSTALLED_VERSION; Marketplace: $LATEST_VERSION); download saltato." >&2
      fi
    fi
  done
else
  echo "AVVISO: CLI code assente; aggiornamento estensioni VS Code saltato." >&2
  EXTENSION_FAILURES=1
fi

if [ "$HOST" = Linux ]; then
  echo
  echo "==> Target Rust Android (ABI comuni: ARM64 e x86_64)"
  rustup target add --toolchain stable aarch64-linux-android x86_64-linux-android
  SDK="${ANDROID_HOME:-}"
  [ -n "$SDK" ] || SDK="${ANDROID_SDK_ROOT:-}"
  [ -n "$SDK" ] || SDK="$HOME/Android/Sdk"
  ANDROID_CLI="$(command -v android 2>/dev/null || true)"
  [ -n "$ANDROID_CLI" ] || [ ! -x "$SDK/cmdline-tools/latest/bin/android" ] || ANDROID_CLI="$SDK/cmdline-tools/latest/bin/android"
  if [ -z "$ANDROID_CLI" ] && [ -d "$SDK/cmdline-tools" ]; then
    ANDROID_CLI="$(find "$SDK/cmdline-tools" -type f -name android -perm /111 -print -quit 2>/dev/null || true)"
  fi
  SDKMANAGER="$(command -v sdkmanager 2>/dev/null || true)"
  [ -n "$SDKMANAGER" ] || [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ] || SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"

  if [ -n "$ANDROID_CLI" ]; then
    echo
    echo "==> Aggiornamento Android CLI"
    "$ANDROID_CLI" update
    echo
    echo "==> Gestione pacchetti tramite Android CLI"
    echo "Il comando sdkmanager --licenses non è necessario con questa CLI."
    echo
    echo "==> Installazione/aggiornamento pacchetti Android stabili"
    "$ANDROID_CLI" --sdk="$SDK" sdk install platform-tools emulator build-tools/37.0.0 ndk/30.0.16248370
    echo
    echo "==> Installazione/aggiornamento Android SDK Platform 37.0 (canale Beta)"
    "$ANDROID_CLI" --sdk="$SDK" sdk install --beta platforms/android-37.0
    echo
    echo "==> Aggiornamento Android SDK Command-line Tools"
    "$ANDROID_CLI" --sdk="$SDK" sdk install cmdline-tools/latest
  elif [ -n "$SDKMANAGER" ]; then
    echo
    echo "AVVISO: Android CLI non trovato; uso sdkmanager legacy, deprecato per la gestione dei pacchetti." >&2
    "$SDKMANAGER" --sdk_root="$SDK" --licenses
    "$SDKMANAGER" --sdk_root="$SDK" --install 'cmdline-tools;latest' 'platform-tools' 'emulator' 'build-tools;37.0.0' 'ndk;30.0.16248370'
    "$SDKMANAGER" --sdk_root="$SDK" --channel=1 --install 'platforms;android-37.0'
  else
    echo "AVVISO: Android CLI e sdkmanager non trovati; SDK/NDK non aggiornati. Installare gli Android SDK Command-line Tools e rilanciare." >&2
  fi
else
  echo
  echo "==> Target Rust iOS"
  if [ "$(uname -m)" = x86_64 ]; then rustup target add --toolchain stable x86_64-apple-ios; else rustup target add --toolchain stable aarch64-apple-ios-sim; fi
  rustup target add --toolchain stable aarch64-apple-ios
fi

echo
echo "Aggiornamento dei componenti gestiti da Ciao-GUI completato."
if [ "$EXTENSION_FAILURES" -ne 0 ]; then
  echo "AVVISO: uno o più aggiornamenti delle estensioni VS Code sono rimasti in sospeso; gli altri componenti sono stati comunque elaborati." >&2
fi
echo
echo "==== Verifica finale ambiente ===="
POSTCHECK_STATUS=0
run_environment_check || POSTCHECK_STATUS=$?
echo "Gli aggiornamenti generali del sistema operativo, Xcode e Visual Studio restano separati."
if [ "$POSTCHECK_STATUS" -ne 0 ]; then echo "ERRORE: la verifica finale ha rilevato errori (codice $POSTCHECK_STATUS)." >&2; exit "$POSTCHECK_STATUS"; fi
