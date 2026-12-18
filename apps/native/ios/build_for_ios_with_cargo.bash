#!/bin/bash
# Script di compilazione richiamato dalla fase postCompile del progetto Xcode.
# Xcode fornisce configurazione, architetture e percorsi dell'app da completare.
set -Eeuo pipefail

export PATH="/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.cargo/bin:$HOME/.local/bin:$PATH"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
[[ "$(basename -- "$REPO_ROOT")" == "Ciao-GUI" ]] || { echo "Root repository inattesa: $REPO_ROOT" >&2; exit 1; }

cd "$REPO_ROOT" || exit 1

IOS_CLIENT_ID_FILE="$HOME/Library/Application Support/com.Dave2K.Ciao-GUI/google-drive-ios-client-id"
if [[ -f "$IOS_CLIENT_ID_FILE" ]]; then
    CIAO_GUI_GOOGLE_IOS_CLIENT_ID="$(tr -d '\r\n' < "$IOS_CLIENT_ID_FILE")"
    [[ -n "$CIAO_GUI_GOOGLE_IOS_CLIENT_ID" ]] || {
        echo "ERRORE: il file $IOS_CLIENT_ID_FILE è vuoto." >&2
        exit 1
    }
    export CIAO_GUI_GOOGLE_IOS_CLIENT_ID
fi

if [[ -n "${CIAO_GUI_GOOGLE_IOS_CLIENT_ID:-}" ]]; then
    [[ "$CIAO_GUI_GOOGLE_IOS_CLIENT_ID" != *[[:space:]]* ]] || {
        echo "ERRORE: il Client ID iOS contiene spazi o caratteri non validi." >&2
        exit 1
    }
    [[ "$CIAO_GUI_GOOGLE_IOS_CLIENT_ID" == *.apps.googleusercontent.com ]] || {
        echo "ERRORE: il Client ID iOS non ha il formato Google previsto." >&2
        exit 1
    }
    export CIAO_GUI_GOOGLE_IOS_CLIENT_ID
fi

BUILD_ROOT="$(dirname -- "$REPO_ROOT")/Ciao-GUI-build"
export CARGO_TARGET_DIR="$BUILD_ROOT/macos/ios/cargo"
[[ -d "$CARGO_TARGET_DIR" ]] || { echo "Directory iOS Cargo assente. Esegui prima scripts/setup-build.sh." >&2; exit 1; }
: "${PLATFORM_NAME:?Xcode non ha definito PLATFORM_NAME}"
: "${ARCHS:?Xcode non ha definito ARCHS}"
: "${TARGET_BUILD_DIR:?Xcode non ha definito TARGET_BUILD_DIR}"
: "${EXECUTABLE_PATH:?Xcode non ha definito EXECUTABLE_PATH}"

BINARY="${1:-}"
if [ -z "$BINARY" ]; then
    echo "ERRORE: nome binario Cargo mancante"
    exit 1
fi

CONFIGURATION="${CONFIGURATION:-Release}"
case "$CONFIGURATION" in
    Release)
        PROFILE_DIR="release"
        ;;
    Debug)
        PROFILE_DIR="debug"
        ;;
    *)
        echo "ERRORE: configurazione Xcode non supportata: $CONFIGURATION" >&2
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

    # I target Rust si installano nella configurazione iniziale, non durante la build.
    if ! command -v rustup >/dev/null 2>&1; then
        echo "ERRORE: rustup non trovato nel PATH di Xcode" >&2
        exit 1
    fi
    if ! rustup target list --installed | grep -Fxq "$CARGO_TARGET"; then
        echo "ERRORE: target Rust $CARGO_TARGET assente. Esegui: rustup target add $CARGO_TARGET" >&2
        exit 1
    fi

    # Gli argomenti base sono sempre presenti. Aggiungere --release solo
    # per Release evita di espandere un array vuoto con Bash macOS + set -u.
    CARGO_BUILD_ARGS=(
        --locked
        --manifest-path apps/native/Cargo.toml
        --target "$CARGO_TARGET"
        --bin "$BINARY"
    )
    if [[ "$CONFIGURATION" == "Release" ]]; then
        CARGO_BUILD_ARGS+=(--release)
    fi

    if ! cargo build "${CARGO_BUILD_ARGS[@]}"; then
        echo "ERRORE: compilazione Cargo fallita" >&2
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
