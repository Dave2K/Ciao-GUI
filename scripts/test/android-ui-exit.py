#!/usr/bin/env python3
"""Chiude un'istanza Android tramite la voce «Esci» usando il server MCP Slint."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from typing import Any

PACKAGE = "com.dave2k.ciaogui"
URL = "http://127.0.0.1:8091/mcp"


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


class SlintMcp:
    def __init__(self) -> None:
        self.request_id = 0

    def rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self.request_id += 1
        payload = {
            "jsonrpc": "2.0",
            "id": self.request_id,
            "method": method,
            "params": params or {},
        }
        request = urllib.request.Request(
            URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
        if "error" in result:
            raise RuntimeError(result["error"].get("message", "errore JSON-RPC Slint MCP"))
        return result.get("result", {})

    def notify(self, method: str) -> None:
        request = urllib.request.Request(
            URL,
            data=json.dumps({"jsonrpc": "2.0", "method": method, "params": {}}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            response.read()

    def tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        result = self.rpc("tools/call", {"name": name, "arguments": arguments or {}})
        if result.get("isError"):
            blocks = result.get("content", [])
            detail = blocks[0].get("text", "errore MCP") if blocks else "errore MCP"
            raise RuntimeError(detail)
        for block in result.get("content", []):
            if block.get("type") == "text":
                try:
                    return json.loads(block["text"])
                except (KeyError, json.JSONDecodeError):
                    continue
        return result

    def connect(self) -> dict[str, Any]:
        self.rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "ciao-gui-android-exit", "version": "1.0"},
            },
        )
        self.notify("notifications/initialized")
        windows = self.tool("list_windows").get("windowHandles", [])
        if len(windows) != 1:
            raise RuntimeError(f"attesa una finestra Slint, trovate {len(windows)}")
        properties = self.tool("get_window_properties", {"windowHandle": windows[0]})
        root = properties.get("rootElementHandle")
        if not root:
            raise RuntimeError("Slint non ha restituito rootElementHandle")
        return root

    def tree(self, root: dict[str, Any]) -> list[dict[str, Any]]:
        result = self.tool("get_element_tree", {"elementHandle": root, "maxElements": 1000})
        if result.get("truncated"):
            raise RuntimeError("albero UI Slint oltre 1000 elementi")
        return result.get("elements", [])

    def find_button(self, root: dict[str, Any], label: str) -> dict[str, Any] | None:
        for element in self.tree(root):
            if (
                element.get("accessibleLabel") == label
                and element.get("handle")
                and element.get("accessibleRole") in (1, "Button")
            ):
                return element
        return None

    def click(self, element: dict[str, Any]) -> None:
        self.tool("click_element", {"elementHandle": element["handle"]})


def close_existing_app(adb: str, serial: str) -> None:
    process = adb_run(adb, serial, "shell", "pidof", PACKAGE)
    if process.returncode or not process.stdout.strip():
        print("Nessuna istanza Ciao-GUI attiva da chiudere.")
        return

    if not app_is_foreground(adb, serial):
        started = adb_run(adb, serial, "shell", "am", "start", "-n", f"{PACKAGE}/.CiaoActivity")
        if started.returncode:
            raise RuntimeError(f"impossibile portare Ciao-GUI in primo piano: {started.stdout.strip()}")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and not app_is_foreground(adb, serial):
            time.sleep(0.25)
        if not app_is_foreground(adb, serial):
            raise RuntimeError("Ciao-GUI è attiva ma non è stato possibile portarla in primo piano")

    client = SlintMcp()
    try:
        root = client.connect()
    except (OSError, RuntimeError, ValueError, urllib.error.URLError) as error:
        raise RuntimeError(
            "l'istanza attiva non espone il server MCP Slint; UiAutomator non può leggere "
            "i controlli disegnati da Slint. Chiudi manualmente l'app usando la voce "
            "«Esci» e rilancia il comando. Nessuna chiusura alternativa è stata eseguita. "
            f"Dettaglio MCP: {error}"
        ) from error

    exit_item = client.find_button(root, "Esci")
    if exit_item is None:
        navigation = client.find_button(root, "Apri navigazione")
        if navigation is None:
            raise RuntimeError("MCP Slint attivo, ma non trovo «Esci» né «Apri navigazione»")
        client.click(navigation)
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            exit_item = client.find_button(root, "Esci")
            if exit_item is not None:
                break
            time.sleep(0.2)

    if exit_item is None:
        raise RuntimeError("voce Slint «Esci» non trovata dopo l'apertura della navigazione")

    client.click(exit_item)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if not app_is_foreground(adb, serial):
            print("PASS: istanza Android precedente chiusa tramite la voce UI Slint «Esci».")
            return
        time.sleep(0.25)
    raise RuntimeError("la voce UI Slint «Esci» non ha chiuso l'Activity Android")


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
