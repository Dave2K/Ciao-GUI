#!/usr/bin/env python3
"""Raccolta non distruttiva di evidenze per il warning Android SDK XML v4."""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence


ROOT = Path(__file__).resolve().parents[2]
WARNING_RE = re.compile(r"SDK processing|only understands SDK XML versions|SDK XML|Unable to strip|assemble(Debug|Release)", re.I)
SCHEMA_RE = re.compile(r"(schemaVersion|version)\s*=\s*[\"']4(?:[.\"'][^\s]*)?[\"']", re.I)
METADATA_RE = re.compile(r"xmlns(?::[A-Za-z0-9_-]+)?=|schemaVersion=|<localPackage|<repository")
VERSION_RE = re.compile(r'"(name|version|buildNumber|productCode)"\s*:\s*"([^"]+)"')
MAX_LOG_FILE_BYTES = 2 * 1024 * 1024
MAX_GRADLE_DAEMON_LOGS = 20


class Reporter:
    """Scrive il report completo e mantiene conciso l'output del terminale."""

    def __init__(self, path: Path, verbose: bool = False) -> None:
        self.path = path
        self.verbose = verbose
        self.section_count = 0
        self.stream = path.open("w", encoding="utf-8", errors="replace")

    def write(self, value: str = "") -> None:
        if self.verbose:
            print(value, flush=True)
        self.stream.write(value + "\n")
        self.stream.flush()

    def section(self, title: str) -> None:
        header = f"\n\n========== {title} =========="
        self.stream.write(header + "\n")
        self.stream.flush()
        if self.verbose:
            print(header, flush=True)
        else:
            self.section_count += 1
            print(f"[{self.section_count:02d}] {title}", flush=True)

    def close(self) -> None:
        self.stream.close()


def command_output(command: Sequence[str], timeout: int = 30) -> tuple[int, str]:
    """Esegue un comando senza shell e restituisce codice e output combinato."""
    try:
        result = subprocess.run(
            list(command), text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, check=False, timeout=timeout,
        )
        return result.returncode, result.stdout.rstrip()
    except FileNotFoundError:
        return 127, f"Comando non trovato: {command[0]}"
    except subprocess.TimeoutExpired as error:
        output = error.stdout or ""
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        return 124, f"{output}\nTimeout dopo {timeout}s".strip()
    except OSError as error:
        return 126, f"Errore di esecuzione: {error}"


def run(reporter: Reporter, command: Sequence[str], timeout: int = 30) -> None:
    reporter.write("\n$ " + " ".join(str(part) for part in command))
    code, output = command_output(command, timeout)
    if output:
        for line in output.splitlines():
            reporter.write(line)
    if code:
        reporter.write(f"[exit={code}]")


def section(reporter: Reporter, title: str) -> None:
    reporter.section(title)


def read_text(path: Path, limit: int = 240) -> str:
    try:
        return "\n".join(path.read_text(encoding="utf-8", errors="replace").splitlines()[:limit])
    except OSError:
        return ""


def show_file(reporter: Reporter, path: Path) -> None:
    if path.is_file():
        reporter.write(f"\n--- {path} ---")
        for line in read_text(path).splitlines():
            reporter.write(line)


def iter_files(directory: Path, pattern: str, limit: int | None = None) -> Iterable[Path]:
    if not directory.is_dir():
        return
    count = 0
    try:
        for path in directory.rglob(pattern):
            if not path.is_file():
                continue
            yield path
            count += 1
            if limit is not None and count >= limit:
                break
    except OSError:
        return


def iter_gradle_daemon_logs(
    root: Path,
    home: Path,
    limit: int = MAX_GRADLE_DAEMON_LOGS,
) -> Iterable[Path]:
    """Elenca soltanto i log daemon nelle directory Gradle note, senza scansioni ricorsive."""
    if limit <= 0:
        return
    directories = (
        root / "build/android/cache/gradle/user-home/daemon",
        home / ".gradle/daemon",
    )
    seen: set[Path] = set()
    count = 0
    for directory in directories:
        try:
            version_directories = sorted(
                (path for path in directory.iterdir() if path.is_dir()),
                key=lambda path: path.name,
            )
        except OSError:
            continue
        for version_directory in version_directories:
            try:
                candidates = sorted(version_directory.glob("daemon-*.out.log"))
            except OSError:
                continue
            for path in candidates:
                if not path.is_file() or path in seen:
                    continue
                seen.add(path)
                yield path
                count += 1
                if count >= limit:
                    return


