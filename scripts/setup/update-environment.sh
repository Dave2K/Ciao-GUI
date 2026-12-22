#!/usr/bin/env bash
# Aggiorna i componenti richiesti da Ciao-GUI sull'host corrente.
# Non esegue un aggiornamento generale del sistema operativo.
set -Eeuo pipefail

HOST="$(uname -s)"
case "$HOST" in Linux) HOST_LABEL="Kubuntu/Linux";; Darwin) HOST_LABEL="macOS";; *) echo "Su Windows usare update-environment.ps1" >&2; exit 1;; esac
command -v rustup >/dev/null 2>&1 || { echo "rustup non trovato: installare prima Rust dal sito ufficiale https://rustup.rs/." >&2; exit 1; }
command -v cargo >/dev/null 2>&1 || { echo "Cargo non trovato." >&2; exit 1; }

ROOT="$(cd -- "$(dirname -- "$0")/../.." && pwd -P)"
[ "$(basename "$ROOT")" = "Ciao-GUI" ] || { echo "Root repository inattesa: $ROOT (attesa Ciao-GUI)." >&2; exit 1; }

ok() { echo "[OK] $*"; PASS=$((PASS+1)); }
warn() { echo "[AVVISO] $*"; WARN=$((WARN+1)); }
fail() { echo "[ERRORE] $*"; FAIL=$((FAIL+1)); }
repairable_issue() { if [ "${CHECK_BEFORE_CORRECTIONS:-0}" -eq 1 ]; then warn "$*"; else fail "$*"; fi; }
has() { command -v "$1" >/dev/null 2>&1; }
section() { printf '\n==== %s ====\n' "$*"; }

check_python() {
  section "Python per gli script di test"
  if ! has python3; then
    repairable_issue "Python 3 non trovato nel PATH (richiesto Python 3.11 o superiore)"
    return
  fi
  PYTHON_VERSION="$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))' 2>/dev/null || true)"
  PYTHON_OK="$(python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null && echo yes || echo no)"
  if [ "$PYTHON_OK" = yes ]; then
    ok "Python $PYTHON_VERSION (richiesto >= 3.11)"
  else
    repairable_issue "Python $PYTHON_VERSION: richiesto Python 3.11 o superiore"
  fi
}

check_playwright_browser_state() {
  "$E2E_PYTHON" - <<'PY'
import os
import re
import subprocess
import sys

def run(args):
    result = subprocess.run(args, check=True, capture_output=True, text=True)
    return result.stdout + result.stderr

plan = run([sys.executable, "-m", "playwright", "install", "--dry-run", "chromium"])
expected = list(dict.fromkeys(
    os.path.normpath(path.strip())
    for path in re.findall(r"^\s*Install location:\s*(.+?)\s*$", plan, re.MULTILINE)
))
if not expected:
    raise SystemExit("Playwright --dry-run non ha restituito le directory delle revisioni richieste.")
listing = run([sys.executable, "-m", "playwright", "install", "--list"])
installed = set()
for line in listing.splitlines():
    for candidate in re.findall(r"(/[^\s]+)", line):
        candidate = candidate.rstrip(",;)")
        normalized = os.path.normpath(candidate)
        if os.path.isdir(normalized):
            installed.add(normalized)
missing = [path for path in expected if path not in installed or not os.path.isdir(path)]
for path in missing:
    print(path)
if missing:
    raise SystemExit(1)
print(f"OK: {len(expected)} revisioni/componenti Playwright presenti.")
PY
}

check_playwright() {
  section "Playwright e Chromium per Web E2E"
  [ "$(uname -s)" = Linux ] || { echo "Playwright E2E Web non è un prerequisito per questo host."; return; }
  E2E_VENV="$ROOT/build/linux/web-e2e-venv"
  E2E_PYTHON="$E2E_VENV/bin/python"
  if [ ! -x "$E2E_PYTHON" ]; then
    repairable_issue "Virtualenv E2E non trovato: $E2E_VENV (eseguire la task 30 UPDATE)"
    return
  fi
  PW_VERSION="$("$E2E_PYTHON" -c 'from importlib.metadata import version; print(version("playwright"))' 2>/dev/null || true)"
  if [ -n "$PW_VERSION" ]; then
    ok "Playwright Python $PW_VERSION ($E2E_VENV)"
  else
    repairable_issue "Pacchetto Playwright mancante nel virtualenv E2E (eseguire la task 30 UPDATE)"
    return
  fi
  if BROWSER_STATE="$(check_playwright_browser_state 2>&1)"; then
    ok "$BROWSER_STATE"
  else
    repairable_issue "Revisioni Chromium/Headless Shell/componenti ausiliari Playwright mancanti o non coerenti: $(printf '%s' "$BROWSER_STATE" | tr '\n' ' ')"
  fi
}

