#!/usr/bin/env bash
# Riproduce su Kubuntu il job CI Linux + WebAssembly di GitHub Actions.
# Non installa pacchetti, toolchain o target e non cancella cache esistenti.
set -Eeuo pipefail

fail() {
    echo "ERRORE: $*" >&2
    exit 1
}

require_command() {
    command -v "$1" >/dev/null 2>&1 || fail "Comando '$1' non trovato."
}

[[ "$(uname -s)" == "Linux" ]] || fail "Questo script riproduce il job Linux + WebAssembly e va eseguito su Linux/Kubuntu."

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="${CIAO_BUILD_ROOT:-$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build}"
CI_BUILD_ROOT="${CIAO_CI_BUILD_ROOT:-$BUILD_ROOT/ci}"

# Isola la CI locale dalle cache linux/, web/ e cargo/ usate dalle normali task.
export RUSTUP_TOOLCHAIN="${CIAO_RUST_TOOLCHAIN:-stable}"
export CARGO_TARGET_DIR="${CIAO_CI_TARGET_DIR:-$CI_BUILD_ROOT/cargo}"
export TRUNK_BUILD_DIST="${CIAO_CI_TRUNK_DIST:-$CI_BUILD_ROOT/web-dist}"

for command_name in cargo rustc rustup pkg-config trunk; do
    require_command "$command_name"
done

rustup run "$RUSTUP_TOOLCHAIN" rustc --version >/dev/null 2>&1 || \
    fail "Toolchain Rust '$RUSTUP_TOOLCHAIN' non installata. Installa/seleziona il canale stable usato dalla CI."

if ! rustup target list --installed --toolchain "$RUSTUP_TOOLCHAIN" | \
    grep -Fxq "wasm32-unknown-unknown"; then
    fail "Target wasm32-unknown-unknown non installato per '$RUSTUP_TOOLCHAIN'. Esegui: rustup target add --toolchain $RUSTUP_TOOLCHAIN wasm32-unknown-unknown"
fi

TRUNK_VERSION="$(trunk --version 2>&1)"
[[ "$TRUNK_VERSION" == *"0.22.2"* ]] || \
    fail "La CI usa Trunk 0.22.2, ma è installato '$TRUNK_VERSION'. Allinea Trunk alla versione 0.22.2 indicata nel README."

mkdir -p "$CARGO_TARGET_DIR" "$TRUNK_BUILD_DIST"

cd "$REPO_DIR"
echo "==> CI locale Ciao-GUI: Linux + WebAssembly"
echo "Repository:       $REPO_DIR"
echo "Build root:       $CI_BUILD_ROOT"
echo "CARGO_TARGET_DIR: $CARGO_TARGET_DIR"
echo "Trunk output:     $TRUNK_BUILD_DIST"
echo "Rust:             $(rustup run "$RUSTUP_TOOLCHAIN" rustc --version)"
echo "Cargo:            $(rustup run "$RUSTUP_TOOLCHAIN" cargo --version)"
echo "Trunk:            $TRUNK_VERSION"
echo

echo "==> Test unitari, integrazione e doctest del workspace"
cargo test --locked --workspace

echo
echo "==> Build Native Linux Release"
cargo build --locked --release -p ciao-gui-native

echo
echo "==> Build WebAssembly Release"
cargo build --locked --release -p ciao-gui-web --target wasm32-unknown-unknown

echo
echo "==> Packaging Web Release con Trunk"
(
    cd "$REPO_DIR/apps/web"
    trunk build --release
)

echo
echo "CI locale Linux + WebAssembly completata con successo."
echo "I risultati sono in: $CI_BUILD_ROOT"
echo "I job Windows, macOS, Android e iOS non sono inclusi in questo script."
