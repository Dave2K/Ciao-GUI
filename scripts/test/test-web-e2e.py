#!/usr/bin/env python3
"""Esegue smoke test browser locali della Web UI Ciao-GUI con Playwright."""

from __future__ import annotations

import argparse
import json
import os
import platform
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = ROOT / "sources" / "apps" / "web"
HOST = {"Windows": "windows", "Linux": "linux", "Darwin": "macos"}.get(platform.system(), platform.system().lower())
sys.path.insert(0, str(ROOT))
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)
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


def web_e2e_paths(config_path: str | None = None) -> dict[str, Path]:
    host_ids = {"linux": "host.kubuntu", "windows": "host.windows", "macos": "host.macos"}
    host_id = host_ids.get(HOST)
    native_target_ids = {
        "linux": "target.native-linux-desktop",
        "windows": "target.native-windows-desktop",
        "macos": "target.native-macos-desktop",
    }
    native_target_id = native_target_ids.get(HOST)
    if host_id is None or native_target_id is None:
        raise ProjectConfigError(f"Host Web E2E non supportato: {HOST}")
    project = load_project_config(ROOT, config_path)
    return {
        "report_dir": resolve_build_layout_path(
            ROOT, project, host_id, native_target_id, "test-reports",
        ),
        "cargo_target_dir": resolve_build_layout_path(
            ROOT, project, host_id, "target.web-browser", "web/cargo",
        ),
        "trunk_build_dist": resolve_build_layout_path(
            ROOT, project, host_id, "target.web-browser", "web/artifacts/e2e-dist",
        ),
        "log_dir": resolve_build_layout_path(
            ROOT, project, host_id, "target.web-browser", "web/logs/e2e",
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Esegue smoke test browser Web con Playwright.")
    add_config_argument(parser)
    args = parser.parse_args(argv)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("BLOCKED: installare Playwright con: python3 -m pip install --user playwright")
        return 2

    trunk = os.environ.get("TRUNK", "trunk")
    if subprocess.run([trunk, "--version"], capture_output=True, check=False).returncode:
        print("BLOCKED: Trunk non disponibile nel PATH.")
        return 2

    try:
        paths = web_e2e_paths(args.config_path)
    except ProjectConfigError as error:
        print(f"BLOCKED: configurazione Web E2E non valida: {error}")
        return 2
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(paths["cargo_target_dir"])
    env["TRUNK_BUILD_DIST"] = str(paths["trunk_build_dist"])
    env["CIAO_GUI_LOG_DIR"] = str(paths["log_dir"])

    command = [
        trunk, "--config", "Trunk.toml", "serve",
        "--address", "127.0.0.1", "--port", "18080", "--no-autoreload",
    ]
    server_log = paths["report_dir"] / "web-e2e-trunk.log"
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
                text=True,
                start_new_session=(os.name != "nt"),
                creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0),
            )
        wait_for_server(server)

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            # 800 px mantiene il menu overlay e il workspace To Do desktop,
            # usato per creare e completare i dati iniziali del test.
            page = browser.new_page(viewport={"width": 680, "height": 800})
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


            # Il contesto browser è nuovo e isolato: i dati sintetici non toccano
            # l'archivio IndexedDB del browser personale.
            local_status = page.locator(".todo-page > p.todo-status:not(.cloud-status)")
            local_status.filter(has_text="Archivio locale pronto.").wait_for(timeout=15000)

            group_name = "E2E Gruppo Playwright"
            task_name = "E2E Attività Playwright"
            group_input = page.locator(".todo-mobile-create input[placeholder='Nuovo gruppo']")
            group_input.fill(group_name)
            page.locator(".todo-mobile-create button[aria-label='Crea gruppo']").click()
            group_row = page.locator(".todo-mobile-group:visible").filter(has_text=group_name)
            group_row.wait_for(state="visible", timeout=10000)
            local_status.filter(has_text="Modifiche salvate in questo browser.").wait_for(timeout=15000)
            record("To Do: creazione gruppo e salvataggio", group_row.is_visible())

            task_input = page.locator(".todo-mobile-create input[placeholder='Nuova attività']")
            task_input.fill(task_name)
            page.locator(".todo-mobile-create button[aria-label='Aggiungi attività']").click()
            task_row = page.locator(".todo-task:visible").filter(has_text=task_name)
            task_row.wait_for(state="visible", timeout=10000)
            local_status.filter(has_text="Modifiche salvate in questo browser.").wait_for(timeout=15000)
            record("To Do: creazione attività", task_row.is_visible())

            check_button = task_row.locator("button.todo-check")
            check_button.click()
            page.wait_for_function(
                "() => document.querySelector('.todo-task .todo-check')?.getAttribute('aria-pressed') === 'true'",
                timeout=10000,
            )
            local_status.filter(has_text="Modifiche salvate in questo browser.").wait_for(timeout=15000)

            def read_indexeddb_archive():
                return page.evaluate("""async () => await new Promise((resolve, reject) => {
                    const request = indexedDB.open("ciao-gui-local");
                    request.onerror = () => reject(request.error);
                    request.onsuccess = () => {
                        const database = request.result;
                        if (!database.objectStoreNames.contains("todo")) {
                            database.close();
                            reject(new Error("Object store todo assente"));
                            return;
                        }
                        const transaction = database.transaction("todo", "readonly");
                        const get = transaction.objectStore("todo").get("current");
                        get.onsuccess = () => resolve(get.result ?? null);
                        get.onerror = () => reject(get.error);
                        transaction.oncomplete = () => database.close();
                        transaction.onerror = () => reject(transaction.error);
                    };
                })""")

            stored_archive = read_indexeddb_archive()
            stored_group = next(
                (item for item in (stored_archive or {}).get("groups", []) if item.get("name") == group_name),
                None,
            )
            stored_task = next(
                (item for item in (stored_group or {}).get("tasks", []) if item.get("text") == task_name),
                None,
            )
            record(
                "IndexedDB: archivio e attività completata persistiti",
                stored_task is not None and stored_task.get("completed") is True,
            )

            page.reload(wait_until="domcontentloaded")
            # Il reload ripristina la schermata iniziale: riaprire To Do prima
            # di verificare che gruppo e attività siano stati recuperati.
            page.locator(".app-shell").wait_for(state="visible", timeout=30000)
            menu_toggle.wait_for(state="visible", timeout=10000)
            menu_toggle.click()
            sidebar.wait_for(state="visible", timeout=10000)
            sidebar.locator("button.sidebar-item").filter(has_text="To Do").click()
            page.locator(".todo-page").wait_for(state="visible", timeout=30000)
            local_status = page.locator(".todo-page > p.todo-status:not(.cloud-status)")
            local_status.filter(has_text="Archivio locale pronto.").wait_for(timeout=15000)
            group_row = page.locator(".todo-mobile-group:visible").filter(has_text=group_name)
            group_row.wait_for(state="visible", timeout=10000)
            group_row.locator("button.todo-mobile-group-select").click()
            task_row = page.locator(".todo-task:visible").filter(has_text=task_name)
            task_row.wait_for(state="visible", timeout=10000)
            record(
                "IndexedDB: gruppo e attività ripristinati dopo reload",
                task_row.locator("button.todo-check").get_attribute("aria-pressed") == "true",
            )

            # Un JSON malformato deve mostrare un errore e lasciare intatto
            # l'archivio IndexedDB già valido.
            before_invalid_import = read_indexeddb_archive()
            page.locator("input.todo-file-input").set_input_files({
                "name": "e2e-invalid.json",
                "mimeType": "application/json",
                "buffer": b'{"groups": [',
            })
            page.wait_for_function(
                """() => {
                    const status = document.querySelector(".todo-page > p.todo-status:not(.cloud-status)");
                    return status && status.textContent.includes("non è valido");
                }""",
                timeout=15000,
            )
            after_invalid_import = read_indexeddb_archive()
            record(
                "Import JSON: rifiuta file malformato senza modificare IndexedDB",
                after_invalid_import == before_invalid_import,
            )

            # Reimporta una variante sintetica dell'archivio creato dal test.
            # Il formato deriva da un archivio valido prodotto dall'app stessa.
            imported_archive = json.loads(json.dumps(before_invalid_import))
            imported_group_name = "E2E Gruppo Importato"
            imported_task_name = "E2E Attività Importata"
            imported_archive["groups"][0]["name"] = imported_group_name
            imported_archive["groups"][0]["tasks"][0]["text"] = imported_task_name
            imported_json = json.dumps(imported_archive, ensure_ascii=False)
            page.locator("input.todo-file-input").set_input_files({
                "name": "e2e-valid.json",
                "mimeType": "application/json",
                "buffer": imported_json.encode("utf-8"),
            })
            page.wait_for_function(
                """() => {
                    const status = document.querySelector(".todo-page > p.todo-status:not(.cloud-status)");
                    return status && status.textContent.includes("Archivio importato:");
                }""",
                timeout=15000,
            )
            after_valid_import = read_indexeddb_archive()
            imported_group = next(
                (item for item in (after_valid_import or {}).get("groups", [])
                 if item.get("name") == imported_group_name),
                None,
            )
            record(
                "Import JSON: sostituisce e persiste archivio valido",
                imported_group is not None
                and any(item.get("text") == imported_task_name for item in imported_group.get("tasks", [])),
            )

            # L'esportazione deve produrre un download JSON leggibile e
            # contenente esattamente i dati attualmente persistiti.
            with page.expect_download(timeout=15000) as download_info:
                page.locator("a[aria-label='Esporta archivio']").click()
            download = download_info.value
            exported_archive = json.loads(Path(download.path()).read_text(encoding="utf-8"))
            exported_group = next(
                (item for item in exported_archive.get("groups", [])
                 if item.get("name") == imported_group_name),
                None,
            )
            record(
                "Export JSON: download valido con archivio corrente",
                exported_group is not None
                and any(item.get("text") == imported_task_name for item in exported_group.get("tasks", [])),
                download.suggested_filename,
            )

            # Solo la fase di cleanup passa al layout mobile (<=700 px).
            # Il resto del test usa il workspace desktop a 800 px.
            page.set_viewport_size({"width": 680, "height": 800})
            group_row = page.locator(".todo-mobile-group").filter(has_text=imported_group_name)
            group_row.wait_for(state="visible", timeout=10000)
            group_row.locator("button.todo-mobile-group-select").click()
            task_row = page.locator(".todo-mobile-task-row:visible").filter(has_text=imported_task_name)
            task_row.wait_for(state="visible", timeout=10000)

            task_row.locator("button[aria-label='Elimina attività']").click()
            delete_dialog = page.get_by_role("alertdialog")
            delete_dialog.wait_for(state="visible")
            delete_dialog.get_by_role("button", name="Elimina").click()
            task_row.wait_for(state="detached", timeout=10000)
            local_status.filter(has_text="Modifiche salvate in questo browser.").wait_for(timeout=15000)
            record("To Do: eliminazione attività", not task_row.count())

            group_row.locator("button[aria-label='Elimina gruppo']").click()
            delete_dialog = page.get_by_role("alertdialog")
            delete_dialog.wait_for(state="visible")
            delete_dialog.get_by_role("button", name="Elimina").click()
            group_row.wait_for(state="detached", timeout=10000)
            local_status.filter(has_text="Modifiche salvate in questo browser.").wait_for(timeout=15000)
            final_archive = read_indexeddb_archive()
            record(
                "IndexedDB: eliminazione gruppo persistita",
                not any(item.get("name") == imported_group_name for item in (final_archive or {}).get("groups", [])),
            )

            record("Errori JavaScript runtime", not page_errors, "; ".join(page_errors[:3]))
            browser.close()

    except Exception as error:  # noqa: BLE001 - riportare il dettaglio del test nel report
        record("Esecuzione browser E2E", False, f"{type(error).__name__}: {error}")
    finally:
        if server is not None and server.poll() is None:
            if os.name == "nt":
                # Termina anche i processi figli avviati da Trunk (Cargo/rustc).
                subprocess.run(
                    ["taskkill", "/PID", str(server.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=10)
            else:
                try:
                    os.killpg(server.pid, signal.SIGTERM)
                    server.wait(timeout=10)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    try:
                        os.killpg(server.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass

    report_dir = paths["report_dir"]
    report_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "project": "Ciao-GUI",
        "host": HOST,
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
