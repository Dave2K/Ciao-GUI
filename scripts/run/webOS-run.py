#!/usr/bin/env python3
"""Build and serve the Ciao-GUI Web frontend on Windows."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Callable, Sequence

BACKEND_URL = "http://127.0.0.1:8081"
TRUNK_VERSION = "0.22.2"


class LauncherError(RuntimeError):
    pass


def repository_paths(script_file: str | Path) -> tuple[Path, Path]:
    root = Path(script_file).resolve().parents[2]
    if root.name != "Ciao-GUI":
        raise LauncherError(f"Root repository inattesa: {root}")
    return root, root / "sources" / "apps" / "web"


def require_command(name: str) -> None:
    if shutil.which(name) is None:
        raise LauncherError(f"Comando '{name}' non trovato.")


def health_check(url: str = BACKEND_URL, *, opener=urllib.request.urlopen) -> bool:
    try:
        with opener(f"{url}/api/health", timeout=2) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError, TimeoutError):
        return False


def check_trunk_version(output: str) -> None:
    if output.strip() != f"trunk {TRUNK_VERSION}":
        raise LauncherError(
            f"Versione Trunk richiesta: {TRUNK_VERSION}. Versione trovata: {output.strip()}. "
            f"Installa con: cargo install trunk --version {TRUNK_VERSION} --locked"
        )


def prepare_paths(root: Path, profile: str) -> dict[str, Path]:
    build = root / "build" / "windows" / "web"
    paths = {
        "cargo": build / "cargo",
        "dist": build / "artifacts" / "dist",
        "profile_logs": build / "logs" / profile.lower(),
        "backend_logs": build / "logs" / "debug",
        "backend": build / "cargo" / "debug" / "ciao-gui-web-server.exe",
    }
    for key in ("cargo", "dist"):
        if not paths[key].is_dir():
            raise LauncherError(
                "Directory Web assenti. Esegui prima: "
                "pwsh.exe -NoProfile -File scripts/setup/setup-build.ps1"
            )
    if not (root / "Cargo.lock").is_file():
        raise LauncherError("Cargo.lock non trovato.")
    paths["profile_logs"].mkdir(parents=True, exist_ok=True)
    paths["backend_logs"].mkdir(parents=True, exist_ok=True)
    return paths


def run_checked(args: Sequence[str], *, cwd: Path, env: dict[str, str],
                runner=subprocess.run) -> subprocess.CompletedProcess:
    result = runner(list(args), cwd=cwd, env=env, check=False)
    if result.returncode:
        raise LauncherError(f"Comando terminato con codice {result.returncode}: {' '.join(args)}")
    return result


def start_backend(binary: Path, root: Path, stdout_path: Path, stderr_path: Path,
                  *, popen=subprocess.Popen, check_health: Callable[[], bool] = health_check,
                  sleep: Callable[[float], None] = time.sleep) -> subprocess.Popen:
    for path in (stdout_path, stderr_path):
        if path.exists():
            path.unlink()
    out = stdout_path.open("w", encoding="utf-8")
    err = stderr_path.open("w", encoding="utf-8")
    try:
        process = popen([str(binary)], cwd=root, stdout=out, stderr=err,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    finally:
        out.close()
        err.close()
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        if check_health():
            return process
        if process.poll() is not None:
            break
        sleep(0.2)
    terminate_backend(process)
    raise LauncherError(f"Backend Google Drive non disponibile su {BACKEND_URL}. Controlla i log: {stdout_path}, {stderr_path}")


def terminate_backend(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def stream_trunk(args: Sequence[str], *, cwd: Path, env: dict[str, str],
                 log_path: Path, popen=subprocess.Popen) -> int:
    with log_path.open("w", encoding="utf-8") as log:
        process = popen(list(args), cwd=cwd, env=env, stdout=subprocess.PIPE,
                        stderr=subprocess.STDOUT, text=True, errors="replace")
        try:
            assert process.stdout is not None
            for line in process.stdout:
                print(line, end="")
                log.write(line)
                log.flush()
            return int(process.wait())
        except KeyboardInterrupt:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            return 130


def main(argv: Sequence[str] | None = None, *, script_file: str | Path | None = None,
         environ: dict[str, str] | None = None, runner=subprocess.run,
         popen=subprocess.Popen, check_health: Callable[[], bool] = health_check,
         trunk_runner=stream_trunk) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("Release", "Debug"), default="Release")
    args = parser.parse_args(argv)
    env_source = os.environ if environ is None else environ
    if env_source.get("OS") != "Windows_NT":
        print("ERRORE: questo script va eseguito su Windows.", file=sys.stderr)
        return 1
    backend_process = None
    started_backend = False
    try:
        root, web_dir = repository_paths(script_file or __file__)
        paths = prepare_paths(root, args.profile)
        env = dict(env_source)
        env.update({
            "CARGO_TARGET_DIR": str(paths["cargo"]),
            "TRUNK_BUILD_DIST": str(paths["dist"]),
            "CIAO_GUI_LOG_DIR": str(paths["profile_logs"]),
        })
        for command in ("cargo", "rustup", "trunk"):
            require_command(command)
        version = runner(["trunk", "--version"], cwd=root, env=env, check=False,
                         capture_output=True, text=True)
        if version.returncode:
            raise LauncherError(f"trunk --version non riuscito: {version.stderr}")
        check_trunk_version(version.stdout.strip())
        targets = runner(["rustup", "target", "list", "--installed"], cwd=root,
                         env=env, check=False, capture_output=True, text=True)
        if targets.returncode or "wasm32-unknown-unknown" not in targets.stdout.splitlines():
            raise LauncherError("Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown")

        if check_health():
            print(f"Backend Google Drive già attivo su {BACKEND_URL}")
        else:
            print("Compilazione backend Google Drive locale per Windows...")
            run_checked(["cargo", "build", "--locked", "--package", "ciao-gui-web-server"],
                        cwd=root, env=env, runner=runner)
            if not paths["backend"].is_file():
                raise LauncherError(f"Backend compilato ma eseguibile non trovato: {paths['backend']}")
            backend_process = start_backend(
                paths["backend"], root,
                paths["backend_logs"] / "google-drive-server.stdout.log",
                paths["backend_logs"] / "google-drive-server.stderr.log",
                popen=popen, check_health=check_health
            )
            started_backend = True
            print(f"Backend Google Drive avviato su {BACKEND_URL}")

        if args.profile == "Debug":
            trunk_args = ["trunk", "--config", "Trunk.debug.toml", "serve"]
        else:
            trunk_args = ["trunk", "--config", "Trunk.toml", "serve", "--release"]
        print(f"Avvio Web {args.profile} su http://127.0.0.1:8080")
        return trunk_runner(trunk_args, cwd=web_dir, env=env,
                            log_path=paths["profile_logs"] / "trunk.log", popen=popen)
    except (LauncherError, OSError, subprocess.SubprocessError) as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1
    finally:
        if started_backend:
            terminate_backend(backend_process)


if __name__ == "__main__":
    raise SystemExit(main())
