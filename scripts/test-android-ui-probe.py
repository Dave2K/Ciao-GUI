#!/usr/bin/env python3
"""Probe non distruttivo della UI Android con priorità agli emulatori AVD nella fase corrente."""

from __future__ import annotations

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
ROOT = Path(__file__).resolve().parents[1]


def adb_run(adb: str, serial: str, *args: str, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [adb, "-s", serial, *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )


def main() -> int:
    adb = os.environ.get("ADB", "adb")
    if shutil.which(adb) is None:
        print(f"BLOCKED: comando ADB non disponibile: {adb}")
        return 2

    serial = os.environ.get("CIAO_GUI_ANDROID_SERIAL", "").strip()
    try:
        devices = subprocess.run(
            [adb, "devices"], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=15, check=False,
        )
        if devices.returncode != 0:
            print(f"BLOCKED: adb devices non riuscito: {devices.stdout.strip()}")
            return 2
        online = [
            line.split()[0] for line in devices.stdout.splitlines()[1:]
            if len(line.split()) >= 2 and line.split()[1] == "device"
        ]
        if serial and serial not in online:
            print(f"BLOCKED: emulatore AVD selezionato non disponibile: {serial}")
            return 2
        candidates = [serial] if serial else online
        # Questo probe usa gli AVD come target prioritario della fase corrente.
        emulators = []
        for candidate in candidates:
            qemu = adb_run(adb, candidate, "shell", "getprop", "ro.kernel.qemu", timeout=10)
            if qemu.returncode == 0 and qemu.stdout.strip() == "1":
                emulators.append(candidate)
        if not emulators:
            print("BLOCKED: nessun emulatore Android AVD autorizzato per la verifica corrente.")
            return 2
        if len(emulators) != 1:
            print("BLOCKED: più emulatori AVD disponibili; impostare CIAO_GUI_ANDROID_SERIAL.")
            return 2
        serial = emulators[0]

        installed = adb_run(adb, serial, "shell", "pm", "path", PACKAGE)
        if installed.returncode != 0 or "package:" not in installed.stdout:
            print(f"FAIL: {PACKAGE} non è installata sull'emulatore {serial}.")
            return 1

        launch = adb_run(
            adb, serial, "shell", "monkey", "-p", PACKAGE,
            "-c", "android.intent.category.LAUNCHER", "1",
        )
        if launch.returncode != 0 or "Events injected: 1" not in launch.stdout:
            print(f"FAIL: impossibile avviare Ciao-GUI: {launch.stdout.strip()}")
            return 1

        deadline = time.monotonic() + 30
        foreground = ""
        while time.monotonic() < deadline:
            window = adb_run(adb, serial, "shell", "dumpsys", "window", "windows")
            activity = adb_run(adb, serial, "shell", "dumpsys", "activity", "activities")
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
            timeout=30, check=False,
        )
        if binary.returncode != 0 or not binary.stdout.startswith(b"\x89PNG\r\n\x1a\n"):
            print("FAIL: ADB non ha restituito uno screenshot PNG valido.")
            return 1
        screenshot.write_bytes(binary.stdout)
        if len(binary.stdout) < 1024:
            print(f"FAIL: screenshot anormalmente piccolo ({len(binary.stdout)} byte).")
            return 1

        remote_xml = "/sdcard/window-ciao-gui.xml"
        dump = adb_run(adb, serial, "shell", "uiautomator", "dump", "--compressed", remote_xml, timeout=40)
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
        return 0
    except subprocess.TimeoutExpired as error:
        print(f"FAIL: timeout ADB durante il probe: {error.cmd}")
        return 1
    except OSError as error:
        print(f"FAIL: errore I/O durante il probe UI Android: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
