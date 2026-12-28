#!/usr/bin/env python3
"""Seleziona Release/Debug e avvia Native Linux tramite l'helper Cargo Python."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable, TextIO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)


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
    if selected in ("1", "release", "Release", "RELEASE"):
        return "release"
    if selected in ("2", "debug", "Debug", "DEBUG"):
        return "debug"
    raise LauncherError(f"Scelta non valida: {choice}")


def build_invocation(
    root: Path, profile: str, project: dict | None = None,
    config_path: str | None = None,
) -> tuple[list[str], dict[str, str]]:
    project = project or load_project_config(root, config_path)
    cargo_target = resolve_build_layout_path(
        root, project, "host.kubuntu", "target.native-linux-desktop", "native/cargo",
    )
    log_dir = resolve_build_layout_path(
        root, project, "host.kubuntu", "target.native-linux-desktop", f"native/logs/{profile}",
    )
    helper = root / "scripts" / "build" / "linux-native-cargo.py"
    if not helper.is_file():
        raise LauncherError(f"Helper Cargo Python non trovato: {helper}")
    cargo_args = ["run", "--locked"]
    if profile == "release":
        cargo_args.append("--release")
    cargo_args.extend(["--package", "ciao-gui-native", "--bin", "ciao-gui"])
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(cargo_target)
    env["CIAO_GUI_LOG_DIR"] = str(log_dir)
    return [sys.executable, str(helper), *cargo_args], env


def run(
    *,
    script_path: Path,
    choice: str | None = None,
    input_fn: Callable[[str], str] = input,
    stdout: TextIO = sys.stdout,
    run_process: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    config_path: str | None = None,
) -> int:
    if not sys.platform.startswith("linux"):
        raise LauncherError("Questo script è riservato a Kubuntu/Linux.")
    root = resolve_repository(script_path)
    project = load_project_config(root, config_path)
    profile = resolve_profile(choice, input_fn=input_fn, stdout=stdout)
    command, env = build_invocation(root, profile, project)
    print(f"Avvio Native Linux in profilo {profile.capitalize()}", file=stdout, flush=True)
    try:
        completed = run_process(command, cwd=root, env=env, check=False)
    except OSError as error:
        raise LauncherError(f"Impossibile avviare l'helper Cargo Python: {error}") from error
    return completed.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Avvia Native Linux con il profilo selezionato.")
    add_config_argument(parser)
    profile_group = parser.add_mutually_exclusive_group()
    profile_group.add_argument("--debug", action="store_true")
    profile_group.add_argument("--release", action="store_true")
    args = parser.parse_args(argv)
    choice = "debug" if args.debug else ("release" if args.release else None)
    try:
        return run(script_path=Path(__file__), choice=choice, config_path=args.config_path)
    except (LauncherError, ProjectConfigError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
