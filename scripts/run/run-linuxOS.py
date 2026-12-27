#!/usr/bin/env python3
"""Compila e avvia Ciao-GUI Native Linux, registrando la desktop entry KDE."""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Sequence, TextIO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)


class RunnerError(Exception):
    """Errore di validazione o avvio del launcher."""


def resolve_repository(script_path: Path) -> Path:
    try:
        repo_dir = script_path.resolve().parents[2]
    except IndexError as exc:
        raise RunnerError("Impossibile determinare la root del repository.") from exc
    if repo_dir.name != "Ciao-GUI":
        raise RunnerError(f"Root repository inattesa: {repo_dir}")
    return repo_dir


def resolve_profile(
    *, input_fn: Callable[[], str] = input, stdout: TextIO = sys.stdout,
    stderr: TextIO = sys.stderr,
) -> tuple[str, str, list[str]]:
    print("Profilo di esecuzione:", file=stdout)
    print("  1) Release", file=stdout)
    print("  2) Debug", file=stdout)
    stderr.write("Seleziona [1/2] (default 1): ")
    stderr.flush()
    try:
        choice = input_fn()
    except EOFError as exc:
        raise RunnerError("Input terminato durante la selezione del profilo.") from exc
    choice = choice or "1"
    if choice == "1":
        return "release", "Release", ["--release"]
    if choice == "2":
        return "debug", "Debug", []
    raise RunnerError("Scelta non valida.")


def desktop_exec_arg(value: str) -> str:
    """Quote an executable path as a Desktop Entry Exec argument."""
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    escaped = escaped.replace("`", "\\`").replace("$", "\\$")
    return f'"{escaped}"'


def build_environment(
    repo_dir: Path, profile_dir: str, project_document: dict | None = None,
    config_path: str | None = None,
) -> dict[str, str]:
    project = project_document or load_project_config(repo_dir, config_path)
    cargo_target = resolve_build_layout_path(
        repo_dir, project, "host.kubuntu", "target.native-linux-desktop", "native/cargo",
    )
    log_dir = resolve_build_layout_path(
        repo_dir, project, "host.kubuntu", "target.native-linux-desktop",
        f"native/logs/{profile_dir}",
    )
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(cargo_target)
    env["CIAO_GUI_LOG_DIR"] = str(log_dir)
    return env


def write_desktop_entry(app_executable: Path, icon_source: Path, env: dict[str, str]) -> Path:
    data_home = env.get("XDG_DATA_HOME") or str(Path(env["HOME"]) / ".local/share")
    applications_dir = Path(data_home) / "applications"
    applications_dir.mkdir(parents=True, exist_ok=True)
    desktop_entry = applications_dir / "ciao-gui.desktop"
    content = "\n".join((
        "[Desktop Entry]", "Version=1.0", "Type=Application", "Name=Ciao-GUI",
        "Comment=Applicazione Ciao-GUI", f"Exec={desktop_exec_arg(str(app_executable))}",
        f"Icon={icon_source}", "Terminal=false", "StartupNotify=true",
        "StartupWMClass=ciao-gui", "Categories=Utility;Development;", "",
    ))
    desktop_entry.write_text(content, encoding="utf-8")
    return desktop_entry