def grep_file(
    path: Path,
    expression: re.Pattern[str],
    before: int,
    after: int,
    limit: int,
    max_bytes: int | None = MAX_LOG_FILE_BYTES,
) -> list[str]:
    """Cerca nel prefisso limitato del file, senza caricarlo interamente in memoria."""
    try:
        with path.open("rb") as stream:
            content = stream.read() if max_bytes is None else stream.read(max_bytes + 1)
    except OSError:
        return []
    truncated = max_bytes is not None and len(content) > max_bytes
    if truncated:
        content = content[:max_bytes]
    lines = content.decode("utf-8", errors="replace").splitlines()
    matches: list[str] = []
    selected: set[int] = set()
    for index, line in enumerate(lines):
        if expression.search(line):
            selected.update(range(max(0, index - before), min(len(lines), index + after + 1)))
            if len(selected) >= limit:
                break
    for index in sorted(selected)[:limit]:
        matches.append(f"{index + 1}: {lines[index]}")
    if truncated and matches:
        matches.append(f"[contenuto limitato ai primi {max_bytes} byte]")
    return matches


def collect(reporter: Reporter, root: Path, home: Path, sdk: Path) -> None:
    section(reporter, "IDENTIFICAZIONE")
    reporter.write(f"Data: {datetime.now().astimezone().isoformat(timespec='seconds')}")
    code, output = command_output(["hostnamectl"], timeout=10)
    reporter.write("Host: " + (output.splitlines()[0] if code == 0 and output else platform.node()))
    run(reporter, ["uname", "-a"])
    reporter.write(f"Repository: {root}")
    run(reporter, ["git", "-C", str(root), "branch", "--show-current"])
    run(reporter, ["git", "-C", str(root), "rev-parse", "HEAD"])
    run(reporter, ["git", "-C", str(root), "status", "--short"])
    reporter.write(f"SDK selezionato: {sdk}")
    for name in ("ANDROID_HOME", "ANDROID_SDK_ROOT", "ANDROID_NDK_HOME", "ANDROID_NDK_ROOT"):
        reporter.write(f"{name}={os.environ.get(name, '')}")

    section(reporter, "STRUMENTI HOST")
    commands = [
        ["python3", "--version"], ["java", "-version"], ["javac", "-version"],
        ["python3", "--version"], ["git", "--version"],
    ]
    for command in commands:
        run(reporter, command)
    for name in ("adb", "sdkmanager"):
        executable = shutil.which(name)
        if executable:
            run(reporter, [executable, "version" if name == "adb" else "--version"])
    for name in ("android", "sdkmanager"):
        executable = sdk / "cmdline-tools" / "latest" / "bin" / name
        if executable.is_file():
            run(reporter, [str(executable), "--version"])

    section(reporter, "CONFIGURAZIONE ANDROID/GRADLE DEL REPOSITORY")
    for relative in (
        "sources/apps/native/android/settings.gradle",
        "sources/apps/native/android/settings.gradle.kts",
        "sources/apps/native/android/build.gradle",
        "sources/apps/native/android/build.gradle.kts",
        "sources/apps/native/android/gradle.properties",
        "sources/apps/native/android/gradle/wrapper/gradle-wrapper.properties",
        "sources/apps/native/android/app/build.gradle",
        "sources/apps/native/android/app/build.gradle.kts",
        "docs/development/toolchains.md",
        "scripts/run/run-androidOS.py",
    ):
        show_file(reporter, root / relative)

    section(reporter, "VERSIONI E PACCHETTI SDK INSTALLATI")
    if sdk.is_dir():
        metadata = (
            list(iter_files(sdk / "cmdline-tools", "source.properties"))
            + list(iter_files(sdk / "build-tools", "source.properties"))
            + list(iter_files(sdk / "platforms", "source.properties"))
            + list(iter_files(sdk / "ndk", "source.properties"))
        )
        for path in metadata:
            reporter.write(f"\n--- {path} ---")
            for line in read_text(path).splitlines():
                if re.match(r"^(Pkg\.(Desc|Revision|Path|Version)|AndroidVersion\.(ApiLevel|ExtensionLevel))=", line):
                    reporter.write(line)
        for directory in (sdk / "platform-tools", sdk / "emulator"):
            path = directory / "source.properties"
            if path.is_file():
                reporter.write(f"\n--- {path} ---")
                for line in read_text(path).splitlines():
                    if re.match(r"^(Pkg\.(Desc|Revision|Path|Version)|AndroidVersion\.(ApiLevel|ExtensionLevel))=", line):
                        reporter.write(line)

        reporter.write("\n--- package.xml: intestazioni e attributi schema ---")
        for path in iter_files(sdk, "package.xml", limit=10000):
            lines = read_text(path, 8).replace("\n", " ")
            reporter.write(f"\nFILE {path}")
            reporter.write(lines)
            metadata_lines = 0
            for line in read_text(path, 40).splitlines():
                if METADATA_RE.search(line):
                    reporter.write(line)
                    metadata_lines += 1
                    if metadata_lines >= 4:
                        break

        reporter.write("\n--- XML con dichiarazioni esplicite version/schemaVersion 4 ---")
        for path in iter_files(sdk, "*.xml", limit=50000):
            matches = grep_file(path, SCHEMA_RE, 0, 0, 8)
            if matches:
                reporter.write(f"\nFILE {path}")
                for line in matches:
                    reporter.write(line)
    else:
        reporter.write("SDK directory non trovata.")

    section(reporter, "METADATI SDK FUORI DALLA DIRECTORY PRINCIPALE")
    for directory in (home / ".android", home / ".gradle/caches", home / ".cache/Google/AndroidStudio", home / ".config/Google"):
        if not directory.is_dir():
            continue
        reporter.write(f"--- {directory} ---")
        for path in iter_files(directory, "package.xml", limit=250):
            reporter.write(str(path))
        for path in iter_files(directory, "source.properties", limit=250):
            reporter.write(str(path))
        for path in iter_files(directory, "*.xml", limit=250):
            reporter.write(str(path))

    section(reporter, "VERSIONI AGP E LIBRERIE ANDROID GRADLE CACHATE")
    agp = home / ".gradle/caches/modules-2/files-2.1/com.android.tools.build/gradle"
    if agp.is_dir():
        for path in sorted((p for p in agp.iterdir() if p.is_dir()), key=lambda p: p.name):
            reporter.write(path.name)
    gradle_cache = root / "build/android/cache"
    for path in iter_files(gradle_cache, "gradle-*.zip", limit=100):
        reporter.write(str(path))
    for path in iter_files(gradle_cache, "gradle-wrapper.properties", limit=100):
        reporter.write(str(path))

    section(reporter, "LOG BUILD ANDROID: CONTESTO DEL WARNING")
    for path in iter_files(root / "build/android/logs", "*.log", limit=100):
        matches = grep_file(path, WARNING_RE, 18, 24, 220)
        if matches:
            reporter.write(f"\n--- {path} ---")
            for line in matches:
                reporter.write(line)

    section(reporter, "LOG DEMON GRADLE: RICERCA MIRATA DEL WARNING")
    expression = re.compile(r"SDK processing|only understands SDK XML versions", re.I)
    daemon_logs = list(iter_gradle_daemon_logs(root, home))
    reporter.write(
        f"Log daemon selezionati: {len(daemon_logs)} "
        f"(massimo {MAX_GRADLE_DAEMON_LOGS}; {MAX_LOG_FILE_BYTES} byte per file)"
    )
    for path in daemon_logs:
        matches = grep_file(path, expression, 3, 5, 60)
        if matches:
            reporter.write(f"--- {path} ---")
            for line in matches:
                reporter.write(line)

    section(reporter, "INSTALLAZIONI ANDROID STUDIO RILEVABILI")
    for directory in (Path("/opt/android-studio"), Path("/usr/local/android-studio"), home / "android-studio", home / ".local/share/Google"):
        if not directory.exists():
            continue
        reporter.write(f"--- {directory} ---")
        metadata_paths = []
        for name in ("product-info.json", "build.txt", "source.properties"):
            metadata_paths.extend(iter_files(directory, name, limit=40))
        for path in metadata_paths:
            reporter.write(str(path))
            if path.name == "product-info.json":
                for line in read_text(path, 200).splitlines():
                    match = VERSION_RE.search(line)
                    if match:
                        reporter.write(f"{match.group(1)}: {match.group(2)}")

    section(reporter, "RIEPILOGO FILE XML SDK (CONTEGGIO E DIMENSIONI)")
    if sdk.is_dir():
        xml_count = sum(1 for _ in iter_files(sdk, "*.xml"))
        reporter.write(f"XML totali: {xml_count}")
        run(reporter, ["du", "-sh", str(sdk)])
    section(reporter, "FINE REPORT")
    reporter.write("Nessuna configurazione o componente è stato modificato.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verbose", action="store_true",
        help="mostra sul terminale anche tutti i dettagli salvati nel report",
    )
    args = parser.parse_args()
    if not sys.platform.startswith("linux"):
        print("Questa diagnostica è prevista per Kubuntu/Linux.", file=sys.stderr)
        return 1
    root = ROOT
    os.chdir(root)
    home = Path.home()
    sdk = Path(os.environ.get("ANDROID_SDK_ROOT") or os.environ.get("ANDROID_HOME") or home / "Android/Sdk").expanduser()
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    output = root / "tmp" / "android-sdk-xml-warning" / f"{stamp}.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    reporter = Reporter(output, verbose=args.verbose)
    try:
        collect(reporter, root, home, sdk)
        reporter.write(f"Report completo: {output}")
    finally:
        reporter.close()
    print(f"\nReport completo: {output}", flush=True)
    print("DIAGNOSTICA COMPLETATA", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
