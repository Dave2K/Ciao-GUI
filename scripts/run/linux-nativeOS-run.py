#!/usr/bin/env python3
"""Seleziona il profilo Native Linux e delega l'avvio all'helper Cargo Python."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Callable, Sequence, TextIO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)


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


def build_invocation(
    repo_dir: Path, profile: str, project: dict | None = None,
    config_path: str | None = None,
) -> tuple[list[str], dict[str, str]]:
    project = project or load_project_config(repo_dir, config_path)
    cargo_target = resolve_build_layout_path(
        repo_dir, project, "host.kubuntu", "target.native-linux-desktop", "native/cargo",
    )
    log_dir = resolve_build_layout_path(
        repo_dir, project, "host.kubuntu", "target.native-linux-desktop", f"native/logs/{profile}",
    )
    cargo_args = ["run", "--locked"]
    if profile == "release":
        cargo_args.append("--release")
    cargo_args.extend(("--package", "ciao-gui-native", "--bin", "ciao-gui"))

    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(cargo_target)
    env["CIAO_GUI_LOG_DIR"] = str(log_dir)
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
    config_path: str | None = None,
) -> int:
    repo_dir = resolve_repository(script_path)
    os.chdir(repo_dir)
    project = load_project_config(repo_dir, config_path)
    profile = resolve_profile(args, input_fn=input_fn, stdout=stdout, stderr=stderr)
    command, env = build_invocation(repo_dir, profile, project)
    exec_fn(command[0], command, env)
    return 0  # Raggiunto soltanto da un exec_fn sostitutivo nei test.


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Avvia Native Linux con il profilo richiesto.")
    add_config_argument(parser)
    parser.add_argument("profile", nargs="?", choices=("debug", "release"))
    args = parser.parse_args(argv)
    profile_args = [args.profile] if args.profile else []
    try:
        return run(profile_args, script_path=Path(__file__), config_path=args.config_path)
    except (RunnerError, ProjectConfigError) as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERRORE: impossibile avviare l'helper Cargo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
