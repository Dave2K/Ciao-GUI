#!/usr/bin/env bash
# Predispone le directory locali di build senza compilare, avviare o cancellare file.
set -Eeuo pipefail
fail() { printf 'ERRORE: %s\n' "$*" >&2; exit 1; }
case "$(uname -s)" in Linux|Darwin) ;; *) fail "Sistema non supportato: usare setup-build.ps1 su Windows.";; esac
command -v git >/dev/null 2>&1 || fail "Git non è installato o non è nel PATH."
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(git -C "$SCRIPT_DIR/.." rev-parse --show-toplevel 2>/dev/null)" || fail "La cartella non appartiene a un repository Git."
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
# Prima prepara logs, cache e artifacts; il target Cargo viene creato per ultimo.
while IFS= read -r relative; do [[ -n "$relative" ]] && ensure_directory "$relative"; done <<'DIRS'
logs/linux/native
logs/windows/native
logs/macos/native
logs/linux/web
logs/windows/web
logs/macos/web
logs/android
logs/ios
cache/android/tools/gradle
cache/android/downloads
cache/android/gradle/user-home
cache/android/gradle/project-cache
cache/android/signing
cache/ios/xcode/DerivedData
cache/ios/staging
artifacts/linux/web/dist
artifacts/windows/web/dist
artifacts/macos/web/dist
artifacts/macos/native/app
artifacts/android/gradle/build
artifacts/android/jniLibs
artifacts/ios/xcode/project
artifacts/ios/archive
artifacts/ios/ipa
target
target/debug
target/release
target/rust-analyzer
DIRS
printf '\nStruttura build pronta.\nRepository: %s\nTarget Cargo: %s\nLog: %s\nCache: %s\nArtefatti: %s\n' "$REPO_DIR" "$BUILD_ROOT/target" "$BUILD_ROOT/logs" "$BUILD_ROOT/cache" "$BUILD_ROOT/artifacts"
printf 'Solo directory predisposte: nessuna build, nessun run, nessun file rimosso o spostato.\n'