check_rust() {
  section "Git, Rust e workspace"
  if has git; then
    ok "$(git --version)"
    if GIT_PREFIX="$(git -C "$ROOT" rev-parse --show-prefix 2>/dev/null)"; then
      [ -z "$GIT_PREFIX" ] && ok "Root Git corretta" || fail "La directory attesa non coincide con la root Git (percorso relativo: $GIT_PREFIX)"
    else
      fail "La directory attesa non appartiene a una repository Git: $ROOT"
    fi
  else
    fail "Git non trovato nel PATH"
  fi
  if [ -f "$ROOT/Cargo.toml" ] && [ -f "$ROOT/Cargo.lock" ]; then
    ok "Cargo.toml e Cargo.lock presenti nella root"
  else
    fail "Cargo.toml o Cargo.lock non trovato nella root del repository"
  fi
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
  PKGS="build-essential pkg-config git curl python3 python3-venv libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev libwayland-dev libxkbcommon-dev libfontconfig-dev openjdk-17-jdk unzip"
  MISSING=""
  for PKG in $PKGS; do
    dpkg-query -W -f='${db:Status-Status}' "$PKG" 2>/dev/null | grep -qx installed || MISSING="$MISSING $PKG"
  done
  [ -z "$MISSING" ] && ok "Pacchetti APT richiesti installati" || repairable_issue "Pacchetti APT mancanti:$MISSING"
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
  if [ -z "$ANDROID_CLI" ]; then
    echo "ERRORE: Android CLI non trovato. Installare il CLI ufficiale Android prima di eseguire UPDATE." >&2
    exit 1
  fi

  echo
  echo "==> Aggiornamento Android CLI"
  "$ANDROID_CLI" update

  # Rispetta il profilo AVD esistente: installa la stessa variante di System Image.
  AVD_NAME="${ANDROID_AVD_NAME:-Medium_Phone_API_37.0}"
  AVD_CONFIG="$HOME/.android/avd/$AVD_NAME.avd/config.ini"
  SYSTEM_IMAGE_REL=""
  if [ -f "$AVD_CONFIG" ]; then
    SYSTEM_IMAGE_REL="$(awk -F= '/^image\.sysdir\.1=/ {gsub(/^[[:space:]]+|[[:space:]]+$/, "", $2); print $2; exit}' "$AVD_CONFIG")"
    SYSTEM_IMAGE_REL="${SYSTEM_IMAGE_REL#"$SDK"/}"
    SYSTEM_IMAGE_REL="${SYSTEM_IMAGE_REL%/}"
  fi
  if [[ "$SYSTEM_IMAGE_REL" == system-images/* ]]; then
    SYSTEM_IMAGE_PACKAGE="${SYSTEM_IMAGE_REL//\//\/}"
  else
    SYSTEM_IMAGE_PACKAGE="system-images/android-37.0/google_apis/x86_64"
  fi

  echo
  echo "==> Inventario Android SDK (installati, aggiornamenti disponibili e canale Beta)"
  SDK_PACKAGE_LIST="$("$ANDROID_CLI" --sdk="$SDK" sdk list --all --beta 2>&1)"
  printf '%s\n' "$SDK_PACKAGE_LIST" | sed 's/^/  /'

  sdk_package_state() {
    local package="$1"
    printf '%s\n' "$SDK_PACKAGE_LIST" | awk -v wanted="$package" '
      /Installed packages:/ { section="installed"; next }
      /Available packages:/ { section="available"; next }
      section == "installed" && $1 == wanted {
        installed=$2
        if ($3 == "->") update=$4
      }
      section == "available" && $1 == wanted { available=$2 }
      END { printf "%s|%s|%s", installed, update, available }
    '
  }

  REQUIRED_SDK_PACKAGES=(
    'cmdline-tools/latest'
    'platform-tools'
    'emulator'
    'platforms/android-37.0'
    'build-tools/37.0.0'
    'ndk/30.0.16248370'
    "$SYSTEM_IMAGE_PACKAGE"
  )
  SDK_PACKAGES_TO_INSTALL=()
  for PACKAGE in "${REQUIRED_SDK_PACKAGES[@]}"; do
    PACKAGE_STATE="$(sdk_package_state "$PACKAGE")"
    INSTALLED_VERSION="${PACKAGE_STATE%%|*}"
    REST="${PACKAGE_STATE#*|}"
    UPDATE_VERSION="${REST%%|*}"
    AVAILABLE_VERSION="${REST#*|}"
    if [ -z "$INSTALLED_VERSION" ]; then
      [ -n "$AVAILABLE_VERSION" ] || { echo "Pacchetto Android non trovato nei repository: $PACKAGE" >&2; exit 1; }
      echo "$PACKAGE assente: installazione necessaria (versione disponibile $AVAILABLE_VERSION)."
      SDK_PACKAGES_TO_INSTALL+=("$PACKAGE")
    elif [ -n "$UPDATE_VERSION" ]; then
      echo "$PACKAGE obsoleto ($INSTALLED_VERSION -> $UPDATE_VERSION): aggiornamento necessario."
      SDK_PACKAGES_TO_INSTALL+=("$PACKAGE")
    else
      echo "$PACKAGE già aggiornato ($INSTALLED_VERSION): download saltato."
    fi
  done
  if [ "${#SDK_PACKAGES_TO_INSTALL[@]}" -gt 0 ]; then
    echo "Pacchetti Android da installare/aggiornare: ${SDK_PACKAGES_TO_INSTALL[*]}"
    "$ANDROID_CLI" --sdk="$SDK" sdk install --beta "${SDK_PACKAGES_TO_INSTALL[@]}"
  else
    echo "SDK Android già conforme: download pacchetti saltato."
  fi
  echo
  echo "==> Target Rust Android già gestiti con controllo preventivo dello stato."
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

  # sdkmanager è l'interfaccia canonica per inventariare e installare i pacchetti SDK.
  # Se manca, usa l'Android CLI già presente soltanto per predisporre Command-line Tools.
  if [ -z "$SDKMANAGER" ] && [ -n "$ANDROID_CLI" ]; then
    echo "sdkmanager assente: predisposizione dei soli Command-line Tools."
    "$ANDROID_CLI" --sdk="$SDK" sdk install cmdline-tools/latest
    [ ! -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ] || SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"
  fi
  if [ -z "$SDKMANAGER" ]; then
    echo "ERRORE: sdkmanager non disponibile; impossibile verificare in modo affidabile lo stato dei pacchetti Android." >&2
    exit 1
  fi

  echo
  echo "==> Inventario pacchetti Android installati"
  "$SDKMANAGER" --sdk_root="$SDK" --licenses
  SDK_PACKAGE_LIST="$("$SDKMANAGER" --sdk_root="$SDK" --list 2>&1)"
  printf '%s\n' "$SDK_PACKAGE_LIST" | sed 's/^/  /'

  sdk_package_version() {
    local package="$1" section="$2"
    printf '%s\n' "$SDK_PACKAGE_LIST" | awk -F'|' -v wanted="$package" -v wanted_section="$section" '
      /Installed packages:/ { current="installed"; next }
      /Available Packages:/ { current="available"; next }
      current == wanted_section && index($0, "|") {
        path=$1; version=$2
        gsub(/^[[:space:]]+|[[:space:]]+$/, "", path)
        gsub(/^[[:space:]]+|[[:space:]]+$/, "", version)
        if (path == wanted) { print version; exit }
      }
    '
  }

  version_is_newer() {
    [ -n "$1" ] && [ -n "$2" ] &&
      [ "$1" != "$2" ] &&
      [ "$(printf '%s\n%s\n' "$1" "$2" | sort -V | tail -n 1)" = "$1" ]
  }

  REQUIRED_SDK_PACKAGES=(
    'cmdline-tools;latest'
    'platform-tools'
    'emulator'
    'platforms;android-37.0'
    'build-tools;37.0.0'
    'ndk;30.0.16248370'
    'system-images;android-37.0;google_apis;x86_64'
  )
  SDK_PACKAGES_TO_INSTALL=()
  for PACKAGE in "${REQUIRED_SDK_PACKAGES[@]}"; do
    INSTALLED_VERSION="$(sdk_package_version "$PACKAGE" installed)"
    AVAILABLE_VERSION="$(sdk_package_version "$PACKAGE" available)"
    if [ -z "$INSTALLED_VERSION" ]; then
      echo "$PACKAGE assente: installazione necessaria."
      SDK_PACKAGES_TO_INSTALL+=("$PACKAGE")
    elif version_is_newer "$AVAILABLE_VERSION" "$INSTALLED_VERSION"; then
      echo "$PACKAGE obsoleto ($INSTALLED_VERSION -> $AVAILABLE_VERSION): aggiornamento necessario."
      SDK_PACKAGES_TO_INSTALL+=("$PACKAGE")
    else
      echo "$PACKAGE già conforme ($INSTALLED_VERSION): download saltato."
    fi
  done
  if [ "${#SDK_PACKAGES_TO_INSTALL[@]}" -gt 0 ]; then
    echo "Pacchetti Android da installare/aggiornare: ${SDK_PACKAGES_TO_INSTALL[*]}"
    "$SDKMANAGER" --sdk_root="$SDK" --channel=1 --install "${SDK_PACKAGES_TO_INSTALL[@]}"
  else
    echo "SDK Android già conforme: download pacchetti saltato."
  fi
  echo
  echo "==> Target Rust Android (solo quelli mancanti)"
  STABLE_TARGETS="$(rustup target list --toolchain stable --installed)"
  MISSING_RUST_TARGETS=()
  for TARGET in aarch64-linux-android x86_64-linux-android; do
    if printf '%s\n' "$STABLE_TARGETS" | grep -Fxq "$TARGET"; then
      echo "Target $TARGET già installato: download saltato."
    else
      MISSING_RUST_TARGETS+=("$TARGET")
    fi
  done
  if [ "${#MISSING_RUST_TARGETS[@]}" -gt 0 ]; then
    rustup target add --toolchain stable "${MISSING_RUST_TARGETS[@]}"
  fi

  echo
  echo "==> Gradle 9.3.1 per Android"
  GRADLE_VERSION="9.3.1"
  GRADLE_SHA256="b266d5ff6b90eada6dc3b20cb090e3731302e553a27c5d3e4df1f0d76beaff06"
  GRADLE_ROOT="$ROOT/build/android/cache/tools/gradle"
  GRADLE_HOME="$GRADLE_ROOT/gradle-$GRADLE_VERSION"
  GRADLE_BIN="$GRADLE_HOME/bin/gradle"
  GRADLE_ARCHIVE="$ROOT/build/android/cache/downloads/gradle-$GRADLE_VERSION-bin.zip"
  if [ -x "$GRADLE_BIN" ] && "$GRADLE_BIN" --version 2>/dev/null | grep -q "Gradle $GRADLE_VERSION"; then
    echo "Gradle $GRADLE_VERSION già installato e verificato: download saltato."
  else
    mkdir -p "$GRADLE_ROOT" "$(dirname "$GRADLE_ARCHIVE")"
    if [ -f "$GRADLE_ARCHIVE" ] && printf '%s  %s\n' "$GRADLE_SHA256" "$GRADLE_ARCHIVE" | sha256sum --check --status; then
      echo "Archivio Gradle $GRADLE_VERSION già presente e verificato: download saltato."
    else
      rm -f "$GRADLE_ARCHIVE" "$GRADLE_ARCHIVE.tmp"
      echo "Download Gradle $GRADLE_VERSION: installazione assente e archivio verificato non disponibile."
      curl --fail --location --retry 3 --connect-timeout 20 \
        "https://services.gradle.org/distributions/gradle-$GRADLE_VERSION-bin.zip" \
        --output "$GRADLE_ARCHIVE.tmp"
      printf '%s  %s\n' "$GRADLE_SHA256" "$GRADLE_ARCHIVE.tmp" | sha256sum --check --status || {
        rm -f "$GRADLE_ARCHIVE.tmp"
        echo "Checksum Gradle non valido." >&2
        exit 1
      }
      mv "$GRADLE_ARCHIVE.tmp" "$GRADLE_ARCHIVE"
    fi
    unzip -q "$GRADLE_ARCHIVE" -d "$GRADLE_ROOT"
  fi
  [ -x "$GRADLE_BIN" ] || { echo "Gradle $GRADLE_VERSION non predisposto correttamente." >&2; exit 1; }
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
CHECK_BEFORE_CORRECTIONS=0
run_environment_check || POSTCHECK_STATUS=$?
echo "Gli aggiornamenti generali del sistema operativo, Xcode e Visual Studio restano separati."
if [ "$POSTCHECK_STATUS" -ne 0 ]; then echo "ERRORE: la verifica finale ha rilevato errori (codice $POSTCHECK_STATUS)." >&2; exit "$POSTCHECK_STATUS"; fi
