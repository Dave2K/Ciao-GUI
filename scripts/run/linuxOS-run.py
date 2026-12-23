#!/usr/bin/env python3
"""Seleziona Release/Debug e avvia Native Linux tramite l'helper Cargo Python."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, Sequence, TextIO


class LauncherError(RuntimeError):
    """Errore previsto nella preparazione del launcher."""


def resolve_repository(script_path: Path) -> Path:
    try:
        root = script_path.resolve().parents[2]
    except IndexError as error:
        raise LauncherError("Impossibile determinare la root del repository.") from error
    if root.name != "Ciao-GUI":
        raise LauncherError(f"Root repository inattesa: {root}")
    if not (root / "Cargo.lock").is_file():
        raise LauncherError(f"Cargo.lock non trovato nella root: {root}")
    return root


def resolve_profile(
    choice: str | None = None,
    *,
    input_fn: Callable[[str], str] = input,
    stdout: TextIO = sys.stdout,
) -> str:
    if choice is None:
        print("Profilo Native Linux da avviare:", file=stdout)
        print("  1) Release (predefinito)", file=stdout)
        print("  2) Debug", file=stdout)
        try:
            choice = input_fn("Seleziona [1/2]: ")
        except EOFError as error:
            raise LauncherError("Impossibile leggere la scelta del profilo.") from error
    selected = choice or "1"
    if selected == "1":
        return "release"
    if selected == "2":
        return "debug"
    raise LauncherError(f"Scelta non valida: {choice}")


def build_invocation(root: Path, profile: str) -> tuple[list[str], dict[str, str]]:
    helper = root / "scripts" / "build" / "linux-native-cargo.py"
    if not helper.is_file():
        raise LauncherError(f"Helper Cargo Python non trovato: {helper}")
    cargo_args = ["run", "--locked"]
    if profile == "release":
        cargo_args.append("--release")
    cargo_args.extend(["--package", "ciao-gui-native", "--bin", "ciao-gui"])
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(root / "build" / "linux" / "native" / "cargo")
    env["CIAO_GUI_LOG_DIR"] = str(root / "build" / "linux" / "native" / "logs" / profile)
    return [sys.executable, str(helper), *cargo_args], env


def run(
    *,
    script_path: Path,
    choice: str | None = None,
    input_fn: Callable[[str], str] = input,
    stdout: TextIO = sys.stdout,
    run_process: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    if not sys.platform.startswith("linux"):
        raise LauncherError("Questo script è riservato a Kubuntu/Linux.")
    root = resolve_repository(script_path)
    profile = resolve_profile(choice, input_fn=input_fn, stdout=stdout)
    command, env = build_invocation(root, profile)
    print(f"Avvio Native Linux in profilo {profile.capitalize()}", file=stdout, flush=True)
    try:
        completed = run_process(command, cwd=root, env=env, check=False)
    except OSError as error:
        raise LauncherError(f"Impossibile avviare l'helper Cargo Python: {error}") from error
    return completed.returncode


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if len(arguments) > 1:
        print("Uso: linuxOS-run.py [1|2]", file=sys.stderr)
        return 1
    try:
        return run(
            script_path=Path(__file__),
            choice=arguments[0] if arguments else None,
        )
    except LauncherError as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
