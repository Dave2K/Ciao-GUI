#!/usr/bin/env bash
# Predispone le directory locali di build senza compilare, avviare o cancellare file.
set -Eeuo pipefail
# Cronometra l'intero script, anche in caso di errore.
SECONDS=0
report_startup_duration() {
  local status=$?
  printf '[CIAO-GUI STARTUP] Durata [Preparazione directory build]: %d s (exit %d)\n' "$SECONDS" "$status"
}
trap report_startup_duration EXIT

printf '\n=========================================\n'
printf ' CIAO-GUI WORKSPACE STARTUP | STEP 2/2\n'
printf ' VS CODE folderOpen -> setup-build script\n'
printf '=========================================\n'
fail() { printf 'ERRORE: %s\n' "$*" >&2; exit 1; }
case "$(uname -s)" in Linux|Darwin) ;; *) fail "Sistema non supportato: usare setup-build.ps1 su Windows.";; esac
command -v git >/dev/null 2>&1 || fail "Git non è installato o non è nel PATH."
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(git -C "$SCRIPT_DIR/../.." rev-parse --show-toplevel 2>/dev/null)" || fail "La cartella non appartiene a un repository Git."
REPO_DIR="$(cd -- "$REPO_DIR" && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
[[ -f "$REPO_DIR/Cargo.toml" && -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.toml o Cargo.lock non trovato."
BUILD_ROOT="$REPO_DIR/build"
[[ ! -L "$BUILD_ROOT" ]] || fail "La directory build è un collegamento simbolico: $BUILD_ROOT"
if [[ -e "$BUILD_ROOT" && ! -d "$BUILD_ROOT" ]]; then fail "build esiste ma non è una directory: $BUILD_ROOT"; fi
ensure_directory() {
  local current="$BUILD_ROOT" part relative="$1"
  local parts=()
  IFS='/' read -r -a parts <<< "$relative"
  for part in "${parts[@]}"; do
    current="$current/$part"
    [[ ! -L "$current" ]] || fail "Collegamento simbolico non previsto: $current"
    [[ ! -e "$current" || -d "$current" ]] || fail "Il percorso non è una directory: $current"
    mkdir -p -- "$current"
  done
}
# Prepara le directory isolate per piattaforma, componente e profilo.
while IFS= read -r relative; do [[ -n "$relative" ]] && ensure_directory "$relative"; done <<'DIRS'
linux/native/cargo/debug
linux/native/cargo/release
linux/native/cargo/rust-analyzer
linux/native/logs/debug
linux/native/logs/release
linux/native/artifacts
linux/native/cache
linux/native/temp
linux/web/cargo/debug
linux/web/cargo/release
linux/web/logs/debug
linux/web/logs/release
linux/web/artifacts/dist
linux/web/cache
linux/web/temp
macos/native/cargo/debug
macos/native/cargo/release
macos/native/cargo/rust-analyzer
macos/native/logs/debug
macos/native/logs/release
macos/native/artifacts/app
macos/native/cache
macos/native/temp
macos/web/cargo/debug
macos/web/cargo/release
macos/web/logs/debug
macos/web/logs/release
macos/web/artifacts/dist
macos/web/cache
macos/web/temp
windows/native/cargo/debug
windows/native/cargo/release
windows/native/cargo/rust-analyzer
windows/native/logs/debug
windows/native/logs/release
windows/native/artifacts
windows/native/cache
windows/native/temp
windows/web/cargo/debug
windows/web/cargo/release
windows/web/logs/debug
windows/web/logs/release
windows/web/artifacts/dist
windows/web/cache
windows/web/temp
android/cargo/debug
android/cargo/release
android/logs/debug
android/logs/release
android/artifacts/apk
android/artifacts/aab
android/artifacts/jniLibs
android/gradle/build
android/cache/tools/gradle
android/cache/downloads
android/cache/gradle/user-home
android/cache/gradle/project-cache
android/cache/signing
android/temp
ios/cargo/debug
ios/cargo/release
ios/logs/debug
ios/logs/release
ios/artifacts/app
ios/artifacts/archive
ios/artifacts/ipa
ios/xcode/project
ios/xcode/DerivedData
ios/cache
ios/temp
DIRS
printf '\nStruttura build pronta.\nRepository: %s\nPiattaforme: linux, macos, windows, android, ios\n' "$REPO_DIR"
printf 'Solo directory predisposte: nessuna build, nessun run, nessun file rimosso o spostato.\n'
printf '[CIAO-GUI STARTUP] STEP 2/2 COMPLETATO\n'
printf ' CIAO-GUI WORKSPACE STARTUP COMPLETATO\n'
