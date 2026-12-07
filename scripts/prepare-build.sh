#!/usr/bin/env bash
# Crea le cartelle di appoggio. Non serve eseguirlo prima delle build:
# Cargo usa già .cargo/config.toml e gli script di avvio impostano il target-dir per OS.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
BUILD_ROOT="$(dirname -- "$REPO_DIR")/${PROJECT_NAME}-build"

case "$(uname -s)" in
    Linux) PLATFORM="linux" ;;
    Darwin) PLATFORM="macos" ;;
    *) echo "Sistema non supportato: $(uname -s)" >&2; exit 1 ;;
esac

mkdir -p \
    "$BUILD_ROOT/cargo" \
    "$BUILD_ROOT/rust-analyzer" \
    "$BUILD_ROOT/linux/desktop" \
    "$BUILD_ROOT/windows/desktop" \
    "$BUILD_ROOT/macos/desktop"

if [[ -n "${CARGO_TARGET_DIR:-}" ]]; then
    mkdir -p "$CARGO_TARGET_DIR"
fi

echo "Cartelle di build pronte in: $BUILD_ROOT"
echo "Cargo diretto: $BUILD_ROOT/cargo"
echo "Avvio $PLATFORM: $BUILD_ROOT/$PLATFORM/desktop"
