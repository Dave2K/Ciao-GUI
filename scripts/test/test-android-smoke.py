#!/usr/bin/env python3
"""Smoke test non distruttivo per Ciao-GUI già installata su Android via ADB."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "android"))
from app_process import AndroidAppProcessError, force_stop_and_verify  # noqa: E402
from avd_selection import AvdSelectionError, choose_running_avd, resolve_emulator_path  # noqa: E402

PACKAGE = "com.dave2k.ciaogui"


def run(adb: str, serial: str, *args: str, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [adb, "-s", serial, *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", help="seriale ADB selezionato dall'orchestratore")
    parser.add_argument("--avd-name", help="nome AVD da usare in questa esecuzione")
    args = parser.parse_args()
    adb = os.environ.get("ADB", "adb")
    serial = (args.serial or os.environ.get("CIAO_GUI_ANDROID_SERIAL", "")).strip()
    package = os.environ.get("CIAO_GUI_ANDROID_PACKAGE", PACKAGE)
    try:
        warning_after = float(os.environ.get("CIAO_GUI_ANDROID_WAIT_TIME", "5"))
        adb_timeout = float(os.environ.get("CIAO_GUI_ANDROID_ADB_TIMEOUT", "15"))
        if warning_after < 0 or adb_timeout <= 0:
            raise ValueError("CIAO_GUI_ANDROID_WAIT_TIME deve essere >= 0 e CIAO_GUI_ANDROID_ADB_TIMEOUT > 0.")
    except ValueError as error:
        print(f"FAIL: soglia wait_time non valida: {error}")
        return 2
    try:
        serial = choose_running_avd(
            adb, resolve_emulator_path(),
            requested_serial=serial or None if not args.avd_name else None,
            requested_avd_name=args.avd_name,
        )
        print(f"AVD selezionato: {serial}")
        installed = run(adb, serial, "shell", "pm", "path", package)
        if installed.returncode != 0 or "package:" not in installed.stdout:
            print(f"FAIL: {package} non risulta installata su {serial}.")
            print(installed.stdout.strip())
            return 1
        print(f"PASS: pacchetto installato su {serial}.")

        prelaunch = force_stop_and_verify(
            adb, serial, package, timeout=30,
            warning_after=warning_after, adb_timeout=adb_timeout,
        )
        print(
            "PASS: processo precedente arrestato e verificato "
            f"(PID precedente: {prelaunch['pid_before'] or 'assente'})."
        )

        launched = run(
            adb, serial, "shell", "monkey", "-p", package,
            "-c", "android.intent.category.LAUNCHER", "1",
        )
        if launched.returncode != 0 or "Events injected: 1" not in launched.stdout:
            print("FAIL: Android non ha accettato il comando di avvio.")
            print(launched.stdout.strip())
            return 1
        print("PASS: intent launcher inviato.")

        pid = ""
        for _ in range(20):
            result = run(adb, serial, "shell", "pidof", package)
            pid = result.stdout.strip()
            if result.returncode == 0 and pid:
                break
            time.sleep(1)

        if not pid:
            print("FAIL: il processo Ciao-GUI non è rimasto attivo dopo l'avvio.")
            diagnostic = run(adb, serial, "logcat", "-d", "-t", "250", timeout=30)
            relevant = [
                line for line in diagnostic.stdout.splitlines()
                if any(marker in line for marker in (
                    "Ciao-GUI", "AndroidRuntime", "FATAL EXCEPTION",
                    "Fatal signal", "linker",
                ))
            ]
            if relevant:
                print("Logcat diagnostico (ultime righe pertinenti):")
                print("\n".join(relevant[-80:]))
            return 1

        print(f"PASS: processo attivo durante lo smoke test (PID {pid}).")
        cleanup = force_stop_and_verify(
            adb, serial, package, timeout=30,
            warning_after=warning_after, adb_timeout=adb_timeout,
        )
        print(
            "PASS: processo arrestato al termine dello smoke test "
            f"(PID precedente: {cleanup['pid_before'] or 'assente'})."
        )
        print("ESITO: smoke test Android superato; nessun dato app cancellato o modificato intenzionalmente.")
        return 0
    except AvdSelectionError as error:
        print(f"BLOCKED: selezione AVD: {error}")
        return 2
    except AndroidAppProcessError as error:
        print(f"FAIL: ciclo di vita processo app non riuscito: {error}")
        return 1
    except subprocess.TimeoutExpired as error:
        print(f"FAIL: timeout durante il test ADB: {error.cmd}")
        return 1
    except OSError as error:
        print(f"FAIL: errore durante lo smoke test Android: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
