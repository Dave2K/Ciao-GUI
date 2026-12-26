#!/usr/bin/env python3
"""Coordina la preparazione del workspace Ciao-GUI all'apertura di VS Code."""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path
from typing import Sequence

STEPS = ("cleanup-macos-metadata.py", "setup-build.py")

def repository_root(script_file: str | Path = __file__) -> Path:
    root = Path(script_file).resolve().parents[2]
    if root.name != "Ciao-GUI" or not root.is_dir():
        raise RuntimeError(f"Root repository Ciao-GUI non valida: {root}")
    return root

def shell_exit_code(returncode: int) -> int:
    """Converte i return code negativi subprocess nella convenzione shell."""
    return returncode if returncode >= 0 else 128 + abs(returncode)

def wait_for_close() -> None:
    """Attende INVIO una sola volta, solo nel terminale interattivo."""
    if sys.stdin.isatty():
        try:
            input("Premi INVIO per chiudere...")
        except EOFError:
            pass

def run_steps(root: Path, *, runner=None) -> int:
    if runner is None:
        runner = subprocess.run
    setup_dir = root / "scripts" / "setup"
    for index, filename in enumerate(STEPS, start=1):
        script = setup_dir / filename
        try:
            result = runner([sys.executable, str(script)], cwd=root, check=False)
        except OSError as error:
            print(f"ERRORE avvio {filename}: {error}", file=sys.stderr, flush=True)
            print(f"[CIAO-GUI STARTUP] STEP {index}/2 FALLITO", file=sys.stderr, flush=True)
            return 1
        if result.returncode != 0:
            code = shell_exit_code(result.returncode)
            print(f"[CIAO-GUI STARTUP] STEP {index}/2 FALLITO (exit code {code})", file=sys.stderr, flush=True)
            return code
    return 0

def main(argv: Sequence[str] | None = None) -> int:
    del argv
    print("\n=========================================")
    print(" CIAO-GUI WORKSPACE STARTUP")
    print(" Coordinatore apertura workspace VS Code")
    print("=========================================", flush=True)
    exit_code = 1
    try:
        root = repository_root()
        print(f"Repository: {root}", flush=True)
        exit_code = run_steps(root)
        if exit_code == 0:
            print("\n[CIAO-GUI STARTUP] WORKSPACE STARTUP COMPLETATO", flush=True)
            print(" CIAO-GUI WORKSPACE STARTUP COMPLETATO", flush=True)
        else:
            print("\n[CIAO-GUI STARTUP] WORKSPACE STARTUP FALLITO", file=sys.stderr, flush=True)
    except (OSError, RuntimeError) as error:
        print(f"ERRORE STARTUP: {error}", file=sys.stderr, flush=True)
        print("[CIAO-GUI STARTUP] WORKSPACE STARTUP FALLITO", file=sys.stderr, flush=True)
    finally:
        wait_for_close()
    return exit_code

if __name__ == "__main__":
    raise SystemExit(main())
