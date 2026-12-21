#!/usr/bin/env bash
# Compila e avvia l'app nativa desktop su Linux, registrando l'icona per Wayland/KDE.
set -Eeuo pipefail

fail() { echo "ERRORE: $*" >&2; exit 1; }
[[ "$(uname -s)" == "Linux" ]] || fail "Questo script va eseguito su Linux."
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd -P)"
REPO_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd -P)"
[[ "$(basename -- "$REPO_DIR")" == "Ciao-GUI" ]] || fail "Root repository inattesa: $REPO_DIR"
BUILD_ROOT="$REPO_DIR/build"
CARGO_TARGET_DIR="$BUILD_ROOT/linux/native/cargo"
CIAO_GUI_LOG_DIR=""
[[ -d "$CARGO_TARGET_DIR" ]] || fail "Directory build assente. Esegui prima: bash scripts/setup/setup-build.sh"
[[ -f "$REPO_DIR/Cargo.lock" ]] || fail "Cargo.lock non trovato."

ICON_SOURCE="$REPO_DIR/sources/assets/branding/Robot italiano sorridente in primo piano ritagliato.png"
[[ -f "$ICON_SOURCE" ]] || fail "Icona applicazione non trovata: $ICON_SOURCE"

echo "Profilo di esecuzione:"
echo "  1) Release"
echo "  2) Debug"
read -r -p "Seleziona [1/2] (default 1): " PROFILE_CHOICE
case "${PROFILE_CHOICE:-1}" in
    1) PROFILE_ARGS=(--release); PROFILE_NAME="Release"; PROFILE_DIR="release" ;;
    2) PROFILE_ARGS=(); PROFILE_NAME="Debug"; PROFILE_DIR="debug" ;;
    *) fail "Scelta non valida." ;;
esac
CIAO_GUI_LOG_DIR="$BUILD_ROOT/linux/native/logs/$PROFILE_DIR"
mkdir -p "$CIAO_GUI_LOG_DIR"
export CARGO_TARGET_DIR CIAO_GUI_LOG_DIR

cd "$REPO_DIR"
echo "Compilazione Ciao-GUI Linux ($PROFILE_NAME)"
bash "$SCRIPT_DIR/../build/linux-native-cargo.sh" build --locked "${PROFILE_ARGS[@]}" --package ciao-gui-native --bin ciao-gui
APP_EXECUTABLE="$CARGO_TARGET_DIR/$PROFILE_DIR/ciao-gui"
[[ -x "$APP_EXECUTABLE" ]] || fail "Eseguibile compilato non trovato: $APP_EXECUTABLE"

# Su Wayland KDE associa ogni finestra a una desktop entry il cui ID
# (nome del file senza .desktop) coincide con l'XDG app_id "ciao-gui".
# Icon accetta un percorso assoluto secondo la Desktop Entry Specification.
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
APPLICATIONS_DIR="$DATA_HOME/applications"
DESKTOP_ENTRY="$APPLICATIONS_DIR/ciao-gui.desktop"
mkdir -p "$APPLICATIONS_DIR"

# Le virgolette proteggono gli eventuali spazi nel percorso dell'eseguibile.
desktop_exec_arg() {
    local value="$1"
    value="$(printf '%s' "$value" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g' -e 's/`/\\`/g' -e 's/\$/\\$/g')"
    printf '"%s"' "$value"
}

EXEC_VALUE="$(desktop_exec_arg "$APP_EXECUTABLE")"
cat > "$DESKTOP_ENTRY" <<DESKTOP
[Desktop Entry]
Version=1.0
Type=Application
Name=Ciao-GUI
Comment=Applicazione Ciao-GUI
Exec=$EXEC_VALUE
Icon=$ICON_SOURCE
Terminal=false
StartupNotify=true
StartupWMClass=ciao-gui
Categories=Utility;Development;
DESKTOP

if command -v desktop-file-validate >/dev/null 2>&1; then
    desktop-file-validate "$DESKTOP_ENTRY" || fail "La desktop entry generata non è valida: $DESKTOP_ENTRY"
fi

# Aggiorna la cache delle applicazioni KDE, quando disponibile.
if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || echo "AVVISO: aggiornamento cache KDE non riuscito; la desktop entry è stata comunque installata."
elif command -v kbuildsycoca5 >/dev/null 2>&1; then
    kbuildsycoca5 --noincremental >/dev/null 2>&1 || echo "AVVISO: aggiornamento cache KDE non riuscito; la desktop entry è stata comunque installata."
fi

echo "Desktop entry Wayland/KDE: $DESKTOP_ENTRY"
echo "Icona: $ICON_SOURCE"
echo "XDG app_id: ciao-gui"
echo "Avvio Ciao-GUI Linux ($PROFILE_NAME)"
"$APP_EXECUTABLE"
