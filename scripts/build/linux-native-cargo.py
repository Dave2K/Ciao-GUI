#!/usr/bin/env python3
"""Esegue Cargo su Linux, registra stdout/stderr e mantiene l'output nel terminale."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Sequence


class CargoHelperError(Exception):
    """Errore di validazione o preparazione dell'helper Cargo."""


def repository_root(script_path: Path) -> Path:
    try:
        root = script_path.resolve().parents[2]
    except IndexError as exc:
        raise CargoHelperError("Impossibile determinare la root del repository.") from exc
    if root.name != "Ciao-GUI":
        raise CargoHelperError(f"Root repository inattesa: {root}")
    return root


def profile_directory(args: Sequence[str]) -> str:
    return "release" if "--release" in args else "debug"


def timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def shell_status(returncode: int) -> int:
    """Converte i return code negativi di subprocess nel formato shell (128 + segnale)."""
    return 128 + abs(returncode) if returncode < 0 else returncode


def run(args: Sequence[str], *, script_path: Path, env: dict[str, str] | None = None) -> int:
    if sys.platform != "linux":
        raise CargoHelperError("Questo helper è riservato a Linux.")
    if not args:
        raise CargoHelperError("Specificare il comando Cargo e i relativi argomenti.")

    root = repository_root(script_path)
    process_env = dict(os.environ if env is None else env)
    log_dir_value = process_env.get("CIAO_GUI_LOG_DIR")
    log_dir = Path(log_dir_value) if log_dir_value else root / "build/linux/native/logs" / profile_directory(args)
    if not log_dir.is_absolute():
        log_dir = Path.cwd() / log_dir
    log_file = log_dir / "cargo-build.log"

    cargo = shutil.which("cargo", path=process_env.get("PATH"))
    if not cargo:
        raise CargoHelperError("Cargo non è installato o non è nel PATH.")
    tee = shutil.which("tee", path=process_env.get("PATH"))
    if not tee:
        raise CargoHelperError("Il comando tee non è installato o non è nel PATH.")

    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        with log_file.open("a", encoding="utf-8", errors="replace", newline="") as log:
            log.write(f"\n[{timestamp()}] cargo")
            if args:
                log.write(" " + " ".join(shlex.quote(arg) for arg in args))
            log.write("\n")
            log.flush()

            cargo_process = subprocess.Popen(
                [cargo, *args],
                env=process_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            assert cargo_process.stdout is not None
            tee_process = subprocess.Popen(
                [tee, "-a", str(log_file)],
                stdin=cargo_process.stdout,
            )
            cargo_process.stdout.close()
            tee_status = shell_status(tee_process.wait())
            cargo_status = shell_status(cargo_process.wait())

            if cargo_status == 0 and tee_status == 0:
                result = f"[{timestamp()}] Esito Cargo: OK\n"
            else:
                result = f"[{timestamp()}] Esito Cargo: cargo={cargo_status} tee={tee_status}\n"

            # Come nel Bash, anche la riga conclusiva passa attraverso tee.
            subprocess.run(
                [tee, "-a", str(log_file)],
                input=result.encode("utf-8"),
                stdout=sys.stdout.buffer,
                check=False,
            )
            if cargo_status != 0:
                return cargo_status
            return tee_status
    except OSError as exc:
        raise CargoHelperError(f"Impossibile preparare o scrivere il log Cargo: {exc}") from exc


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return run(sys.argv[1:] if argv is None else argv, script_path=Path(__file__))
    except CargoHelperError as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERRORE: impossibile avviare Cargo: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
