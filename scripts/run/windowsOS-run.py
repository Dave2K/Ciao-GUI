#!/usr/bin/env python3
"""Build and launch the native Ciao-GUI desktop application on Windows."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import subprocess
import sys
from typing import Callable, Sequence


def repository_root(script_file: Path) -> Path:
    root = script_file.resolve().parents[2]
    if root.name != "Ciao-GUI":
        raise RuntimeError(f"Root repository inattesa: {root}")
    return root


def choose_profile(value: str | None, input_fn: Callable[[str], str] = input) -> str:
    choice = value
    if choice is None:
        print("Profilo di esecuzione:\n  1) Release\n  2) Debug")
        choice = input_fn("Seleziona [1/2] (default 1): ")
    choice = (choice or "1").strip()
    if choice == "1":
        return "Release"
    if choice == "2":
        return "Debug"
    raise ValueError("Scelta non valida: usare Release o Debug (1/2).")


def build_command(profile: str) -> list[str]:
    args = ["cargo", "run", "--locked"]
    if profile == "Release":
        args.append("--release")
    args.extend(["--package", "ciao-gui-native", "--bin", "ciao-gui"])
    return args


def prepare_environment(root: Path, profile: str, environ: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if environ is None else environ)
    build_root = root / "build"
    cargo_target = build_root / "windows" / "native" / "cargo"
    if not cargo_target.is_dir():
        raise FileNotFoundError(
            "Directory build assente. Esegui prima: "
            "powershell.exe -NoProfile -File scripts/setup/setup-build.ps1"
        )
    if not (root / "Cargo.lock").is_file():
        raise FileNotFoundError("Cargo.lock non trovato.")
    log_profile = "release" if profile == "Release" else "debug"
    log_dir = build_root / "windows" / "native" / "logs" / log_profile
    log_dir.mkdir(parents=True, exist_ok=True)
    env["CARGO_TARGET_DIR"] = str(cargo_target)
    env["CIAO_GUI_LOG_DIR"] = str(log_dir)
    return env


def run(
    profile: str,
    *,
    script_file: Path,
    environ: dict[str, str] | None = None,
    runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> int:
    if (os.environ if environ is None else environ).get("OS") != "Windows_NT":
        raise RuntimeError("Questo script va eseguito su Windows.")
    root = repository_root(script_file)
    env = prepare_environment(root, profile, environ)
    print(f"Avvio Ciao-GUI Windows ({profile})")
    result = runner(build_command(profile), cwd=root, env=env, check=False)
    return int(result.returncode)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("Release", "Debug"), help="Profilo; se omesso viene chiesto")
    args = parser.parse_args(argv)
    try:
        profile = choose_profile(args.profile)
        return run(profile, script_file=Path(__file__))
    except (RuntimeError, ValueError, OSError) as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
