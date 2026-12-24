#!/usr/bin/env python3
"""Seleziona il profilo Native Linux e delega l'avvio all'helper Cargo Python."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Callable, Sequence, TextIO


class RunnerError(Exception):
    """Errore di validazione del launcher."""


def resolve_profile(
    args: Sequence[str],
    *,
    input_fn: Callable[[], str] = input,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
) -> str:
    if len(args) > 1:
        raise RunnerError("Uso: linux-nativeOS-run.py [debug|release]")

    profile = args[0] if args else ""
    if not profile:
        print("Profilo Native Linux da avviare:", file=stdout)
        print("  1) Debug", file=stdout)
        print("  2) Release", file=stdout)
        stderr.write("Scelta [1-2]: ")
        stderr.flush()
        try:
            choice = input_fn()
        except EOFError:
            choice = ""
        if choice in ("1", "debug", "Debug", "DEBUG"):
            profile = "debug"
        elif choice in ("2", "release", "Release", "RELEASE"):
            profile = "release"
        else:
            raise RunnerError(f"Scelta non valida: {choice}")

    if profile in ("debug", "Debug", "DEBUG"):
        return "debug"
    if profile in ("release", "Release", "RELEASE"):
        return "release"
    raise RunnerError(f"Profilo non valido: {profile} (usare debug oppure release).")


def resolve_repository(script_path: Path) -> Path:
    try:
        repo_dir = script_path.resolve().parents[2]
    except IndexError as exc:
        raise RunnerError("Impossibile determinare la root del repository.") from exc
    if repo_dir.name != "Ciao-GUI":
        raise RunnerError(f"Root repository inattesa: {repo_dir}")
    return repo_dir


def build_invocation(repo_dir: Path, profile: str) -> tuple[list[str], dict[str, str]]:
    cargo_args = ["run", "--locked"]
    if profile == "release":
        cargo_args.append("--release")
    cargo_args.extend(("--package", "ciao-gui-native", "--bin", "ciao-gui"))

    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(repo_dir / "build/linux/native/cargo")
    env["CIAO_GUI_LOG_DIR"] = str(repo_dir / f"build/linux/native/logs/{profile}")
    helper = repo_dir / "scripts/build/linux-native-cargo.py"
    command = [sys.executable, str(helper), *cargo_args]
    return command, env


def run(
    args: Sequence[str],
    *,
    script_path: Path,
    input_fn: Callable[[], str] = input,
    stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
    exec_fn: Callable[[str, list[str], dict[str, str]], object] = os.execvpe,
) -> int:
    repo_dir = resolve_repository(script_path)
    os.chdir(repo_dir)
    profile = resolve_profile(args, input_fn=input_fn, stdout=stdout, stderr=stderr)
    command, env = build_invocation(repo_dir, profile)
    exec_fn(command[0], command, env)
    return 0  # Raggiunto soltanto da un exec_fn sostitutivo nei test.


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return run(sys.argv[1:] if argv is None else argv, script_path=Path(__file__))
    except RunnerError as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERRORE: impossibile avviare l'helper Cargo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
