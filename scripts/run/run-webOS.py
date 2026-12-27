#!/usr/bin/env python3
"""Avvia il frontend Web e, su Linux, il backend locale Google Drive."""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Sequence

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)

HEALTH_URL = "http://127.0.0.1:8081/api/health"
TRUNK_URL = "http://127.0.0.1:8080"


class LauncherError(RuntimeError):
    pass


def fail(message: str) -> int:
    print(f"ERRORE: {message}", file=sys.stderr)
    return 1


def require_command(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise LauncherError(f"Comando '{name}' non trovato.")
    return path


def detect_host(system: str | None = None) -> str:
    value = system or __import__("platform").system()
    if value == "Linux":
        return "linux"
    if value == "Darwin":
        return "macos"
    raise LauncherError("Sistema non supportato. Su Windows usa scripts/run/webOS-run.ps1.")


def repository_paths(script_file: str | Path) -> tuple[Path, Path]:
    script_dir = Path(script_file).resolve().parent
    repo_dir = script_dir.parent.parent
    if repo_dir.name != "Ciao-GUI":
        raise LauncherError(f"Root repository inattesa: {repo_dir}")
    return repo_dir, repo_dir / "sources" / "apps" / "web"


def parse_trunk_version(output: str) -> tuple[int, int, int]:
    match = re.search(r"(?<!\d)(\d+)\.(\d+)\.(\d+)(?!\d)", output)
    if not match:
        raise LauncherError(f"Impossibile interpretare la versione Trunk: {output.strip()}")
    return tuple(int(part) for part in match.groups())  # type: ignore[return-value]


def check_trunk_version(output: str, minimum_version: str) -> str:
    version = parse_trunk_version(output)
    minimum = parse_trunk_version(minimum_version)
    if version < minimum:
        raise LauncherError(
            f"Trunk >={minimum_version} richiesto. Trovata: {'.'.join(map(str, version))}. "
            "Aggiorna con: cargo install trunk --locked"
        )
    return ".".join(map(str, version))


def load_web_configuration(
    repo_dir: Path, host_os: str, config_path: str | None = None,
) -> dict[str, Any]:
    """Carica la versione minima Trunk e i percorsi Web dal project.json selezionato."""
    host_ids = {"linux": "host.kubuntu", "macos": "host.macos"}
    host_id = host_ids.get(host_os)
    if host_id is None:
        raise LauncherError(f"Host Web non supportato: {host_os}")
    try:
        project = load_project_config(repo_dir, config_path)
        execution = project["execution"]
        environment = execution["environment"]
        platform_config = environment["platform"][host_os]
        trunk = platform_config["targets"]["web"]["modules"]["cargo"]["trunk"]
        minimum_version = trunk["minimum_version"]
        if not isinstance(minimum_version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,2}", minimum_version):
            raise ProjectConfigError(
                f"execution.environment.platform.{host_os}.targets.web.modules.cargo.trunk.minimum_version non valida."
            )
        cargo_target_dir = resolve_build_layout_path(
            repo_dir, project, host_id, "target.web-browser", "web/cargo",
        )
        trunk_build_dist = resolve_build_layout_path(
            repo_dir, project, host_id, "target.web-browser", "web/artifacts/dist",
        )
        web_log_root = resolve_build_layout_path(
            repo_dir, project, host_id, "target.web-browser", "web/logs",
        )
    except (ProjectConfigError, KeyError, TypeError) as error:
        raise LauncherError(f"Configurazione Web non valida: {error}") from error
    return {
        "minimum_trunk_version": minimum_version,
        "cargo_target_dir": cargo_target_dir,
        "trunk_build_dist": trunk_build_dist,
        "web_log_root": web_log_root,
    }


def health_check(url: str = HEALTH_URL, timeout: float = 1.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return 200 <= response.status < 300
    except (OSError, urllib.error.URLError, TimeoutError):
        return False


def choose_profile(argv: Sequence[str], input_fn: Callable[[str], str] = input) -> str:
    if len(argv) > 1:
        raise LauncherError(f"Parametro non valido: {' '.join(argv[1:])}. Usa --release oppure --debug.")
    profile = argv[0] if argv else ""
    if not profile:
        print("Profilo Web:\n  1) Release\n  2) Debug (simboli DWARF)")
        try:
            choice = input_fn("Seleziona [1/2] (default 1): ")
        except EOFError as exc:
            raise LauncherError("Selezione del profilo interrotta (EOF).") from exc
        if choice in ("", "1"):
            profile = "--release"
        elif choice == "2":
            profile = "--debug"
        else:
            raise LauncherError("Scelta non valida.")
    if profile in ("--release", "release"):
        return "release"
    if profile in ("--debug", "debug"):
        return "debug"
    raise LauncherError(f"Parametro non valido: {profile}. Usa --release oppure --debug.")


def run_command(args: Sequence[str], *, cwd: Path, env: dict[str, str] | None = None,
                stdout=None, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(args, cwd=cwd, env=env, stdout=stdout,
                            stderr=subprocess.STDOUT if stdout else None, check=False)
    if check and result.returncode:
        raise LauncherError(f"Comando terminato con exit code {result.returncode}: {' '.join(args)}")
    return result


def terminate_backend(process: subprocess.Popen | None) -> None:
    if process is None or process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def start_backend(binary: Path, log_path: Path, *, popen=subprocess.Popen,
                  check_health: Callable[[], bool] = health_check,
                  sleep: Callable[[float], None] = time.sleep) -> subprocess.Popen:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log_file:
        process = popen([str(binary)], stdout=log_file, stderr=subprocess.STDOUT)
    for _ in range(50):
        if check_health():
            return process
        if process.poll() is not None:
            break
        sleep(0.1)
    try:
        print("Log backend:")
        print(log_path.read_text(encoding="utf-8", errors="replace"))
    except OSError:
        pass
    terminate_backend(process)
    raise LauncherError("Backend Google Drive non si è avviato su 127.0.0.1:8081.")


def stream_trunk(args: Sequence[str], *, cwd: Path, env: dict[str, str], log_path: Path,
                 popen=subprocess.Popen) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w", encoding="utf-8") as log_file:
        process = popen(args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            assert process.stdout is not None
            for chunk in iter(process.stdout.readline, b""):
                if isinstance(chunk, str):
                    text = chunk
                    encoded = chunk.encode()
                else:
                    encoded = chunk
                    text = chunk.decode(errors="replace")
                log_file.write(text)
                log_file.flush()
                sys.stdout.buffer.write(encoded)
                sys.stdout.buffer.flush()
            return process.wait()
        except KeyboardInterrupt:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            return 130


def main(argv: Sequence[str] | None = None, *, script_file: str | Path | None = None,
         system: str | None = None, input_fn: Callable[[str], str] = input,
         command_runner=run_command, backend_starter=start_backend,
         trunk_runner=stream_trunk, check_health=None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(description="Avvia il frontend Web Ciao-GUI.")
    add_config_argument(parser)
    profile_group = parser.add_mutually_exclusive_group()
    profile_group.add_argument("--debug", action="store_true")
    profile_group.add_argument("--release", action="store_true")
    parser.add_argument("profile", nargs="?", choices=("debug", "release"))
    parsed = parser.parse_args(raw_args)
    backend: subprocess.Popen | None = None
    try:
        host_os = detect_host(system)
        repo_dir, web_dir = repository_paths(script_file or __file__)
        configured = load_web_configuration(repo_dir, host_os, parsed.config_path)
        cargo_target_dir = configured["cargo_target_dir"]
        trunk_build_dist = configured["trunk_build_dist"]
        web_log_root = configured["web_log_root"]

        if not cargo_target_dir.is_dir() or not trunk_build_dist.is_dir():
            raise LauncherError("Directory Web assenti. Esegui prima: python3 scripts/setup/setup-build.py")
        if not (repo_dir / "Cargo.lock").is_file():
            raise LauncherError("Cargo.lock non trovato.")
        if not web_dir.is_dir():
            raise LauncherError(f"Directory frontend Web non trovata: {web_dir}")

        env = os.environ.copy()
        env.update({"CARGO_TARGET_DIR": str(cargo_target_dir), "TRUNK_BUILD_DIST": str(trunk_build_dist)})
        for command in ("cargo", "rustup", "trunk"):
            require_command(command)
        trunk_output = subprocess.run(["trunk", "--version"], check=True, text=True,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout
        check_trunk_version(trunk_output, configured["minimum_trunk_version"])
        installed_targets = subprocess.run(["rustup", "target", "list", "--installed"], check=True,
                                            text=True, stdout=subprocess.PIPE,
                                            stderr=subprocess.STDOUT).stdout.splitlines()
        if "wasm32-unknown-unknown" not in installed_targets:
            raise LauncherError("Target WASM mancante. Installa con: rustup target add wasm32-unknown-unknown")

        profile_args = ["--debug"] if parsed.debug or parsed.profile == "debug" else (["--release"] if parsed.release or parsed.profile == "release" else [])
        profile = choose_profile(profile_args, input_fn)
        health_probe = check_health or (lambda: health_check())
        api_log = web_log_root / "debug" / "google-drive-server.log"
        if host_os == "linux":
            if health_probe():
                print("Backend Google Drive già attivo su http://127.0.0.1:8081")
            else:
                print("Compilazione backend Google Drive locale...")
                command_runner(["cargo", "build", "--locked", "--package", "ciao-gui-web-server"],
                               cwd=repo_dir, env=env)
                api_binary = cargo_target_dir / "debug" / "ciao-gui-web-server"
                if not api_binary.is_file() or not os.access(api_binary, os.X_OK):
                    raise LauncherError(f"Backend compilato ma binario non trovato: {api_binary}")
                backend = backend_starter(api_binary, api_log, check_health=health_probe)
                print("Backend Google Drive avviato su http://127.0.0.1:8081")
                print(f"Log backend: {api_log}")
        else:
            print("Backend Google Drive locale automatico disponibile per ora soltanto su Kubuntu/Linux.")

        trunk_config = "Trunk.toml" if profile == "release" else "Trunk.debug.toml"
        trunk_args = ["--release"] if profile == "release" else []
        web_log_dir = web_log_root / profile
        web_log_dir.mkdir(parents=True, exist_ok=True)
        env["CIAO_GUI_LOG_DIR"] = str(web_log_dir)
        trunk_log = web_log_dir / "trunk.log"
        print(f"Avvio Web {profile.capitalize()} su {TRUNK_URL}")
        print(f"Log Trunk: {trunk_log}")
        return trunk_runner(["trunk", "--config", trunk_config, "serve", *trunk_args],
                            cwd=web_dir, env=env, log_path=trunk_log)
    except (LauncherError, ProjectConfigError) as exc:
        return fail(str(exc))
    except (OSError, subprocess.SubprocessError) as exc:
        return fail(str(exc))
    finally:
        terminate_backend(backend)


if __name__ == "__main__":
    raise SystemExit(main())
