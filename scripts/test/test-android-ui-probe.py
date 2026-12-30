#!/usr/bin/env python3
"""Probe non distruttivo della UI Android.

Senza un seriale fornito da un orchestratore, delega selezione e lifecycle
all’App Test Runner, che conserva gli AVD preesistenti e chiude quelli avviati.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

PACKAGE = "com.dave2k.ciaogui"
ROOT = Path(__file__).resolve().parents[2]
VERBOSE = False
sys.path.insert(0, str(ROOT / "tools" / "android"))
from app_process import AndroidAppProcessError, force_stop_and_verify  # noqa: E402
from avd_selection import AvdSelectionError, choose_running_avd, resolve_emulator_path  # noqa: E402


def adb_run(adb: str, serial: str, *args: str) -> subprocess.CompletedProcess[str]:
    command = [adb, "-s", serial, *args]
    if VERBOSE:
        print("$ " + " ".join(command), flush=True)
    result = subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if VERBOSE:
        if result.stdout:
            print(result.stdout, end="" if result.stdout.endswith("\n") else "\n", flush=True)
        print(f"[DEBUG] exit={result.returncode}", flush=True)
    return result


def main() -> int:
    global VERBOSE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose", action="store_true", help="mostra comandi ADB e output diagnostico")
    device = parser.add_mutually_exclusive_group()
    device.add_argument("--serial", help="seriale ADB selezionato dall'orchestratore")
    device.add_argument("--avd-name", help="nome AVD da usare in questa esecuzione")
    args = parser.parse_args()
    VERBOSE = args.verbose
    adb = os.environ.get("ADB", "adb")
    if shutil.which(adb) is None:
        print(f"BLOCKED: comando ADB non disponibile: {adb}")
        return 2

    serial = (args.serial or os.environ.get("CIAO_GUI_ANDROID_SERIAL", "")).strip()
    if not serial:
        command = [
            sys.executable,
            str(ROOT / "tools" / "android" / "app-test-runner" / "app-test-runner.py"),
            "--scenario", "android_ui_probe",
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
        installed = adb_run(adb, serial, "shell", "pm", "path", PACKAGE)
        if installed.returncode != 0 or "package:" not in installed.stdout:
            print(f"FAIL: {PACKAGE} non è installata sull'emulatore {serial}.")
            return 1

        prelaunch = force_stop_and_verify(adb, serial, PACKAGE)
        print(
            "PASS: processo precedente arrestato e verificato "
            f"(PID precedente: {prelaunch['pid_before'] or 'assente'})."
        )
        launch = adb_run(
            adb, serial, "shell", "monkey", "-p", PACKAGE,
            "-c", "android.intent.category.LAUNCHER", "1",
        )
        if launch.returncode != 0 or "Events injected: 1" not in launch.stdout:
            print(f"FAIL: impossibile avviare Ciao-GUI: {launch.stdout.strip()}")
            return 1

        foreground = ""
        while True:
            window = adb_run(adb, serial, "shell", "dumpsys", "window", "windows")
            activity = adb_run(adb, serial, "shell", "dumpsys", "activity", "activities")
            if window.returncode != 0 or activity.returncode != 0:
                raise AndroidAppProcessError(
                    f"Impossibile leggere lo stato UI Android: "
                    f"window={window.returncode}; activity={activity.returncode}; "
                    f"{(window.stdout + chr(10) + activity.stdout)[-2000:]}"
                )
            combined = window.stdout + "\n" + activity.stdout
            focused_lines = [
                line for line in combined.splitlines()
                if re.search(r"mCurrentFocus|mFocusedApp|topResumedActivity|ResumedActivity", line)
                and PACKAGE in line
            ]
            if focused_lines:
                foreground = "\\n".join(focused_lines)
                break
            time.sleep(1)
        if not foreground:
            print("FAIL: Ciao-GUI non risulta in primo piano dopo l'avvio.")
            print((window.stdout + "\n" + activity.stdout)[-5000:])
            return 1

        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        output = ROOT / "build" / "linux" / "test-reports" / "android-ui" / f"{serial}-{stamp}"
        output.mkdir(parents=True, exist_ok=True)
        screenshot = output / "screen.png"
        hierarchy = output / "hierarchy.xml"
        window_report = output / "window-state.txt"

        binary = subprocess.run(
            [adb, "-s", serial, "exec-out", "screencap", "-p"],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            check=False,
        )
        if binary.returncode != 0 or not binary.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
            print("FAIL: ADB non ha restituito uno screenshot PNG valido.")
            return 1
        screenshot.write_bytes(binary.stdout)
        if len(binary.stdout) < 1024:
            print(f"FAIL: screenshot anormalmente piccolo ({len(binary.stdout)} byte).")
            return 1

        remote_xml = "/sdcard/window-ciao-gui.xml"
        dump = adb_run(adb, serial, "shell", "uiautomator", "dump", "--compressed", remote_xml)
        if dump.returncode != 0 or "dumped to" not in dump.stdout.lower():
            print(f"BLOCKED: UIAutomator non ha prodotto la gerarchia: {dump.stdout.strip()}")
            print(f"Screenshot conservato: {screenshot.relative_to(ROOT)}")
            return 2
        xml_result = adb_run(adb, serial, "shell", "cat", remote_xml)
        if xml_result.returncode != 0 or "<hierarchy" not in xml_result.stdout:
            print("BLOCKED: impossibile leggere la gerarchia UIAutomator.")
            return 2
        hierarchy.write_text(xml_result.stdout, encoding="utf-8")
        adb_run(adb, serial, "shell", "rm", "-f", remote_xml)
        window_report.write_text(foreground, encoding="utf-8")

        try:
            root = ET.fromstring(xml_result.stdout)
            nodes = list(root.iter("node"))
            described = [
                node for node in nodes
                if any(node.attrib.get(key, "").strip() for key in ("text", "content-desc", "resource-id"))
            ]
            clickable = [node for node in nodes if node.attrib.get("clickable") == "true"]
        except ET.ParseError as error:
            print(f"BLOCKED: gerarchia UIAutomator XML non valida: {error}")
            return 2

        print(f"PASS: app installata e in primo piano sull'emulatore AVD {serial}.")
        print(f"PASS: screenshot PNG acquisito ({len(binary.stdout)} byte, {screenshot.relative_to(ROOT)}).")
        print(f"PASS: gerarchia UIAutomator acquisita ({len(nodes)} nodi).")
        print(f"Elementi con testo/descrizione/ID: {len(described)}; elementi cliccabili: {len(clickable)}.")
        print(f"Gerarchia: {hierarchy.relative_to(ROOT)}")
        print(f"Stato finestra: {window_report.relative_to(ROOT)}")
        if not clickable:
            print("LIMITAZIONE: UI Slint non espone controlli cliccabili a UIAutomator; interazioni coordinate/OCR non sono abilitate da questo probe.")
        else:
            print("UIAutomator espone controlli cliccabili: la prossima iterazione può automatizzare le azioni usando i nodi identificati.")
        print("NOTA: probe diagnostico non distruttivo; non modifica dati, non simula tocchi e non è un test funzionale UI.")
        cleanup = force_stop_and_verify(adb, serial, PACKAGE)
        print(
            "PASS: processo arrestato al termine della probe "
            f"(PID precedente: {cleanup['pid_before'] or 'assente'})."
        )
        return 0
    except AvdSelectionError as error:
        print(f"BLOCKED: selezione AVD: {error}")
        return 2
    except AndroidAppProcessError as error:
        print(f"FAIL: ciclo di vita processo app non riuscito: {error}")
        return 1
    except OSError as error:
        print(f"FAIL: errore I/O durante il probe UI Android: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
