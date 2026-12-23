#!/usr/bin/env python3
"""Run a project script with the Homebrew Bash (major version >= 4) on macOS."""
from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Callable, Sequence


class WrapperError(RuntimeError):
    """Expected setup or invocation error."""


def resolve_bash(
    which: Callable[[str], str | None] = shutil.which,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> Path:
    brew = which("brew")
    if not brew:
        raise WrapperError(
            "Homebrew non trovato. Eseguire prima la task 30 UPDATE - Aggiorna ambiente."
        )
    try:
        prefix_result = run(
            [brew, "--prefix", "bash"],
            check=False, capture_output=True, text=True,
        )
    except OSError as error:
        raise WrapperError(f"Impossibile eseguire Homebrew: {error}") from error
    prefix = prefix_result.stdout.strip() if prefix_result.returncode == 0 else ""
    bash = Path(prefix) / "bin/bash"
    if not prefix or not bash.is_file() or not os.access(bash, os.X_OK):
        raise WrapperError(
            "Bash Homebrew non installato. Eseguire prima la task 30 UPDATE - Aggiorna ambiente."
        )
    try:
        version_result = run(
            [str(bash), "-c", 'printf "%s" "${BASH_VERSINFO[0]}"'],
            check=False, capture_output=True, text=True,
        )
    except OSError as error:
        raise WrapperError(f"Impossibile verificare la versione di Bash: {bash}: {error}") from error
    major_text = version_result.stdout.strip()
    if version_result.returncode != 0 or not re.fullmatch(r"[0-9]+", major_text):
        raise WrapperError(f"Impossibile verificare la versione di Bash: {bash}")
    major = int(major_text)
    if major < 4:
        raise WrapperError(f"Bash >= 4 richiesto; rilevato major {major}")
    return bash


def main(
    argv: Sequence[str] | None = None,
    *,
    which: Callable[[str], str | None] = shutil.which,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    execv: Callable[[str, list[str]], object] = os.execv,
) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        bash = resolve_bash(which, run)
        execv(str(bash), [str(bash), *arguments])
    except WrapperError as error:
        print(str(error), file=sys.stderr)
        return 1
    except OSError as error:
        print(f"Impossibile avviare Bash: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
