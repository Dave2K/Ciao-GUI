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


def run(adb: str, serial: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [adb, "-s", serial, *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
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

        prelaunch = force_stop_and_verify(adb, serial, package)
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

        while True:
            result = run(adb, serial, "shell", "pidof", package)
            pid = result.stdout.strip()
            if result.returncode == 0 and pid:
                break
            if result.returncode not in (0, 1):
                raise AndroidAppProcessError(
                    f"pidof non riuscito (exit {result.returncode}): {result.stdout.strip()}"
                )
            time.sleep(1)

        print(f"PASS: processo attivo durante lo smoke test (PID {pid}).")
        cleanup = force_stop_and_verify(adb, serial, package)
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
    except OSError as error:
        print(f"FAIL: errore durante lo smoke test Android: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