def run_command(command: Sequence[str], *, cwd: Path, env: dict[str, str],
                runner: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> int:
    try:
        result = runner(list(command), cwd=cwd, env=env, check=False)
    except OSError as exc:
        raise RunnerError(f"Impossibile avviare {command[0]}: {exc}") from exc
    return result.returncode


def run(
    *, script_path: Path, input_fn: Callable[[], str] = input,
    stdout: TextIO = sys.stdout, stderr: TextIO = sys.stderr,
    system_name: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    which: Callable[[str], str | None] = shutil.which,
    config_path: str | None = None,
    selected_profile: str | None = None,
) -> int:
    if (system_name or platform.system()) != "Linux":
        raise RunnerError("Questo script va eseguito su Linux.")
    repo_dir = resolve_repository(script_path)
    try:
        project = load_project_config(repo_dir, config_path)
        cargo_target_dir = resolve_build_layout_path(
            repo_dir, project, "host.kubuntu", "target.native-linux-desktop", "native/cargo",
        )
    except ProjectConfigError as error:
        raise RunnerError(f"Configurazione build Native non valida: {error}") from error
    if not cargo_target_dir.is_dir():
        raise RunnerError("Directory build assente. Esegui prima: python3 scripts/setup/setup-build.py")
    if not (repo_dir / "Cargo.lock").is_file():
        raise RunnerError("Cargo.lock non trovato.")
    icon_source = repo_dir / "sources/assets/branding/Robot italiano sorridente in primo piano ritagliato.png"
    if not icon_source.is_file():
        raise RunnerError(f"Icona applicazione non trovata: {icon_source}")

    if selected_profile == "debug":
        profile_dir, profile_name, profile_args = "debug", "Debug", []
    elif selected_profile == "release":
        profile_dir, profile_name, profile_args = "release", "Release", ["--release"]
    else:
        profile_dir, profile_name, profile_args = resolve_profile(input_fn=input_fn, stdout=stdout, stderr=stderr)
    env = build_environment(repo_dir, profile_dir, project)
    if env.get("XDG_DATA_HOME") and not Path(env["XDG_DATA_HOME"]).is_absolute():
        env["XDG_DATA_HOME"] = str(repo_dir / env["XDG_DATA_HOME"])
    Path(env["CIAO_GUI_LOG_DIR"]).mkdir(parents=True, exist_ok=True)
    print(f"Compilazione Ciao-GUI Linux ({profile_name})", file=stdout)
    helper = repo_dir / "scripts/build/linux-native-cargo.py"
    if not helper.is_file():
        raise RunnerError(f"Helper Cargo Python non trovato: {helper}")
    build_command = [sys.executable, str(helper), "build", "--locked", *profile_args,
                     "--package", "ciao-gui-native", "--bin", "ciao-gui"]
    status = run_command(build_command, cwd=repo_dir, env=env, runner=runner)
    if status:
        return status

    app_executable = cargo_target_dir / profile_dir / "ciao-gui"
    if not app_executable.is_file() or not os.access(app_executable, os.X_OK):
        raise RunnerError(f"Eseguibile compilato non trovato: {app_executable}")
    desktop_entry = write_desktop_entry(app_executable, icon_source, env)

    validator = which("desktop-file-validate")
    if validator:
        status = run_command([validator, str(desktop_entry)], cwd=repo_dir, env=env, runner=runner)
        if status:
            raise RunnerError(f"La desktop entry generata non è valida: {desktop_entry}")

    cache_tool = which("kbuildsycoca6") or which("kbuildsycoca5")
    if cache_tool:
        status = run_command([cache_tool, "--noincremental"], cwd=repo_dir, env=env, runner=runner)
        if status:
            print("AVVISO: aggiornamento cache KDE non riuscito; la desktop entry è stata comunque installata.", file=stderr)

    print(f"Desktop entry Wayland/KDE: {desktop_entry}", file=stdout)
    print(f"Icona: {icon_source}", file=stdout)
    print("XDG app_id: ciao-gui", file=stdout)
    print(f"Avvio Ciao-GUI Linux ({profile_name})", file=stdout)
    return run_command([str(app_executable)], cwd=repo_dir, env=env, runner=runner)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compila e avvia Native Linux.")
    add_config_argument(parser)
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--debug", action="store_true")
    profile.add_argument("--release", action="store_true")
    args = parser.parse_args(argv)
    selected_profile = "debug" if args.debug else ("release" if args.release else None)
    try:
        return run(script_path=Path(__file__), config_path=args.config_path, selected_profile=selected_profile)
    except (RunnerError, ProjectConfigError, OSError) as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
