#!/usr/bin/env bash
# Prepara le directory di build condivise e la configurazione Cargo locale.
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"
PROJECT_NAME="$(basename -- "$REPO_DIR")"
REPO_PARENT="$(dirname -- "$REPO_DIR")"
BUILD_ROOT="$REPO_PARENT/${PROJECT_NAME}-build"

case "$(uname -s)" in
    Linux) PLATFORM="linux" ;;
    Darwin) PLATFORM="macos" ;;
    *) echo "Sistema non supportato: $(uname -s)" >&2; exit 1 ;;
esac

BUILD_DIR="${CARGO_TARGET_DIR:-$BUILD_ROOT/$PLATFORM/desktop}"
# Cargo aggiunge poi una cartella `debug` o `release` sotto questo target-dir.
mkdir -p "$BUILD_ROOT/linux" "$BUILD_ROOT/windows" "$BUILD_ROOT/macos" "$BUILD_DIR"

CONFIG_DIR="$REPO_DIR/.cargo"
CONFIG_FILE="$CONFIG_DIR/config.toml"
mkdir -p "$CONFIG_DIR"

# Aggiorna solo `build.target-dir` nella configurazione locale, conservando
# le altre impostazioni Cargo che potrebbero già essere presenti.
python3 - "$CONFIG_FILE" "$BUILD_DIR" <<'PY'
import json
import pathlib
import re
import sys

config_path = pathlib.Path(sys.argv[1])
target_dir = sys.argv[2]
text = config_path.read_text(encoding="utf-8") if config_path.exists() else ""
lines = text.splitlines()
build_header = re.compile(r"^\s*\[build\]\s*(?:#.*)?$")
section_header = re.compile(r"^\s*\[[^]]+\]\s*(?:#.*)?$")
# Trova la sezione [build]; se manca la crea senza cancellare le altre sezioni.
build_index = next((i for i, line in enumerate(lines) if build_header.match(line)), None)

if build_index is None:
    if lines and lines[-1].strip():
        lines.append("")
    lines.extend(["[build]", "target-dir = " + json.dumps(target_dir)])
else:
    # La sezione termina all'intestazione TOML successiva.
    section_end = next(
        (i for i in range(build_index + 1, len(lines)) if section_header.match(lines[i])),
        len(lines),
    )
    target_line = re.compile(r"^\s*target-dir\s*=")
    existing = next(
        (i for i in range(build_index + 1, section_end) if target_line.match(lines[i])),
        None,
    )
    replacement = "target-dir = " + json.dumps(target_dir)
    if existing is None:
        lines.insert(build_index + 1, replacement)
    else:
        lines[existing] = replacement

config_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
PY

echo "Configurazione Ciao-GUI completata."
echo "Repository: $REPO_DIR"
echo "Build root: $BUILD_ROOT"
echo "Piattaforma: $PLATFORM"
echo "Cargo target-dir: $BUILD_DIR"
