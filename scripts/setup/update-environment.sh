#!/usr/bin/env bash
# Aggiorna i componenti richiesti da Ciao-GUI sull'host corrente.
# Non esegue un aggiornamento generale del sistema operativo.
set -Eeuo pipefail

HOST="$(uname -s)"
case "$HOST" in Linux) HOST_LABEL="Kubuntu/Linux";; Darwin) HOST_LABEL="macOS";; *) echo "Su Windows usare update-environment.ps1" >&2; exit 1;; esac
command -v rustup >/dev/null 2>&1 || { echo "rustup non trovato: installare prima Rust dal sito ufficiale https://rustup.rs/." >&2; exit 1; }
command -v cargo >/dev/null 2>&1 || { echo "Cargo non trovato." >&2; exit 1; }

ROOT="$(cd -- "$(dirname -- "$0")/../.." && pwd -P)"
echo
echo "==== Verifica iniziale ambiente (diagnostica, non blocca le correzioni) ===="
PRECHECK_STATUS=0
bash "$ROOT/scripts/check/check-environment.sh" || PRECHECK_STATUS=$?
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
- formule Homebrew Bash (>= 4), XcodeGen e ios-deploy; Python 3 viene verificato ma non installato tramite Homebrew;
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
  for FORMULA in bash xcodegen ios-deploy; do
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
rustup component add --toolchain stable rustfmt clippy
rustup target add --toolchain stable wasm32-unknown-unknown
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

EXTENSION_FAILURES=0
if command -v code >/dev/null 2>&1; then
  echo
  echo "==> Estensioni VS Code"
  INSTALLED_EXTENSIONS="$(code --list-extensions 2>/dev/null || true)"
  for EXT in openai.chatgpt rust-lang.rust-analyzer Slint.slint vadimcn.vscode-lldb ms-vscode.wasm-dwarf-debugging; do
    if grep -Fxiq "$EXT" <<< "$INSTALLED_EXTENSIONS"; then
      echo "Già installata: $EXT"
      continue
    fi
    if code --install-extension "$EXT" --force; then
      echo "Installata: $EXT"
    else
      echo "AVVISO: installazione di $EXT non riuscita; si prosegue con gli altri componenti." >&2
      EXTENSION_FAILURES=1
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
bash "$ROOT/scripts/check/check-environment.sh" || POSTCHECK_STATUS=$?
echo "Gli aggiornamenti generali del sistema operativo, Xcode e Visual Studio restano separati."
if [ "$POSTCHECK_STATUS" -ne 0 ]; then echo "ERRORE: la verifica finale ha rilevato errori (codice $POSTCHECK_STATUS)." >&2; exit "$POSTCHECK_STATUS"; fi
