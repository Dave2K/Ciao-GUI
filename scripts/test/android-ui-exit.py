#!/usr/bin/env python3
"""Chiude un'eventuale istanza Android in primo piano usando i controlli UI."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


PACKAGE = "com.dave2k.ciaogui"
WINDOW_DUMP = "/sdcard/ciao-gui-window.xml"


def adb_run(adb: str, serial: str, *args: str, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [adb, "-s", serial, *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )


def app_is_foreground(adb: str, serial: str) -> bool:
    result = adb_run(adb, serial, "shell", "dumpsys", "activity", "activities")
    if result.returncode:
        raise RuntimeError(f"dumpsys ActivityManager fallito: {result.stdout.strip()}")
    return any(
        PACKAGE in line
        for line in result.stdout.splitlines()
        if "mResumedActivity" in line or "topResumedActivity" in line
    )


def dump_ui(adb: str, serial: str) -> ET.Element:
    result = adb_run(adb, serial, "shell", "uiautomator", "dump", "--compressed", WINDOW_DUMP)
    if result.returncode:
        raise RuntimeError(f"dump gerarchia UI Android fallito: {result.stdout.strip()}")
    result = adb_run(adb, serial, "exec-out", "cat", WINDOW_DUMP)
    if result.returncode:
        raise RuntimeError(f"lettura gerarchia UI Android fallita: {result.stdout.strip()}")
    try:
        return ET.fromstring(result.stdout)
    except ET.ParseError as error:
        raise RuntimeError(f"gerarchia UI Android non valida: {error}") from error


def find_label(root: ET.Element, label: str) -> ET.Element | None:
    for node in root.iter("node"):
        if node.attrib.get("text", "").strip() == label or node.attrib.get("content-desc", "").strip() == label:
            return node
    return None


def tap_node(adb: str, serial: str, node: ET.Element) -> None:
    bounds = node.attrib.get("bounds", "")
    match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
    if not match:
        raise RuntimeError(f"coordinate UI non disponibili per il controllo: {bounds!r}")
    left, top, right, bottom = map(int, match.groups())
    x, y = (left + right) // 2, (top + bottom) // 2
    result = adb_run(adb, serial, "shell", "input", "tap", str(x), str(y))
    if result.returncode:
        raise RuntimeError(f"tocco UI Android fallito: {result.stdout.strip()}")


def close_existing_app(adb: str, serial: str) -> None:
    if not app_is_foreground(adb, serial):
        process = adb_run(adb, serial, "shell", "pidof", PACKAGE)
        if process.returncode or not process.stdout.strip():
            print("Nessuna istanza Ciao-GUI attiva da chiudere.")
            return
        started = adb_run(adb, serial, "shell", "am", "start", "-n", f"{PACKAGE}/.CiaoActivity")
        if started.returncode:
            raise RuntimeError(f"impossibile portare Ciao-GUI in primo piano: {started.stdout.strip()}")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not app_is_foreground(adb, serial):
            time.sleep(0.25)
        if not app_is_foreground(adb, serial):
            raise RuntimeError("Ciao-GUI è attiva ma non è stato possibile portarla in primo piano")

    hierarchy = dump_ui(adb, serial)
    exit_node = find_label(hierarchy, "Esci")
    if exit_node is None:
        navigation_node = find_label(hierarchy, "Apri navigazione")
        if navigation_node is None:
            raise RuntimeError(
                "app Ciao-GUI in primo piano, ma la gerarchia UI non espone "
                "«Esci» né «Apri navigazione»; nessuna chiusura alternativa eseguita"
            )
        tap_node(adb, serial, navigation_node)
        time.sleep(0.5)
        hierarchy = dump_ui(adb, serial)
        exit_node = find_label(hierarchy, "Esci")

    if exit_node is None:
        raise RuntimeError("voce UI «Esci» non trovata dopo l'apertura della navigazione")

    tap_node(adb, serial, exit_node)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not app_is_foreground(adb, serial):
            print("PASS: istanza Android precedente chiusa tramite la voce UI «Esci».")
            return
        time.sleep(0.25)
    raise RuntimeError("la voce UI «Esci» non ha chiuso l'Activity Android")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb")
    parser.add_argument("--serial", required=True)
    args = parser.parse_args()
    try:
        close_existing_app(args.adb, args.serial)
        return 0
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        print(f"ERRORE: chiusura UI Android iniziale fallita: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
