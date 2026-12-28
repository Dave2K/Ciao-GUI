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
    warning_after: float = 0,
) -> subprocess.CompletedProcess[str]:
    """Esegue un comando ADB: wait_time avvisa, timeout interrompe."""
    command = [adb, "-s", serial, "shell", *args]
    started = time.monotonic()
    process = subprocess.Popen(
        command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        if 0 < warning_after < timeout:
            try:
                output, _ = process.communicate(timeout=warning_after)
            except subprocess.TimeoutExpired as warning:
                elapsed = time.monotonic() - started
                partial = warning.output or ""
                if isinstance(partial, bytes):
                    partial = partial.decode(errors="replace")
                print(
                    f"WARNING [Android/ADB]: comando ancora in esecuzione dopo {elapsed:.1f}s; "
                    f"wait_time={warning_after:g}s, timeout={timeout:g}s. "
                    f"Dispositivo={serial}; comando={' '.join(command)}. "
                    "Continuo ad attendere; Ctrl+C interrompe. "
                    f"Output disponibile: {partial.strip()[-1000:] or 'nessun output.'}",
                    flush=True,
                )
                remaining = max(0.01, timeout - elapsed)
                try:
                    output, _ = process.communicate(timeout=remaining)
                except subprocess.TimeoutExpired:
                    process.kill()
                    output, _ = process.communicate()
                    raise AndroidAppProcessError(
                        f"TIMEOUT dopo {timeout:g}s: {' '.join(command)}. "
                        f"Output finale: {(output or '').strip()[-2000:]}"
                    )
        else:
            try:
                output, _ = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                output, _ = process.communicate()
                raise AndroidAppProcessError(
                    f"TIMEOUT dopo {timeout:g}s: {' '.join(command)}. "
                    f"Output finale: {(output or '').strip()[-2000:]}"
                )
    except KeyboardInterrupt:
        if process.poll() is None:
            process.terminate()
            try:
                process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, output or "")


def package_pid(
    adb: str, serial: str, package: str, *, timeout: float,
    warning_after: float = 0,
) -> str | None:
    result = adb_run(
        adb, serial, "pidof", package, timeout=timeout, warning_after=warning_after,
    )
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
    warning_after: float = 0, adb_timeout: float | None = None,
) -> dict[str, Any]:
    """Invia force-stop; wait_time avvisa, timeout ADB e timeout totale restano distinti."""
    if timeout <= 0 or poll_interval <= 0:
        raise ValueError("timeout e poll_interval devono essere positivi.")
    if adb_timeout is not None and adb_timeout <= 0:
        raise ValueError("adb_timeout deve essere positivo.")
    started = time.monotonic()
    deadline = started + timeout
    command_timeout = min(timeout, adb_timeout if adb_timeout is not None else 5.0)

    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AndroidAppProcessError(
            f"TIMEOUT dopo {timeout:g}s prima della verifica iniziale di {package} "
            f"(dispositivo: {serial})."
        )
    before = package_pid(
        adb, serial, package,
        timeout=min(remaining, command_timeout),
        warning_after=warning_after,
    )

    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AndroidAppProcessError(
            f"TIMEOUT dopo {timeout:g}s prima di am force-stop per {package} "
            f"(PID iniziale: {before or 'assente'}; dispositivo: {serial})."
        )
    stopped = adb_run(
        adb, serial, "am", "force-stop", package,
        timeout=min(remaining, command_timeout),
        warning_after=warning_after,
    )
    if stopped.returncode != 0:
        raise AndroidAppProcessError(
            f"am force-stop per {package} non riuscito (exit {stopped.returncode}): "
            f"{stopped.stdout.strip()[-2000:]}"
        )

    wait_started = started
    warned = False
    current: str | None = None
    while True:
        now = time.monotonic()
        remaining = deadline - now
        if remaining <= 0:
            raise AndroidAppProcessError(
                f"TIMEOUT dopo {timeout:g}s: il processo {package} è ancora attivo "
                f"dopo force-stop (ultimo PID: {current or 'non disponibile'}; "
                f"dispositivo: {serial})."
            )
        elapsed = now - wait_started
        current = package_pid(
            adb, serial, package, timeout=min(remaining, command_timeout),
            warning_after=warning_after,
        )
        if current is None:
            return {
                "status": "PASS",
                "method": "am force-stop",
                "pid_before": before,
                "pid_after": None,
                "verified": True,
            }
        elapsed = time.monotonic() - wait_started
        if not warned and warning_after > 0 and elapsed >= warning_after:
            print(
                f"WARNING [Android/app-stop]: package={package} ancora attivo dopo "
                f"{elapsed:.1f}s (ultimo PID: {current}; dispositivo={serial}). "
                f"wait_time={warning_after:g}s, timeout={timeout:g}s. "
                "Continuo ad attendere; Ctrl+C interrompe.",
                flush=True,
            )
            warned = True
        time.sleep(min(poll_interval, max(0, deadline - time.monotonic())))
