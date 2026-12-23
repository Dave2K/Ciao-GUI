#!/usr/bin/env python3
"""Predispone le directory build locali di Ciao-GUI senza modificare file esistenti."""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Sequence

DIRECTORIES = tuple("""
linux/native/cargo/debug
linux/native/cargo/release
linux/native/cargo/rust-analyzer
linux/native/logs/debug
linux/native/logs/release
linux/native/artifacts
linux/native/cache
linux/native/temp
linux/web/cargo/debug
linux/web/cargo/release
linux/web/logs/debug
linux/web/logs/release
linux/web/artifacts/dist
linux/web/cache
linux/web/temp
macos/native/cargo/debug
macos/native/cargo/release
macos/native/cargo/rust-analyzer
macos/native/logs/debug
macos/native/logs/release
macos/native/artifacts/app
macos/native/cache
macos/native/temp
macos/web/cargo/debug
macos/web/cargo/release
macos/web/logs/debug
macos/web/logs/release
macos/web/artifacts/dist
macos/web/cache
macos/web/temp
windows/native/cargo/debug
windows/native/cargo/release
windows/native/cargo/rust-analyzer
windows/native/logs/debug
windows/native/logs/release
windows/native/artifacts
windows/native/cache
windows/native/temp
windows/web/cargo/debug
windows/web/cargo/release
windows/web/logs/debug
windows/web/logs/release
windows/web/artifacts/dist
windows/web/cache
windows/web/temp
android/cargo/debug
android/cargo/release
android/logs/debug
android/logs/release
android/artifacts/apk
android/artifacts/aab
android/artifacts/jniLibs
android/gradle/build
android/cache/tools/gradle
android/cache/downloads
android/cache/gradle/user-home
android/cache/gradle/project-cache
android/cache/signing
android/temp
ios/cargo/debug
ios/cargo/release
ios/logs/debug
ios/logs/release
ios/artifacts/app
ios/artifacts/archive
ios/artifacts/ipa
ios/xcode/project
ios/xcode/DerivedData
ios/cache
ios/temp
""".split())


class SetupBuildError(Exception):
    """Errore durante la validazione o la preparazione delle directory."""


def _is_reparse_point(path: Path) -> bool:
    if path.is_symlink():
        return True
    try:
        attributes = path.lstat().st_file_attributes
    except (AttributeError, FileNotFoundError):
        return False
    return bool(attributes & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def repository_root(script_path: Path) -> Path:
    try:
        root = script_path.resolve().parents[2]
    except IndexError as exc:
        raise SetupBuildError("Impossibile determinare la root del repository.") from exc
    if root.name != "Ciao-GUI":
        raise SetupBuildError(f"Root repository inattesa: {root}")
    if not (root / "Cargo.toml").is_file() or not (root / "Cargo.lock").is_file():
        raise SetupBuildError("Cargo.toml o Cargo.lock non trovato.")
    git = shutil.which("git")
    if not git:
        raise SetupBuildError("Git non è installato o non è nel PATH.")
    result = subprocess.run(
        [git, "-C", str(root), "rev-parse", "--show-toplevel"],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        raise SetupBuildError("La cartella non appartiene a un repository Git.")
    try:
        git_root = Path(result.stdout.strip()).resolve()
    except OSError as exc:
        raise SetupBuildError(f"Impossibile risolvere la root Git: {exc}") from exc
    if git_root != root:
        raise SetupBuildError(f"La directory dello script non coincide con la root Git: {git_root}")
    return root


def ensure_directory(build_root: Path, relative: str) -> None:
    current = build_root
    for part in relative.split("/"):
        current = current / part
        if _is_reparse_point(current):
            raise SetupBuildError(f"Collegamento simbolico o reparse point non previsto: {current}")
        if current.exists() and not current.is_dir():
            raise SetupBuildError(f"Il percorso non è una directory: {current}")
        current.mkdir(exist_ok=True)


def prepare(script_path: Path, directories: Sequence[str] = DIRECTORIES) -> Path:
    if platform.system() not in {"Linux", "Darwin", "Windows"}:
        raise SetupBuildError(f"Sistema non supportato: {platform.system()}")
    root = repository_root(script_path)
    build_root = root / "build"
    if _is_reparse_point(build_root):
        raise SetupBuildError(f"La directory build è un collegamento simbolico o reparse point: {build_root}")
    if build_root.exists() and not build_root.is_dir():
        raise SetupBuildError(f"build esiste ma non è una directory: {build_root}")
    build_root.mkdir(exist_ok=True)
    for relative in directories:
        if Path(relative).is_absolute() or ".." in Path(relative).parts or "\\" in relative:
            raise SetupBuildError(f"Percorso relativo non valido: {relative}")
        ensure_directory(build_root, relative)
    return root


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Predispone le directory build locali Ciao-GUI.")
    parser.parse_args(argv)  # Nessun file di configurazione: -path non è applicabile.
    started = time.monotonic()
    print("\n=========================================")
    print(" CIAO-GUI WORKSPACE STARTUP | STEP 2/2")
    print(" Python setup-build")
    print("=========================================")
    try:
        root = prepare(Path(__file__))
    except (SetupBuildError, OSError) as exc:
        elapsed = time.monotonic() - started
        print(f"ERRORE: {exc}", file=sys.stderr)
        print(f"[CIAO-GUI STARTUP] Durata [Preparazione directory build]: {elapsed:.0f} s (exit 1)")
        print("[CIAO-GUI STARTUP] STEP 2/2 FALLITO", file=sys.stderr)
        return 1
    elapsed = time.monotonic() - started
    print("\nStruttura build pronta.")
    print(f"Repository: {root}")
    print("Piattaforme: linux, macos, windows, android, ios")
    print("Native e Web sono separati per host; Android e iOS hanno output Cargo, log, cache e artefatti indipendenti.")
    print("Solo directory predisposte: nessuna build eseguita e nessun file rimosso o spostato.")
    print(f"[CIAO-GUI STARTUP] Durata [Preparazione directory build]: {elapsed:.0f} s")
    print("[CIAO-GUI STARTUP] STEP 2/2 COMPLETATO")
    print(" CIAO-GUI WORKSPACE STARTUP COMPLETATO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
