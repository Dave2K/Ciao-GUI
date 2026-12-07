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
    "$BUILD_ROOT/linux/desktop" \
    "$BUILD_ROOT/macos/desktop" \
    "$BUILD_ROOT/windows/desktop" \
    "$BUILD_ROOT/web" \
    "$BUILD_ROOT/android" \
    "$BUILD_ROOT/ios/cargo" \
    "$BUILD_ROOT/ios/xcode"

if [[ -n "${CARGO_TARGET_DIR:-}" ]]; then
    mkdir -p "$CARGO_TARGET_DIR"
fi

echo "Cartelle di build pronte in: $BUILD_ROOT"
echo "Cargo diretto (destinazione predefinita): $BUILD_ROOT/cargo"
echo "Desktop $PLATFORM: $BUILD_ROOT/$PLATFORM/desktop"
echo "Web: $BUILD_ROOT/web"
echo "Android: $BUILD_ROOT/android"
echo "iOS Cargo: $BUILD_ROOT/ios/cargo"
echo "iOS Xcode: $BUILD_ROOT/ios/xcode"
