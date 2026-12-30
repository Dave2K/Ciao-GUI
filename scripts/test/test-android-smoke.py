#!/usr/bin/env python3
"""Smoke test non distruttivo per Ciao-GUI già installata su Android via ADB.

Senza un seriale fornito da un orchestratore, delega selezione e lifecycle
all’App Test Runner, che conserva gli AVD preesistenti e chiude quelli avviati.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "android"))
from app_process import AndroidAppProcessError, force_stop_and_verify, package_pid  # noqa: E402
from avd_selection import AvdSelectionError, choose_running_avd, resolve_emulator_path  # noqa: E402

PACKAGE = "com.dave2k.ciaogui"
LAUNCH_TIMEOUT_SECONDS = 60


def run(
    adb: str, serial: str, *args: str, timeout: float | None = None,
    verbose: bool = False,
) -> subprocess.CompletedProcess[str]:
    command = [adb, "-s", serial, *args]
    if verbose:
        print(f"VERBOSE ADB: {' '.join(command)}", flush=True)
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
        timeout=timeout,
    )
    if verbose and completed.stdout.strip():
        print(completed.stdout.rstrip(), flush=True)
    return completed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", help="seriale ADB selezionato dall'orchestratore")
    parser.add_argument("--avd-name", help="nome AVD da usare in questa esecuzione")
    parser.add_argument(
        "--verbose", action="store_true",
        help="mostra i comandi ADB e i relativi output diagnostici",
    )
    args = parser.parse_args()
    adb = os.environ.get("ADB", "adb")
    serial = (args.serial or os.environ.get("CIAO_GUI_ANDROID_SERIAL", "")).strip()
    package = os.environ.get("CIAO_GUI_ANDROID_PACKAGE", PACKAGE)
    if not serial:
        command = [
            sys.executable,
            str(ROOT / "tools" / "android" / "app-test-runner" / "app-test-runner.py"),
            "--scenario", "android_smoke",
        ]
        if args.avd_name:
            command.extend(["--avd-name", args.avd_name])
        if args.verbose:
            command.append("--verbose")
        return subprocess.run(command, cwd=ROOT, check=False).returncode
    try:
        serial = choose_running_avd(
            adb, resolve_emulator_path(),
            requested_serial=serial or None if not args.avd_name else None,
            requested_avd_name=args.avd_name,
        )
        print(f"AVD selezionato: {serial}")
        if args.verbose:
            print(f"VERBOSE: ADB={adb}; package={package}; serial={serial}", flush=True)
        installed = run(adb, serial, "shell", "pm", "path", package, verbose=args.verbose)
        if installed.returncode != 0 or "package:" not in installed.stdout:
            print(f"FAIL: {package} non risulta installata su {serial}.")
            print(installed.stdout.strip())
            return 1
        print(f"PASS: pacchetto installato su {serial}.")

        if args.verbose:
            print("VERBOSE: verifico e arresto un eventuale processo precedente.", flush=True)
        prelaunch = force_stop_and_verify(adb, serial, package)
        if args.verbose:
            print(
                f"VERBOSE: PID precedente={prelaunch['pid_before'] or 'assente'}; "
                f"PID finale={prelaunch['pid_after'] or 'assente'}.",
                flush=True,
            )
        print(
            "PASS: processo precedente arrestato e verificato "
            f"(PID precedente: {prelaunch['pid_before'] or 'assente'})."
        )

        launched = run(
            adb, serial, "shell", "am", "start", "-W",
            "-n", f"{package}/.CiaoActivity",
            timeout=LAUNCH_TIMEOUT_SECONDS,
            verbose=args.verbose,
        )
        if launched.returncode != 0:
            print("FAIL: Activity Manager non ha completato il lancio dell'app.")
            print(launched.stdout.strip())
            return 1
        print("PASS: Activity Manager ha completato il lancio dell'app.")

        pid = package_pid(adb, serial, package)
        if pid is None:
            raise AndroidAppProcessError(
                f"Activity Manager ha completato il lancio, ma il processo {package} "
                "non risulta attivo."
            )
        print(f"PASS: processo attivo durante lo smoke test (PID {pid}).")
        if args.verbose:
            print("VERBOSE: arresto e verifico il processo al termine dello smoke test.", flush=True)
        cleanup = force_stop_and_verify(adb, serial, package)
        if args.verbose:
            print(
                f"VERBOSE: PID precedente={cleanup['pid_before'] or 'assente'}; "
                f"PID finale={cleanup['pid_after'] or 'assente'}.",
                flush=True,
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
    except subprocess.TimeoutExpired as error:
        output = error.stdout or ""
        if isinstance(output, bytes):
            output = output.decode("utf-8", errors="replace")
        print(
            f"FAIL: avvio Android non confermato entro {LAUNCH_TIMEOUT_SECONDS} secondi."
        )
        if output.strip():
            print(output.strip())
        return 1
    except AndroidAppProcessError as error:
        print(f"FAIL: ciclo di vita processo app non riuscito: {error}")
        return 1
    except OSError as error:
        print(f"FAIL: errore durante lo smoke test Android: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
