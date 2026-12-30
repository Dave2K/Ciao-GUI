#!/usr/bin/env python3
"""Rimuove i metadati AppleDouble/Finder da una directory, escludendo .git."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import stat
import subprocess
import sys
import time


class CleanupError(RuntimeError):
    """Errore controllato durante la pulizia."""


def repository_root(script_file: str | Path, *, runner=subprocess.run) -> Path:
    script_dir = Path(script_file).resolve().parent
    result = runner(
        ["git", "-C", str(script_dir / ".." / ".."), "rev-parse", "--show-toplevel"],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode:
        raise CleanupError("Repository Git non trovata.")
    root = Path(result.stdout.strip()).resolve()
    if root.name != "Ciao-GUI":
        raise CleanupError(f"Root repository inattesa: {root}")
    return root


def resolve_target(path: str | None, script_file: str | Path, *, runner=subprocess.run) -> Path:
    if path is None or not path.strip():
        return repository_root(script_file, runner=runner)
    target = Path(path).expanduser()
    if not target.is_dir():
        raise CleanupError(f"La directory indicata non esiste o non è una cartella: {path}")
    return target.resolve()


def is_reparse_point(path: Path) -> bool:
    try:
        info = path.lstat()
    except OSError:
        raise
    attributes = getattr(info, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return path.is_symlink() or bool(attributes & reparse_flag)


def cleanup(target: Path, *, output=print) -> int:
    removed = 0
    for current, directories, files in os.walk(target, topdown=True, followlinks=False):
        current_path = Path(current)
        directories[:] = [
            name for name in directories
            if name != ".git" and not is_reparse_point(current_path / name)
        ]
        for name in files:
            if not (name.startswith("._") or name == ".DS_Store"):
                continue
            candidate = current_path / name
            if is_reparse_point(candidate):
                continue
            candidate.unlink()
            output(f"Rimosso: {candidate.relative_to(target)}")
            removed += 1
    return removed


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Rimuove i metadati AppleDouble/Finder.")
    parser.add_argument("-path", dest="path", metavar="DIRECTORY",
                        help="Directory da pulire; se omessa usa la root Ciao-GUI.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    started = time.perf_counter()
    step_index = os.environ.get("CIAO_GUI_STARTUP_STEP_INDEX", "1")
    step_count = os.environ.get("CIAO_GUI_STARTUP_STEP_COUNT", "1")
    print("\n=========================================")
    print(f" CIAO-GUI WORKSPACE STARTUP | STEP {step_index}/{step_count}")
    print(" Python cleanup metadata")
    print("=========================================")
    try:
        args = parse_arguments(argv)
        target = resolve_target(args.path, __file__)
        print(f"Directory da pulire: {target}")
        removed = cleanup(target)
        print(f"Pulizia metadati macOS completata: {removed} file rimossi.")
        print(f"[CIAO-GUI STARTUP] Durata [Pulizia metadati macOS]: {(time.perf_counter() - started) * 1000:.0f} ms")
        print(f"[CIAO-GUI STARTUP] STEP {step_index}/{step_count} COMPLETATO")
        return 0
    except (CleanupError, OSError, UnicodeError, subprocess.SubprocessError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        print(f"[CIAO-GUI STARTUP] Durata [Pulizia metadati macOS]: {(time.perf_counter() - started) * 1000:.0f} ms (fallito)")
        print(f"[CIAO-GUI STARTUP] STEP {step_index}/{step_count} FALLITO", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
