#!/usr/bin/env bash
# Crea la struttura esterna degli artefatti Ciao-GUI senza cancellare o spostare file.
set -Eeuo pipefail

fail() { printf 'ERRORE: %s\n' "$*" >&2; exit 1; }

case "$(uname -s)" in
    Linux) HOST_OS="linux" ;;
    Darwin) HOST_OS="macos" ;;
    *) fail "Sistema non supportato: $(uname -s). Su Windows usa setup-build.ps1." ;;
esac

command -v git >/dev/null 2>&1 || fail "Git non è installato o non è nel PATH."
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(git -C "$SCRIPT_DIR/.." rev-parse --show-toplevel 2>/dev/null)" || fail "La cartella non appartiene a un repository Git."
REPO_DIR="$(cd -- "$REPO_DIR" && pwd -P)"

[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "La root del repository deve chiamarsi Ciao-GUI: $REPO_DIR"
[[ -f "$REPO_DIR/Cargo.toml" && -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.toml o Cargo.lock non trovato nella root del repository."

BUILD_ROOT="$REPO_DIR/build/Ciao-GUI-build"
[[ ! -L "$REPO_DIR/build" ]] || fail "La directory build è un collegamento simbolico: $REPO_DIR/build"
[[ ! -L "$BUILD_ROOT" ]] || fail "La directory di build è un collegamento simbolico: $BUILD_ROOT. Non verrà seguita automaticamente."
if [[ -e "$BUILD_ROOT" && ! -d "$BUILD_ROOT" ]]; then
    fail "Esiste un elemento che non è una directory: $BUILD_ROOT"
fi

ensure_directory() {
    local relative="$1" current="$BUILD_ROOT" part
    local parts=()
    IFS='/' read -r -a parts <<< "$relative"
    for part in "${parts[@]}"; do
        current="$current/$part"
        [[ ! -L "$current" ]] || fail "Collegamento simbolico non previsto: $current"
        if [[ -e "$current" && ! -d "$current" ]]; then
            fail "Il percorso esiste ma non è una directory: $current"
        fi
        mkdir -p -- "$current"
    done
}

# Ogni target ha una radice autonoma. Web resta sotto l'host che lo compila.
while IFS= read -r relative; do
    [[ -n "$relative" ]] && ensure_directory "$relative"
done <<'DIRECTORIES'
linux/native/cargo
linux/native/cargo/debug
linux/native/cargo/release
linux/native/cargo/rust-analyzer
linux/native/logs
linux/web/cargo
linux/web/cargo/debug
linux/web/cargo/release
linux/web/dist
linux/web/logs
windows/native/cargo
windows/native/cargo/debug
windows/native/cargo/release
windows/native/cargo/rust-analyzer
windows/native/logs
windows/web/cargo
windows/web/cargo/debug
windows/web/cargo/release
windows/web/dist
windows/web/logs
macos/native/cargo
macos/native/cargo/debug
macos/native/cargo/release
macos/native/cargo/rust-analyzer
macos/native/app
macos/native/logs
macos/web/cargo
macos/web/cargo/debug
macos/web/cargo/release
macos/web/dist
macos/web/logs
android/cargo
android/cargo/debug
android/cargo/release
android/logs
android/signing
android/gradle/user-home
android/gradle/project-cache
android/gradle/build
android/jniLibs
android/tools/gradle
android/downloads
ios/cargo
ios/cargo/debug
ios/cargo/release
ios/logs
ios/staging
ios/archive
ios/ipa
ios/xcode/project
ios/xcode/DerivedData
DIRECTORIES

# Verifica preventiva: ogni root Cargo deve contenere entrambi i profili.
while IFS= read -r cargo_dir; do
    for profile in debug release; do
        [[ -d "$BUILD_ROOT/$cargo_dir/$profile" ]] || fail "Directory Cargo mancante: $BUILD_ROOT/$cargo_dir/$profile"
    done
done <<'CARGO_PROFILE_DIRECTORIES'
linux/native/cargo
linux/web/cargo
windows/native/cargo
windows/web/cargo
macos/native/cargo
macos/web/cargo
android/cargo
ios/cargo
CARGO_PROFILE_DIRECTORIES

# rust-analyzer dispone di una cache dedicata dentro la directory Cargo Native di ciascun host.
while IFS= read -r analyzer_dir; do
    [[ -d "$BUILD_ROOT/$analyzer_dir" ]] || fail "Directory rust-analyzer mancante: $BUILD_ROOT/$analyzer_dir"
done <<'RUST_ANALYZER_DIRECTORIES'
linux/native/cargo/rust-analyzer
windows/native/cargo/rust-analyzer
macos/native/cargo/rust-analyzer
RUST_ANALYZER_DIRECTORIES

printf '\nStruttura Ciao-GUI-build pronta.\n'
printf 'Repository: %s\nDirectory artefatti: %s\nHost corrente: %s\n' "$REPO_DIR" "$BUILD_ROOT" "$HOST_OS"
printf 'Cargo Native: %s/%s/native/cargo\n' "$BUILD_ROOT" "$HOST_OS"
printf 'Cargo Web: %s/%s/web/cargo\n' "$BUILD_ROOT" "$HOST_OS"
printf 'Log Native %s: %s/%s/native/logs\n' "$HOST_OS" "$BUILD_ROOT" "$HOST_OS"
if [[ "$HOST_OS" == "linux" ]]; then
    printf 'Android target: %s/android\n' "$BUILD_ROOT"
else
    printf 'iOS target: %s/ios\n' "$BUILD_ROOT"
    printf 'DerivedData Xcode: %s/ios/xcode/DerivedData\n' "$BUILD_ROOT"
    printf 'iOS archive: %s/ios/archive\n' "$BUILD_ROOT"
    printf 'iOS IPA: %s/ios/ipa\n' "$BUILD_ROOT"
fi
printf '\nNessun file esistente è stato eliminato, spostato o sovrascritto.\n'
printf 'Eventuali vecchie directory non presenti in questo schema restano intatte ma non sono più usate dai nuovi script.\n'
