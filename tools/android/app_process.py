#!/usr/bin/env python3
"""Primitive ADB per arrestare e verificare i processi Android senza limiti temporali."""

from __future__ import annotations

import subprocess
import time
from typing import Any


class AndroidAppProcessError(RuntimeError):
    """Errore nel controllo del processo di un package Android."""


def adb_run(adb: str, serial: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Esegue un comando ADB e attende il suo completamento o Ctrl+C."""
    command = [adb, "-s", serial, "shell", *args]
    process = subprocess.Popen(
        command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        output, _ = process.communicate()
    except KeyboardInterrupt:
        if process.poll() is None:
            process.terminate()
            process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, output or "")


def package_pid(adb: str, serial: str, package: str) -> str | None:
    result = adb_run(adb, serial, "pidof", package)
    if result.returncode == 0:
        return result.stdout.strip() or None
    if result.returncode == 1 and not result.stdout.strip():
        return None
    raise AndroidAppProcessError(
        f"Impossibile rilevare il processo {package} (exit {result.returncode}): "
        f"{result.stdout.strip()[-2000:]}"
    )


def force_stop_and_verify(
    adb: str, serial: str, package: str, *, poll_interval: float = 0.25,
) -> dict[str, Any]:
    """Invia force-stop e attende finché Android conferma l'assenza del PID."""
    if poll_interval <= 0:
        raise ValueError("poll_interval deve essere positivo.")
    before = package_pid(adb, serial, package)
    stopped = adb_run(adb, serial, "am", "force-stop", package)
    if stopped.returncode != 0:
        raise AndroidAppProcessError(
            f"am force-stop per {package} non riuscito (exit {stopped.returncode}): "
            f"{stopped.stdout.strip()[-2000:]}"
        )

    while True:
        current = package_pid(adb, serial, package)
        if current is None:
            return {
                "status": "PASS",
                "method": "am force-stop",
                "pid_before": before,
                "pid_after": None,
                "verified": True,
            }
        time.sleep(poll_interval)
