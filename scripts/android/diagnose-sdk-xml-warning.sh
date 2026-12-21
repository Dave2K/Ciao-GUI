#!/usr/bin/env bash
# Diagnostica completa e non distruttiva del warning Android SDK XML version 4.
set -Eeuo pipefail

ROOT="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$ROOT"
STAMP="$(date +%Y%m%d-%H%M%S)"
OUT="$ROOT/tmp/android-sdk-xml-warning-$STAMP.txt"
SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-$HOME/Android/Sdk}}"
mkdir -p "$(dirname "$OUT")"
exec 3>&1
exec > >(tee "$OUT") 2>&1

section() { printf '\n\n========== %s ==========\n' "$1"; }
run() {
  printf '\n$'; printf ' %q' "$@"; printf '\n'
  "$@" 2>&1 || printf '[exit=%s]\n' "$?"
}
show_file() {
  local f="$1"
  if [[ -f "$f" ]]; then
    printf '\n--- %s ---\n' "$f"
    sed -n '1,240p' "$f"
  fi
}

section "IDENTIFICAZIONE"
printf 'Data: '; date --iso-8601=seconds
printf 'Host: '; hostnamectl 2>/dev/null | sed -n '1,8p' || hostname
printf 'Kernel: '; uname -a
printf 'Repository: %s\n' "$ROOT"
printf 'Branch/commit: '; git branch --show-current; git rev-parse HEAD
printf 'Working tree: '; git status --short
printf 'SDK selezionato: %s\n' "$SDK"
printf 'ANDROID_HOME=%s\nANDROID_SDK_ROOT=%s\nANDROID_NDK_HOME=%s\nANDROID_NDK_ROOT=%s\n' "${ANDROID_HOME-}" "${ANDROID_SDK_ROOT-}" "${ANDROID_NDK_HOME-}" "${ANDROID_NDK_ROOT-}"

section "STRUMENTI HOST"
run bash --version
run java -version
run javac -version
run python3 --version
run git --version
if command -v adb >/dev/null 2>&1; then run adb version; fi
if command -v sdkmanager >/dev/null 2>&1; then run sdkmanager --version; fi
if [[ -x "$SDK/cmdline-tools/latest/bin/android" ]]; then run "$SDK/cmdline-tools/latest/bin/android" --version; fi
if [[ -x "$SDK/cmdline-tools/latest/bin/sdkmanager" ]]; then run "$SDK/cmdline-tools/latest/bin/sdkmanager" --version; fi

section "CONFIGURAZIONE ANDROID/GRADLE DEL REPOSITORY"
for f in \
  sources/apps/native/android/settings.gradle \
  sources/apps/native/android/settings.gradle.kts \
  sources/apps/native/android/build.gradle \
  sources/apps/native/android/build.gradle.kts \
  sources/apps/native/android/gradle.properties \
  sources/apps/native/android/gradle/wrapper/gradle-wrapper.properties \
  sources/apps/native/android/app/build.gradle \
  sources/apps/native/android/app/build.gradle.kts \
  docs/development/toolchains.md \
  scripts/androidOS-run.sh; do show_file "$f"; done

section "VERSIONI E PACCHETTI SDK INSTALLATI"
if [[ -d "$SDK" ]]; then
  for f in "$SDK"/cmdline-tools/*/source.properties "$SDK"/build-tools/*/source.properties "$SDK"/platforms/*/source.properties "$SDK"/ndk/*/source.properties "$SDK"/platform-tools/source.properties "$SDK"/emulator/source.properties; do
    [[ -f "$f" ]] || continue
    printf '\n--- %s ---\n' "$f"
    grep -E '^(Pkg.Desc|Pkg.Revision|Pkg.Path|Pkg.Version|AndroidVersion.ApiLevel|AndroidVersion.ExtensionLevel)=' "$f" || true
  done
  printf '\n--- package.xml: intestazioni e attributi schema ---\n'
  find "$SDK" -type f -name package.xml -print0 2>/dev/null |
    while IFS= read -r -d '' f; do
      printf '\nFILE %s\n' "$f"
      head -n 8 "$f" | tr '\n' ' '
      printf '\n'
      grep -m 4 -E 'xmlns(:[A-Za-z0-9_-]+)?=|schemaVersion=|<localPackage|<repository' "$f" 2>/dev/null || true
    done
  printf '\n--- XML con dichiarazioni esplicite version/schemaVersion 4 ---\n'
  find "$SDK" -type f -name '*.xml' -print0 2>/dev/null |
    while IFS= read -r -d '' f; do
      if grep -IqE '(schemaVersion|version)[[:space:]]*=[[:space:]]*["'"'"']4([."'"'"'][^[:space:]]*)?["'"'"']' "$f" 2>/dev/null; then
        printf '\nFILE %s\n' "$f"
        grep -n -m 8 -E 'schemaVersion|version[[:space:]]*=' "$f" 2>/dev/null || true
      fi
    done
