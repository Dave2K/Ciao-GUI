#!/bin/bash

export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin:$HOME/.local/bin:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

cd "$REPO_ROOT" || exit 1

BUILD_ROOT="$(dirname -- "$REPO_ROOT")/$(basename -- "$REPO_ROOT")-build"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/macos}"
mkdir -p "$CARGO_TARGET_DIR" || exit 1

BINARY="$1"
if [ -z "$BINARY" ]; then
    echo "ERRORE: nome binario Cargo mancante"
    exit 1
fi

CARGO_PROFILE_ARGS=()
if [ "$CONFIGURATION" = "Release" ]; then
    CARGO_PROFILE_ARGS+=(--release)
fi

EXECUTABLES=()

# Build only the simulator architecture supported natively by this Mac.
# Xcode can advertise both arm64 and x86_64 even inside an Intel VM;
# trying aarch64-apple-ios-sim there fails unless that Rust target is installed.
if [ "$PLATFORM_NAME" = "iphonesimulator" ]; then
    HOST_ARCH="$(uname -m)"
    case "$HOST_ARCH" in
        arm64) ARCHS="arm64" ;;
        x86_64) ARCHS="x86_64" ;;
        *)
            echo "ERRORE: architettura host non supportata per iOS Simulator: $HOST_ARCH"
            exit 1
            ;;
    esac
    echo "Architettura host macOS: $HOST_ARCH; architettura simulatore selezionata: $ARCHS"
fi

for ARCH in $ARCHS; do
    case "$ARCH" in
        x86_64)
            CARGO_TARGET="x86_64-apple-ios"
            export CFLAGS_x86_64_apple_ios="-target x86_64-apple-ios"
            ;;
        arm64)
            if [ "$PLATFORM_NAME" = "iphonesimulator" ]; then
                CARGO_TARGET="aarch64-apple-ios-sim"
            else
                CARGO_TARGET="aarch64-apple-ios"
            fi
            ;;
        *)
            echo "ERRORE: architettura non supportata: $ARCH"
            exit 1
            ;;
    esac

    echo "Compilazione $BINARY per $CARGO_TARGET"

    cargo build \
        "${CARGO_PROFILE_ARGS[@]}" \
        --manifest-path apps/native/Cargo.toml \
        --target "$CARGO_TARGET" \
        --bin "$BINARY"

    if [ "$?" -ne 0 ]; then
        echo "ERRORE: compilazione Cargo fallita"
        exit 1
    fi

    PROFILE_DIR="debug"
    if [ "$CONFIGURATION" = "Release" ]; then
        PROFILE_DIR="release"
    fi

    EXECUTABLES+=("$CARGO_TARGET_DIR/$CARGO_TARGET/$PROFILE_DIR/$BINARY")
done

OUTPUT="$TARGET_BUILD_DIR/$EXECUTABLE_PATH"
mkdir -p "$(dirname "$OUTPUT")" || exit 1

if [ "${#EXECUTABLES[@]}" -eq 1 ]; then
    cp "${EXECUTABLES[0]}" "$OUTPUT" || {
        echo "ERRORE: copia dell'eseguibile per Xcode fallita"
        exit 1
    }
else
    lipo -create -output "$OUTPUT" "${EXECUTABLES[@]}" || {
        echo "ERRORE: creazione eseguibile universale per Xcode fallita"
        exit 1
    }
fi

echo "Eseguibile iOS creato: $OUTPUT"
