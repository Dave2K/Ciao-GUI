#!/usr/bin/env python3
"""Esegue uno script Python in modalità predefinita e poi con --verbose."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_ROOT = ROOT / "scripts"


def resolve_script(value: str) -> Path:
    """Risolve un percorso assoluto/relativo o un nome univoco sotto scripts/."""
    requested = Path(value).expanduser()

    if requested.is_absolute():
        candidate = requested
    else:
        candidate = ROOT / requested

    if candidate.is_file():
        resolved = candidate.resolve()
    elif not requested.is_absolute() and requested.name == value:
        matches = sorted(path.resolve() for path in SCRIPTS_ROOT.rglob(value) if path.is_file())
        if len(matches) != 1:
            if not matches:
                raise FileNotFoundError(
                    f"Script non trovato: {value}. Passare il percorso relativo alla root."
                )
            locations = ", ".join(str(path.relative_to(ROOT)) for path in matches)
            raise ValueError(f"Nome script ambiguo ({value}): {locations}")
        resolved = matches[0]
    else:
        raise FileNotFoundError(f"Script non trovato: {value}")

    if resolved.suffix.lower() != ".py":
        raise ValueError(f"È richiesto uno script Python (.py): {resolved}")
    if resolved == Path(__file__).resolve():
        raise ValueError("Il runner non può essere usato come script da testare.")
    return resolved


def clear_terminal() -> None:
    """Pulisce il terminale all'avvio e tra le due modalità, se interattivo."""
    if not sys.stdout.isatty():
        return
    try:
        subprocess.run(["clear"], check=False)
    except OSError:
        print("\033[2J\033[H", end="", flush=True)


def pause_between_runs() -> None:
    """Attende un singolo tasto su TTY e pulisce lo schermo prima del secondo run."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return

    try:
        import termios
        import tty
    except ImportError:
        input("\nPremi INVIO per continuare...")
    else:
        descriptor = sys.stdin.fileno()
        settings = termios.tcgetattr(descriptor)
        print("\nPremi un tasto per continuare...", end="", flush=True)
        try:
            tty.setcbreak(descriptor)
            sys.stdin.read(1)
        finally:
            termios.tcsetattr(descriptor, termios.TCSADRAIN, settings)
        print()

    clear_terminal()


def run_script(script: Path, *, verbose: bool) -> int:
    mode = "VERBOSE" if verbose else "DEFAULT"
    command = [sys.executable, str(script)]
    if verbose:
        command.append("--verbose")

    print(f"=== TEST {mode}: {script.relative_to(ROOT) if script.is_relative_to(ROOT) else script} ===", flush=True)
    completed = subprocess.run(command, cwd=ROOT, check=False)
    if completed.returncode == 0:
        print(f"PASS {mode}", flush=True)
        return 0

    if completed.returncode < 0:
        return 128 + abs(completed.returncode)
    return completed.returncode


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Esegue uno script Python prima senza flag e poi con --verbose."
    )
    parser.add_argument(
        "script",
        help="Percorso relativo/assoluto dello script oppure nome univoco sotto scripts/",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    clear_terminal()
    args = parse_args(argv)
    try:
        script = resolve_script(args.script)
    except (FileNotFoundError, ValueError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 2

    default_result = run_script(script, verbose=False)
    if default_result != 0:
        print(f"FAIL DEFAULT (exit code {default_result}); modalità verbose non avviata.", file=sys.stderr)
        return default_result

    pause_between_runs()

    verbose_result = run_script(script, verbose=True)
    if verbose_result != 0:
        print(f"FAIL VERBOSE (exit code {verbose_result}).", file=sys.stderr)
        return verbose_result

    print("\nTEST COMPLETATO: DEFAULT e VERBOSE PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