else
  echo "SDK directory non trovata."
fi

section "METADATI SDK FUORI DALLA DIRECTORY PRINCIPALE"
for d in "$HOME/.android" "$HOME/.gradle/caches" "$HOME/.cache/Google/AndroidStudio" "$HOME/.config/Google"; do
  [[ -d "$d" ]] || continue
  echo "--- $d ---"
  find "$d" -maxdepth 4 -type f \( -name package.xml -o -name source.properties -o -name '*.xml' \) -printf '%p\n' 2>/dev/null | head -n 250
done

section "VERSIONI AGP E LIBRERIE ANDROID GRADLE CACHATE"
find "$HOME/.gradle/caches/modules-2/files-2.1/com.android.tools.build/gradle" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' 2>/dev/null | sort -V || true
find "$ROOT/build/android/cache" -maxdepth 5 -type f \( -name 'gradle-*.zip' -o -name 'gradle-wrapper.properties' \) -printf '%p\n' 2>/dev/null | head -n 100

section "LOG BUILD ANDROID: CONTESTO DEL WARNING"
find "$ROOT/build/android/logs" -type f \( -iname '*gradle*.log' -o -iname '*android*.log' \) -print0 2>/dev/null |
  while IFS= read -r -d '' f; do
    if grep -qiE 'SDK processing|SDK XML|Unable to strip|assemble(Debug|Release)' "$f"; then
      printf '\n--- %s ---\n' "$f"
      grep -ni -B 18 -A 24 -E 'SDK processing|SDK XML|Unable to strip|assemble(Debug|Release)' "$f" | head -n 220
    fi
  done

section "RICERCA DEL MESSAGGIO NEI LOG LOCALI"
for d in "$ROOT/build/android" "$HOME/.gradle/daemon" "$HOME/.android"; do
  [[ -d "$d" ]] || continue
  grep -RIl --exclude='*.jar' --exclude='*.class' -E 'SDK processing|only understands SDK XML versions' "$d" 2>/dev/null |
    head -n 100 |
    while IFS= read -r f; do
      echo "--- $f ---"
      grep -n -B 5 -A 8 -E 'SDK processing|only understands SDK XML versions' "$f" 2>/dev/null | head -n 60 || true
    done
done

section "INSTALLAZIONI ANDROID STUDIO RILEVABILI"
for d in /opt/android-studio /usr/local/android-studio "$HOME/android-studio" "$HOME/.local/share/Google"; do
  [[ -e "$d" ]] || continue
  echo "--- $d ---"
  find "$d" -maxdepth 4 -type f \( -name product-info.json -o -name build.txt -o -name source.properties \) -print 2>/dev/null | head -n 40
  find "$d" -maxdepth 5 -type f -name product-info.json -print0 2>/dev/null |
    while IFS= read -r -d '' f; do echo "--- $f"; grep -E -m 12 '"(name|version|buildNumber|productCode)"' "$f" || true; done
done

section "RIEPILOGO FILE XML SDK (CONTEGGIO E DIMENSIONI)"
if [[ -d "$SDK" ]]; then
  printf 'XML totali: '; find "$SDK" -type f -name '*.xml' 2>/dev/null | wc -l
  du -sh "$SDK" 2>/dev/null || true
fi

section "FINE REPORT"
echo "Report completo: $OUT"
echo "Nessuna configurazione o componente è stato modificato."

# Mostra il report completo nel terminale, senza riversarlo nuovamente nel file.
exec 1>&3 2>&1
clear
cat "$OUT"
