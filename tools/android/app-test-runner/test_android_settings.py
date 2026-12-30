#!/usr/bin/env python3
"""Test d'integrazione minimo: verifica che Android Settings sia in primo piano."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys


def run(
    adb: str, serial: str, *args: str, timeout: int = 20, verbose: bool = False,
) -> subprocess.CompletedProcess[str]:
    command = [adb, "-s", serial, *args]
    if verbose:
        print("$ " + " ".join(command), flush=True)
    result = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )
    if verbose:
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n", flush=True)
        print(f"[DEBUG] exit={result.returncode}", flush=True)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True, help="seriale ADB selezionato dall'orchestratore")
    parser.add_argument("--verbose", action="store_true", help="mostra comandi ADB e output diagnostico")
    args = parser.parse_args()
    adb = os.environ.get("ADB", "adb")
    package = os.environ.get("CIAO_GUI_ANDROID_PACKAGE", "com.android.settings")

    try:
        installed = run(adb, args.serial, "shell", "pm", "path", package, verbose=args.verbose)
        if installed.returncode != 0 or "package:" not in installed.stdout:
            print(f"FAIL: package {package} non installato su {args.serial}.")
            print(installed.stdout.strip())
            return 1
        print(f"PASS: package {package} installato.")

        foreground = run(adb, args.serial, "shell", "dumpsys", "window", "windows", verbose=args.verbose)
        activity = run(adb, args.serial, "shell", "dumpsys", "activity", "activities", verbose=args.verbose)
        if foreground.returncode != 0 or activity.returncode != 0:
            print("FAIL: impossibile leggere lo stato foreground Android.")
            print((foreground.stdout + "\n" + activity.stdout).strip()[-4000:])
            return 1

        combined = foreground.stdout + "\n" + activity.stdout
        markers = ("mCurrentFocus", "mFocusedApp", "topResumedActivity", "ResumedActivity", "mResumedActivity")
        matches = [
            line.strip() for line in combined.splitlines()
            if package in line and any(marker in line for marker in markers)
        ]
        if not matches:
            print(f"FAIL: {package} non risulta in primo piano.")
            print(combined[-4000:])
            return 1
        print("PASS: Android Settings è in primo piano.")
        for line in matches[-4:]:
            print(line)
        print("ESITO: test d'integrazione Android Settings superato.")
        return 0
    except subprocess.TimeoutExpired as error:
        print(f"FAIL: timeout ADB: {error.cmd}")
        return 1
    except OSError as error:
        print(f"FAIL: errore ADB: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
