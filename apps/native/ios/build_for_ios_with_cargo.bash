#!/bin/bash
# Script di compilazione richiamato dalla fase postCompile del progetto Xcode.
# Xcode fornisce configurazione, architetture e percorsi dell'app da completare.

export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin:$HOME/.local/bin:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

cd "$REPO_ROOT" || exit 1

BUILD_ROOT="$(dirname -- "$REPO_ROOT")/$(basename -- "$REPO_ROOT")-build"
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/ios/cargo}"
mkdir -p "$CARGO_TARGET_DIR" || exit 1

BINARY="$1"
if [ -z "$BINARY" ]; then
    echo "ERRORE: nome binario Cargo mancante"
    exit 1
fi

case "${CONFIGURATION:-Release}" in
    Release)
        CARGO_PROFILE_ARGS=(--release)
        PROFILE_DIR="release"
        ;;
    Debug)
        CARGO_PROFILE_ARGS=()
        PROFILE_DIR="debug"
        ;;
    *)
        echo "ERRORE: configurazione Xcode non supportata: ${CONFIGURATION}" >&2
        exit 1
        ;;
esac

EXECUTABLES=()

# Per il simulatore usiamo l'architettura nativa del Mac ospite.
# Xcode può elencare sia arm64 sia x86_64 anche dentro una VM Intel; provare
# aarch64-apple-ios-sim su una VM Intel fallirebbe se il target non è installato.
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

# Traduce le architetture Xcode nei target Rust e compila una libreria per ciascuna.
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

    # Il target per iPhone reale (aarch64-apple-ios) è diverso da quello
    # del simulatore e potrebbe non essere ancora presente nella toolchain.
    if ! command -v rustup >/dev/null 2>&1; then
        echo "ERRORE: rustup non trovato nel PATH di Xcode" >&2
        exit 1
    fi
    if ! rustup target list --installed | grep -Fxq "$CARGO_TARGET"; then
        echo "Target Rust $CARGO_TARGET assente: lo installo con rustup."
        rustup target add "$CARGO_TARGET" || {
            echo "ERRORE: installazione del target Rust $CARGO_TARGET fallita" >&2
            exit 1
        }
    fi

    # Il profilo viene scelto nello script iOS-run e arriva qui da Xcode.
    cargo build \
        "${CARGO_PROFILE_ARGS[@]}" \
        --manifest-path apps/native/Cargo.toml \
        --target "$CARGO_TARGET" \
        --bin "$BINARY"

    if [ "$?" -ne 0 ]; then
        echo "ERRORE: compilazione Cargo fallita"
        exit 1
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
