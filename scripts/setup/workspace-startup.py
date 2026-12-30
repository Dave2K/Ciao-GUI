#!/usr/bin/env python3
"""Coordina la preparazione del workspace Ciao-GUI all'apertura di VS Code."""
from __future__ import annotations
import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Sequence

def steps_for_system(system: str | None = None) -> tuple[str, ...]:
    """Seleziona i passaggi host-specifici del coordinatore workspace."""
    current = system or platform.system()
    if current == "Darwin":
        return ("cleanup-macos-metadata.py", "setup-build.py")
    if current in ("Linux", "Windows"):
        return ("setup-build.py",)
    raise RuntimeError(f"Sistema non supportato: {current}")

def repository_root(script_file: str | Path = __file__) -> Path:
    root = Path(script_file).resolve().parents[2]
    if root.name != "Ciao-GUI" or not root.is_dir():
        raise RuntimeError(f"Root repository Ciao-GUI non valida: {root}")
    return root

def shell_exit_code(returncode: int) -> int:
    """Converte i return code negativi subprocess nella convenzione shell."""
    return returncode if returncode >= 0 else 128 + abs(returncode)

def wait_for_close(*, vscode: bool = False) -> None:
    """Mostra la pausa finale; VS Code riceve il messaggio senza bloccare il task."""
    message = "Premi INVIO per chiudere..."
    if vscode:
        print(message, flush=True)
        return
    if not sys.stdin.isatty():
        return
    try:
        input(message)
    except EOFError:
        pass

def run_steps(root: Path, *, system: str | None = None, runner=None) -> int:
    if runner is None:
        runner = subprocess.run
    steps = steps_for_system(system)
    setup_dir = root / "scripts" / "setup"
    for index, filename in enumerate(steps, start=1):
        script = setup_dir / filename
        try:
            environment = os.environ.copy()
            environment["CIAO_GUI_STARTUP_STEP_INDEX"] = str(index)
            environment["CIAO_GUI_STARTUP_STEP_COUNT"] = str(len(steps))
            result = runner(
                [sys.executable, str(script)], cwd=root, check=False, env=environment
            )
        except OSError as error:
            print(f"ERRORE avvio {filename}: {error}", file=sys.stderr, flush=True)
            print(f"[CIAO-GUI STARTUP] STEP {index}/{len(steps)} FALLITO", file=sys.stderr, flush=True)
            return 1
        if result.returncode != 0:
            code = shell_exit_code(result.returncode)
            print(f"[CIAO-GUI STARTUP] STEP {index}/{len(steps)} FALLITO (exit code {code})", file=sys.stderr, flush=True)
            return code
    return 0

def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Coordina la preparazione del workspace VS Code.")
    parser.add_argument("--vscode", action="store_true", help="mostra il messaggio finale senza attendere INVIO")
    args = parser.parse_args(argv)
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
        wait_for_close(vscode=args.vscode)
    return exit_code

if __name__ == "__main__":
    raise SystemExit(main())
