#!/usr/bin/env python3
"""Esegue smoke test browser locali della Web UI Ciao-GUI con Playwright."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "sources" / "apps" / "web"
URL = "http://127.0.0.1:18080"


def wait_for_server(process: subprocess.Popen[str], timeout: float = 180.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Trunk terminato durante l'avvio (exit={process.returncode}).")
        try:
            with urllib.request.urlopen(URL, timeout=2) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.5)
    raise RuntimeError(f"Web UI non disponibile entro {timeout:.0f} secondi: {URL}")


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("BLOCKED: installare Playwright con: python3 -m pip install --user playwright")
        return 2

    trunk = os.environ.get("TRUNK", "trunk")
    if subprocess.run([trunk, "--version"], capture_output=True, check=False).returncode:
        print("BLOCKED: Trunk non disponibile nel PATH.")
        return 2

    build_root = ROOT / "build" / "linux"
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(build_root / "web" / "cargo")
    env["TRUNK_BUILD_DIST"] = str(build_root / "web" / "artifacts" / "e2e-dist")
    env["CIAO_GUI_LOG_DIR"] = str(build_root / "web" / "logs" / "e2e")

    command = [
        trunk, "--config", "Trunk.toml", "serve",
        "--address", "127.0.0.1", "--port", "18080", "--no-autoreload",
    ]
    server_log = build_root / "test-reports" / "web-e2e-trunk.log"
    server_log.parent.mkdir(parents=True, exist_ok=True)
    results: list[dict[str, str]] = []
    server: subprocess.Popen[str] | None = None

    def record(name: str, ok: bool, detail: str = "") -> None:
        status = "PASS" if ok else "FAIL"
        results.append({"name": name, "status": status, "detail": detail})
        print(f"[{status}] {name}" + (f": {detail}" if detail else ""))

    try:
        with server_log.open("w", encoding="utf-8") as log:
            server = subprocess.Popen(
                command, cwd=WEB_DIR, env=env, stdout=log, stderr=subprocess.STDOUT,
                text=True, start_new_session=True,
            )
        wait_for_server(server)

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            # 800 px mantiene attivo il menu overlay: da 860 px il CSS passa\n            # alla sidebar desktop permanente e nasconde il pulsante hamburger.\n            page = browser.new_page(viewport={"width": 800, "height": 800})
            page_errors: list[str] = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))

            response = page.goto(URL, wait_until="domcontentloaded", timeout=30000)
            page.locator(".app-shell").wait_for(state="visible", timeout=30000)
            record("Apertura Web UI", response is not None and response.status == 200)
            record("Titolo applicazione", page.title() == "Ciao-GUI", page.title())

            name = page.locator("#name")
            name.fill("Test Playwright")
            page.get_by_role("button", name="Saluta").click()
            greeting = page.locator(".greeting")
            greeting.wait_for()
            record("Flusso Ciao", "Test Playwright" in greeting.inner_text(), greeting.inner_text())

            # Il nome accessibile del pulsante hamburger può variare con
            # l'aggiornamento del DOM Leptos; la classe dedicata è stabile.
            menu_toggle = page.locator("button.menu-toggle")
            menu_toggle.wait_for(state="visible")
            menu_toggle.click()
            sidebar = page.locator("nav.sidebar.open")
            sidebar.wait_for(state="visible")
            sidebar.locator("button.sidebar-item").filter(has_text="Indovinello").click()
            page.locator("#guess-title").wait_for(state="visible")
            record("Navigazione Indovinello", page.locator("#guess-title").is_visible())

            menu_toggle.click()
            sidebar.wait_for(state="visible")
            sidebar.locator("button.sidebar-item").filter(has_text="To Do").click()
            todo_page = page.locator(".todo-page")
            todo_page.wait_for(state="visible")
            record("Navigazione To Do", todo_page.is_visible())

            record("Errori JavaScript runtime", not page_errors, "; ".join(page_errors[:3]))
            browser.close()

    except Exception as error:  # noqa: BLE001 - riportare il dettaglio del test nel report
        record("Esecuzione browser E2E", False, f"{type(error).__name__}: {error}")
    finally:
        if server is not None and server.poll() is None:
            try:
                os.killpg(server.pid, signal.SIGTERM)
                server.wait(timeout=10)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(server.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    report_dir = build_root / "test-reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "project": "Ciao-GUI",
        "host": "linux",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "url": URL,
        "results": results,
        "summary": {
            "PASS": sum(item["status"] == "PASS" for item in results),
            "FAIL": sum(item["status"] == "FAIL" for item in results),
        },
        "trunk_log": str(server_log.relative_to(ROOT)),
    }
    report_path = report_dir / "web-e2e-latest.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Report: {report_path.relative_to(ROOT)}")
    print(f"Log Trunk: {server_log.relative_to(ROOT)}")
    return 1 if report["summary"]["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
