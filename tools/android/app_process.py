#!/usr/bin/env python3
"""Primitive ADB condivise per arrestare e verificare i processi Android."""

from __future__ import annotations

import subprocess
import time
from typing import Any


class AndroidAppProcessError(RuntimeError):
    """Errore nel controllo del processo di un package Android."""


def adb_run(
    adb: str, serial: str, *args: str, timeout: float,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [adb, "-s", serial, "shell", *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )


def package_pid(
    adb: str, serial: str, package: str, *, timeout: float,
) -> str | None:
    result = adb_run(adb, serial, "pidof", package, timeout=timeout)
    if result.returncode == 0:
        return result.stdout.strip() or None
    if result.returncode == 1 and not result.stdout.strip():
        return None
    raise AndroidAppProcessError(
        f"Impossibile rilevare il processo {package} (exit {result.returncode}): "
        f"{result.stdout.strip()[-2000:]}"
    )


def force_stop_and_verify(
    adb: str, serial: str, package: str, *,
    timeout: float = 30, poll_interval: float = 0.25,
) -> dict[str, Any]:
    """Invia force-stop e attende che pidof confermi l'assenza del processo."""
    if timeout <= 0 or poll_interval <= 0:
        raise ValueError("timeout e poll_interval devono essere positivi.")
    before = package_pid(adb, serial, package, timeout=min(timeout, 5))
    stopped = adb_run(adb, serial, "am", "force-stop", package, timeout=timeout)
    if stopped.returncode != 0:
        raise AndroidAppProcessError(
            f"am force-stop per {package} non riuscito (exit {stopped.returncode}): "
            f"{stopped.stdout.strip()[-2000:]}"
        )

    deadline = time.monotonic() + timeout
    while True:
        current = package_pid(adb, serial, package, timeout=min(timeout, 5))
        if current is None:
            return {
                "status": "PASS",
                "method": "am force-stop",
                "pid_before": before,
                "pid_after": None,
                "verified": True,
            }
        if time.monotonic() >= deadline:
            raise AndroidAppProcessError(
                f"Il processo {package} è ancora attivo dopo force-stop (PID: {current})."
            )
        time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))
