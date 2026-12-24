#!/usr/bin/env python3
"""Entry point Native Linux: delega la selezione profilo al launcher Python."""

from __future__ import annotations

import runpy
import sys
from pathlib import Path


def main() -> int:
    repo = Path(__file__).resolve().parent.parent
    launcher = repo / "scripts/run/linux-nativeOS-run.py"
    if not launcher.is_file():
        print(f"ERRORE: launcher Python non trovato: {launcher}", file=sys.stderr)
        return 1
    sys.argv = [str(launcher), *sys.argv[1:]]
    runpy.run_path(str(launcher), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
