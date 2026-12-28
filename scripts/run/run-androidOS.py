#!/usr/bin/env python3
"""Entry point Python per la pipeline Android configurata in app-test-runner."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Sequence


ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tools" / "android" / "app-test-runner" / "app-test-runner.py"


def build_command(arguments: Sequence[str]) -> list[str]:
    """Inoltra la CLI; gli ID scenario sono risolti dal runner tramite project.json."""
    return [sys.executable, str(RUNNER), *arguments]


def main(argv: Sequence[str] | None = None) -> int:
    if not sys.platform.startswith("linux"):
        print("Questo launcher Android deve essere eseguito su Linux.", file=sys.stderr)
        return 1
    if not RUNNER.is_file():
        print(f"Orchestratore Android non trovato: {RUNNER}", file=sys.stderr)
        return 1

    arguments = list(sys.argv[1:] if argv is None else argv)
    try:
        completed = subprocess.run(
            build_command(arguments),
            cwd=ROOT,
            check=False,
        )
    except OSError as error:
        print(f"Impossibile avviare l'orchestratore Android: {error}", file=sys.stderr)
        return 1
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
