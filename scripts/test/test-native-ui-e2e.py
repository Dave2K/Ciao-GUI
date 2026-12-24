#!/usr/bin/env python3
"""Test UI end-to-end Native Slint su Desktop Linux/Windows o Android AVD."""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = "com.dave2k.ciaogui"
PORT = 8091
URL = f"http://127.0.0.1:{PORT}/mcp"
ACTIVE_TEST_GROUP = ""


class BlockedError(RuntimeError):
    """Prerequisito esterno non disponibile: il test non è stato eseguito."""


def desktop_build_root() -> Path:
    if sys.platform == "win32":
        host = "windows"
    elif sys.platform.startswith("linux"):
        host = "linux"
    else:
        raise BlockedError(f"Desktop UI E2E non supportato su {sys.platform}")
    return ROOT / "build" / host


class SlintMcp:
    def __init__(self, url: str = URL) -> None:
        self.url = url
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
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            result = json.loads(response.read().decode("utf-8"))
        if "error" in result:
            raise RuntimeError(result["error"].get("message", "errore JSON-RPC"))
        return result.get("result", {})

    def notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        payload = {"jsonrpc": "2.0", "method": method, "params": params or {}}
        request = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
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

    def connect(self) -> tuple[dict[str, Any], dict[str, Any]]:
        self.rpc(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "ciao-gui-ui-e2e", "version": "1.0"},
            },
        )
        self.notify("notifications/initialized")
        windows = self.tool("list_windows").get("windowHandles", [])
        if len(windows) != 1:
            raise RuntimeError(f"attesa una finestra Slint, trovate {len(windows)}")
        window = windows[0]
        properties = self.tool("get_window_properties", {"windowHandle": window})
        root = properties.get("rootElementHandle")
        if not root:
            raise RuntimeError("Slint non ha restituito rootElementHandle")
        return window, root

    def tree(self, root: dict[str, Any]) -> list[dict[str, Any]]:
        result = self.tool("get_element_tree", {"elementHandle": root, "maxElements": 1000})
        if result.get("truncated"):
            raise RuntimeError("albero UI oltre 1000 elementi: impossibile verificare tutti i controlli")
        return result.get("elements", [])

    def wait_element(
        self,
        root: dict[str, Any],
        predicate,
        description: str,
        *,
        present: bool = True,
        timeout: float = 8.0,
    ) -> dict[str, Any] | None:
        deadline = time.monotonic() + timeout
        last: list[dict[str, Any]] = []
        while time.monotonic() < deadline:
            last = self.tree(root)
            matches = [element for element in last if predicate(element)]
            if present and matches:
                return matches[0]
            if not present and not matches:
                return None
            time.sleep(0.2)
        if present:
            labels = [
                e.get("accessibleLabel", "")
                for e in last
                if e.get("accessibleLabel")
            ]
            raise RuntimeError(f"controllo non trovato: {description}; etichette viste: {labels[:30]}")
        raise RuntimeError(f"controllo ancora presente: {description}")

    def list_handle(self, root: dict[str, Any], hints: tuple[str, ...]) -> dict[str, Any]:
        elements = self.tree(root)
        discovered: list[str] = []
        for element in elements:
            # Slint MCP espone i nomi in camelCase; accettiamo anche snake_case
            # per mantenere il test compatibile con serializzazioni protobuf diverse.
            type_names_and_ids = element.get(
                "typeNamesAndIds", element.get("type_names_and_ids", [])
            )
            identifiers: list[str] = []
            for item in type_names_and_ids:
                if isinstance(item, dict):
                    identifier = item.get("id", item.get("elementId", ""))
                elif isinstance(item, str):
                    identifier = item
                else:
                    identifier = ""
                if identifier:
                    identifiers.append(str(identifier))
                    discovered.append(str(identifier))
            if element.get("handle") and any(
                hint in identifier for hint in hints for identifier in identifiers
            ):
                return element["handle"]

        # Distingue un ID realmente assente da un albero privo di debug info.
        diagnostic = ""
        if elements:
            first = elements[0]
            diagnostic = (
                f"; campi elemento: {sorted(first.keys())}; "
                f"debugInfoMissing={first.get('debugInfoMissing', 'non indicato')}"
            )
        raise RuntimeError(
            f"ListView non trovata per gli identificatori {hints}; "
            f"ID rilevati: {discovered[:40]}{diagnostic}"
        )

    def wait_element_scrolling(
        self,
        root: dict[str, Any],
        predicate,
        description: str,
        list_hints: tuple[str, ...],
        timeout: float = 15.0,
    ) -> dict[str, Any]:
        list_handle = self.list_handle(root, list_hints)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            elements = self.tree(root)
            matches = [element for element in elements if predicate(element)]
            if matches:
                return matches[0]
            self.tool("scroll_element", {"elementHandle": list_handle, "deltaY": -450})
            time.sleep(0.2)
        raise RuntimeError(f"elemento non trovato scorrendo la lista: {description}")

    def click_label_scrolling(
        self,
        root: dict[str, Any],
        label: str,
        list_hints: tuple[str, ...],
    ) -> None:
        element = self.wait_element_scrolling(
            root, lambda e: e.get("accessibleLabel") == label,
            label, list_hints,
        )
        self.click(element)

    def scroll_list_to_end(self, root: dict[str, Any], list_hints: tuple[str, ...]) -> None:
        list_handle = self.list_handle(root, list_hints)
        previous_labels = None
        stable_rounds = 0
        for _ in range(100):
            elements = self.tree(root)
            labels = tuple(sorted(
                element.get("accessibleLabel", "")
                for element in elements
                if element.get("accessibleLabel")
            ))
            if labels == previous_labels:
                stable_rounds += 1
                if stable_rounds >= 2:
                    return
            else:
                stable_rounds = 0
            previous_labels = labels
            self.tool("scroll_element", {"elementHandle": list_handle, "deltaY": -500})
            time.sleep(0.15)
        raise RuntimeError("ListView non ha raggiunto un fine corsa stabile")

    def by_label(self, root: dict[str, Any], label: str) -> dict[str, Any]:
        return self.wait_element(
            root,
            lambda e: e.get("accessibleLabel") == label and e.get("handle"),
            f"pulsante «{label}»",
        )  # type: ignore[return-value]

    def by_input(self, root: dict[str, Any], placeholder: str) -> dict[str, Any]:
        return self.wait_element(
            root,
            lambda e: e.get("accessiblePlaceholderText") == placeholder and e.get("handle"),
            f"campo «{placeholder}»",
        )  # type: ignore[return-value]

    def click(self, element: dict[str, Any]) -> None:
        self.tool("click_element", {"elementHandle": element["handle"]})

    def enter_text(self, root: dict[str, Any], placeholder: str, value: str) -> None:
        field = self.by_input(root, placeholder)
        self.click(field)
        self.tool("set_element_value", {"elementHandle": field["handle"], "value": value})

    def press_return(self, window: dict[str, Any]) -> None:
        self.tool(
            "dispatch_key_event",
            {"windowHandle": window, "text": "\n", "eventType": "PressAndRelease"},
        )

    def screenshot(self, window: dict[str, Any], path: Path) -> None:
        result = self.rpc("tools/call", {
            "name": "take_screenshot",
            "arguments": {"windowHandle": window},
        })
        for block in result.get("content", []):
            if block.get("type") == "image" and block.get("data"):
                path.write_bytes(base64.b64decode(block["data"]))
                return


def adb_run(adb: str, serial: str, *args: str, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [adb, "-s", serial, *args],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout,
        check=False,
    )


def choose_avd(adb: str) -> str:
    result = subprocess.run(
        [adb, "devices"],
        cwd=ROOT,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=15,
        check=False,
    )
    if result.returncode:
        raise BlockedError(f"adb devices fallito: {result.stdout.strip()}")
    online = [
        line.split()[0]
        for line in result.stdout.splitlines()[1:]
        if len(line.split()) >= 2 and line.split()[1] == "device"
    ]
    requested = os.environ.get("CIAO_GUI_ANDROID_SERIAL", "").strip()
    if requested:
        if requested not in online:
            raise BlockedError(f"AVD selezionato non disponibile: {requested}")
        candidates = [requested]
    else:
        candidates = online
    avds = []
    for serial in candidates:
        result = adb_run(adb, serial, "shell", "getprop", "ro.kernel.qemu")
        if result.returncode == 0 and result.stdout.strip() == "1":
            avds.append(serial)
    if len(avds) != 1:
        raise BlockedError(
            "nessun AVD autorizzato" if not avds
            else "più AVD autorizzati: impostare CIAO_GUI_ANDROID_SERIAL"
        )
    return avds[0]


def stop_android_app(adb: str, serial: str) -> None:
    stopped = adb_run(adb, serial, "shell", "am", "force-stop", PACKAGE)
    if stopped.returncode:
        raise RuntimeError(f"arresto processo Android fallito: {stopped.stdout.strip()}")


def restart_android_app(adb: str, serial: str) -> None:
    stop_android_app(adb, serial)
    started = adb_run(
        adb, serial, "shell", "am", "start", "-n", f"{PACKAGE}/.CiaoActivity",
        "--ez", "ciao_gui_ui_testing", "true",
    )
    if started.returncode:
        raise RuntimeError(f"avvio AVD fallito: {started.stdout.strip()}")


def run_android(adb: str) -> tuple[SlintMcp, Any, Any]:
    serial = choose_avd(adb)
    installed = adb_run(adb, serial, "shell", "pm", "path", PACKAGE)
    if installed.returncode or "package:" not in installed.stdout:
        raise BlockedError(f"{PACKAGE} non è installata sull'AVD {serial}")
    subprocess.run([adb, "-s", serial, "forward", "--remove", f"tcp:{PORT}"], cwd=ROOT,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    forward = subprocess.run(
        [adb, "-s", serial, "forward", f"tcp:{PORT}", f"tcp:{PORT}"],
        cwd=ROOT, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
    )
    if forward.returncode:
        raise BlockedError(f"adb forward fallito: {forward.stdout.strip()}")

    def restart() -> None:
        # La chiusura UI termina Activity e loop Slint, ma il processo Android
        # può restare vivo con il listener MCP ancora associato alla porta 8091.
        # Termina quindi il processo prima di creare una nuova NativeActivity.
        restart_android_app(adb, serial)
        client.android_exit_requested = False  # type: ignore[attr-defined]

    client = SlintMcp()
    client.android_adb = adb  # type: ignore[attr-defined]
    client.android_serial = serial  # type: ignore[attr-defined]
    client.android_exit_requested = False  # type: ignore[attr-defined]

    def cleanup() -> None:
        # Se il test si interrompe prima della chiusura finale, tenta prima
        # l'uscita tramite la stessa voce UI; il force-stop finale è un fallback.
        if not client.android_exit_requested:
            try:
                _, root = client.connect()
                quit_app_via_ui(client, root)
            except Exception as error:
                print(f"AVVISO: impossibile completare l'uscita UI Android: {error}", file=sys.stderr)
        # Anche dopo Esci il thread del server MCP può mantenere vivo il processo.
        # Chiude il processo residuo e rilascia sempre la porta prima di uscire.
        try:
            stop_android_app(adb, serial)
        except RuntimeError as error:
            print(f"AVVISO: arresto finale processo Android non riuscito: {error}", file=sys.stderr)
        subprocess.run(
            [adb, "-s", serial, "forward", "--remove", f"tcp:{PORT}"],
            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False,
        )

    return client, restart, cleanup


def run_desktop() -> tuple[SlintMcp, Any, Any]:
    cargo = shutil.which("cargo")
    if not cargo:
        raise BlockedError("cargo non disponibile")
    build_root = desktop_build_root()
    target = build_root / "native" / "cargo"
    report_dir = build_root / "test-reports"
    target.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(target)
    env["SLINT_EMIT_DEBUG_INFO"] = "1"
    build = subprocess.run(
        [
            cargo, "build", "--locked",
            "--manifest-path", str(ROOT / "sources" / "apps" / "native" / "Cargo.toml"),
            "--package", "ciao-gui-native", "--bin", "ciao-gui",
            "--features", "ui-testing",
        ],
        cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        check=False,
    )
    if build.returncode:
        raise RuntimeError("build Desktop UI-testing fallita:\n" + build.stdout[-12000:])

    executable = target / "debug" / ("ciao-gui.exe" if os.name == "nt" else "ciao-gui")
    if not executable.is_file():
        raise RuntimeError(f"eseguibile non trovato: {executable}")

    temp = tempfile.TemporaryDirectory(prefix="ciao-gui-ui-e2e-")
    data = Path(temp.name)
    env.update({
        "SLINT_MCP_PORT": str(PORT),
        "CIAO_GUI_TEST_DATA_DIR": str(data / "todo-data"),
        "CIAO_GUI_LOG_DIR": str(data / "logs"),
    })
    if os.name != "nt":
        env.update({
            "XDG_DATA_HOME": str(data / "data"),
            "XDG_CONFIG_HOME": str(data / "config"),
            "XDG_CACHE_HOME": str(data / "cache"),
        })
    for name in ("todo-data", "data", "config", "cache", "logs"):
        (data / name).mkdir(parents=True, exist_ok=True)
    log_path = report_dir / "native-ui-e2e-app.log"
    log = log_path.open("w", encoding="utf-8")
    process: subprocess.Popen | None = None

    def start() -> None:
        nonlocal process
        process = subprocess.Popen(
            [str(executable)], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
        )

    def restart() -> None:
        nonlocal process
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        start()

    def cleanup() -> None:
        if process and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        log.close()
        temp.cleanup()

    start()
    return SlintMcp(), restart, cleanup


def wait_server(client: SlintMcp, timeout: float = 45.0) -> tuple[dict[str, Any], dict[str, Any]]:
    deadline = time.monotonic() + timeout
    last_error = ""
    while time.monotonic() < deadline:
        try:
            return client.connect()
        except (OSError, RuntimeError, ValueError) as error:
            last_error = str(error)
            time.sleep(0.5)
    raise BlockedError(
        f"server MCP Slint non disponibile su {URL}: {last_error}. "
        "Android: avviare prima CIAO_GUI_UI_TESTING=1 bash scripts/run/run-androidOS.sh."
    )


def navigation_item(client: SlintMcp, root: dict[str, Any], label: str) -> dict[str, Any] | None:
    for element in client.tree(root):
        role = element.get("accessibleRole")
        if (
            element.get("accessibleLabel") == label
            and element.get("handle")
            and role in (1, "Button")
        ):
            return element
    return None


def navigate_to_page(client: SlintMcp, root: dict[str, Any], label: str) -> None:
    item = navigation_item(client, root, label)
    if item is None:
        client.click(client.by_label(root, "Apri navigazione"))
        item = client.wait_element(
            root,
            lambda e: e.get("accessibleLabel") == label
            and e.get("accessibleRole") in (1, "Button")
            and e.get("handle"),
            f"voce navigazione «{label}»",
        )
    client.click(item)


def navigate_to_todo(client: SlintMcp, root: dict[str, Any]) -> None:
    navigate_to_page(client, root, "To Do")


def wait_named_text(
    client: SlintMcp, root: dict[str, Any], element_id: str, contains: str | None,
) -> None:
    client.wait_element(
        root,
        lambda e: (
            any(
                element_id in item.get("id", "")
                for item in e.get("typeNamesAndIds", [])
                if isinstance(item, dict)
            )
            or (
                contains is not None
                and contains.casefold() in e.get("accessibleLabel", "").casefold()
            )
        ) and (
            bool(e.get("accessibleLabel")) if contains is None
            else contains.casefold() in e.get("accessibleLabel", "").casefold()
        ),
        f"{element_id} contiene «{contains or 'testo non vuoto'}»",
    )


def quit_app_via_ui(client: SlintMcp, root: dict[str, Any]) -> None:
    # Su layout stretti la navigazione è inizialmente raccolta.
    item = navigation_item(client, root, "Esci")
    if item is None:
        client.click(client.by_label(root, "Apri navigazione"))
        item = client.wait_element(
            root,
            lambda e: e.get("accessibleLabel") == "Esci"
            and e.get("accessibleRole") in (1, "Button")
            and e.get("handle"),
            "voce navigazione «Esci»",
        )
    client.click(item)

    # Attende che Android abbia effettivamente rimosso l'Activity in primo piano.
    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        activities = adb_run(
            client.android_adb, client.android_serial,
            "shell", "dumpsys", "activity", "activities",
        )
        resumed = [
            line for line in activities.stdout.splitlines()
            if ("mResumedActivity" in line or "topResumedActivity" in line)
            and PACKAGE in line
        ]
        if activities.returncode == 0 and not resumed:
            client.android_exit_requested = True  # type: ignore[attr-defined]
            return
        time.sleep(0.25)
    raise RuntimeError("la voce UI «Esci» non ha chiuso l'Activity Android")


def functional_flow(client: SlintMcp, window: dict[str, Any], root: dict[str, Any]) -> None:
    stamp = datetime.now().strftime("%H%M%S%f")
    global ACTIVE_TEST_GROUP
    group = f"E2E gruppo {stamp}"
    task = f"E2E attività {stamp}"
    navigate_to_page(client, root, "Ciao")
    client.enter_text(root, "Il tuo nome", "E2E")
    client.click(client.by_label(root, "Saluta"))
    wait_named_text(client, root, "greeting_text", "E2E")

    navigate_to_page(client, root, "Indovinello")
    # Il segreto è casuale e non viene esposto all'automazione: lo individuiamo
    # usando esclusivamente il feedback visibile, come farebbe un giocatore.
    # La ricerca binaria garantisce la vittoria in non più di 7 tentativi.
    lower, upper = 1, 100
    guess = 50
    attempts = 0
    while True:
        client.enter_text(root, "La tua ipotesi", str(guess))
        client.press_return(window)
        attempts += 1
        outcome = client.wait_element(
            root,
            lambda e: (
                e.get("accessibleLabel", "").startswith(f"Il numero {guess} è troppo basso.")
                or e.get("accessibleLabel", "").startswith(f"Il numero {guess} è troppo alto.")
                or e.get("accessibleLabel", "").startswith("Hai indovinato in ")
            ),
            f"messaggio di esito del tentativo {guess}",
        )
        message = outcome.get("accessibleLabel", "")
        if message.startswith("Hai indovinato in "):
            expected = f"Hai indovinato in {attempts} tentativi!"
            if not message.startswith(expected):
                raise RuntimeError(
                    f"vittoria rilevata ma conteggio tentativi errato: atteso «{expected}», "
                    f"ricevuto «{message}»"
                )
            break
        if message.startswith(f"Il numero {guess} è troppo basso."):
            lower = guess + 1
        elif message.startswith(f"Il numero {guess} è troppo alto."):
            upper = guess - 1
        else:
            raise RuntimeError(f"feedback Indovinello non riconosciuto: {message!r}")
        if lower > upper:
            raise RuntimeError("feedback Indovinello incoerente: intervallo dei numeri esaurito")
        guess = (lower + upper) // 2


    navigate_to_todo(client, root)

    client.enter_text(root, "Nuovo gruppo", group)
    client.click(client.by_label(root, "Aggiungi gruppo"))
    ACTIVE_TEST_GROUP = group
    group_label = f"Seleziona gruppo: {group}"
    client.wait_element_scrolling(
        root, lambda e: e.get("accessibleLabel") == group_label,
        group_label, ("group_list", "group-list", "mobile_rows_list", "mobile-rows-list"),
    )

    # add_group seleziona già il nuovo gruppo e lo espande; su mobile un ulteriore
    # tocco sulla riga lo richiuderebbe, nascondendo l’attività appena creata.
    client.enter_text(root, "Nuova attività", task)
    client.click(client.by_label(root, "Aggiungi attività"))
    task_open = f"Completa attività: {task}"
    client.wait_element_scrolling(
        root, lambda e: e.get("accessibleLabel") == task_open,
        task_open, ("task_list", "task-list", "mobile_rows_list", "mobile-rows-list"),
    )

    client.click_label_scrolling(root, task_open, ("task_list", "task-list", "mobile_rows_list", "mobile-rows-list"))
    task_done = f"Riapri attività: {task}"
    client.wait_element(root, lambda e: e.get("accessibleLabel") == task_done, task_done)

    # Il riavvio è intenzionale: verifica che gruppo, attività e completamento
    # siano stati realmente scritti nello storage dell'applicazione.
    restart_marker = getattr(client, "restart", None)
    if restart_marker:
        if hasattr(client, "android_serial"):
            quit_app_via_ui(client, root)
        restart_marker()
        window, root = wait_server(client)
    navigate_to_todo(client, root)
    client.click_label_scrolling(root, group_label, ("group_list", "group-list", "mobile_rows_list", "mobile-rows-list"))
    client.wait_element_scrolling(
        root, lambda e: e.get("accessibleLabel") == task_done,
        task_done, ("task_list", "task-list", "mobile_rows_list", "mobile-rows_list"),
    )

    client.click_label_scrolling(root, task_done, ("task_list", "task-list", "mobile_rows_list", "mobile-rows_list"))
    client.wait_element_scrolling(
        root, lambda e: e.get("accessibleLabel") == task_open,
        task_open, ("task_list", "task-list", "mobile_rows_list", "mobile-rows_list"),
    )

    # La cancellazione dell'attività è distinta dalla cancellazione del gruppo.
    client.click_label_scrolling(root, f"Elimina attività: {task}", ("task_list", "task-list", "mobile_rows_list", "mobile-rows_list"))
    client.press_return(window)
    client.wait_element(
        root, lambda e: e.get("accessibleLabel") in {task_open, task_done},
        f"controlli attività {task}", present=False,
    )

    if restart_marker:
        if hasattr(client, "android_serial"):
            quit_app_via_ui(client, root)
        restart_marker()
        window, root = wait_server(client)
    navigate_to_todo(client, root)
    client.click_label_scrolling(root, group_label, ("group_list", "group-list", "mobile_rows_list", "mobile-rows-list"))
    client.wait_element(root, lambda e: e.get("accessibleLabel") == group_label, group_label)
    client.wait_element(
        root, lambda e: e.get("accessibleLabel") in {task_open, task_done},
        f"attività {task} dopo riavvio", present=False,
    )

    client.click_label_scrolling(root, f"Elimina gruppo: {group}", ("group_list", "group-list", "mobile_rows_list", "mobile-rows_list"))
    client.press_return(window)
    client.wait_element(root, lambda e: e.get("accessibleLabel") == group_label,
                        group_label, present=False)

    if restart_marker:
        if hasattr(client, "android_serial"):
            quit_app_via_ui(client, root)
        restart_marker()
        window, root = wait_server(client)
        navigate_to_todo(client, root)
        client.scroll_list_to_end(root, ("group_list", "group-list", "mobile_rows_list", "mobile-rows_list"))
        client.wait_element(root, lambda e: e.get("accessibleLabel") == group_label,
                            group_label, present=False)

    print(f"PASS: Indovinello vinto tramite UI in {attempts} tentativi; messaggio di vittoria e conteggio verificati.")
    print("PASS: navigazione Ciao/Indovinello/To Do e invio dei rispettivi moduli.")
    print("PASS: creazione gruppo e attività tramite controlli UI.")
    print("PASS: completamento e riapertura dell'attività.")
    print("PASS: persistenza di gruppo, attività e stato dopo riavvio.")
    print("PASS: eliminazione attività e persistenza dopo riavvio.")
    print("PASS: eliminazione gruppo e persistenza dell'eliminazione dopo riavvio.")
    if hasattr(client, "android_serial"):
        quit_app_via_ui(client, root)
        print("PASS: uscita dall'app tramite la voce UI «Esci»; Activity non più in primo piano.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Test UI Native Slint Desktop/Android.")
    parser.add_argument("--target", choices=("desktop", "android"), required=True)
    args = parser.parse_args()
    client: SlintMcp | None = None
    cleanup = lambda: None
    try:
        if args.target == "desktop":
            client, restart, cleanup = run_desktop()
        else:
            adb = os.environ.get("ADB", "adb")
            if shutil.which(adb) is None:
                raise BlockedError(f"ADB non disponibile: {adb}")
            client, restart, cleanup = run_android(adb)
        client.restart = restart  # type: ignore[attr-defined]
        window, root = wait_server(client)
        if args.target == "android":
            # L'APK può essere già aperto (anche prima dell'avvio della suite).
            # Chiuderlo dalla UI e rilanciarlo: il flusso E2E parte sempre da
            # un'istanza pulita, senza riutilizzare uno stato precedente.
            quit_app_via_ui(client, root)
            restart()
            window, root = wait_server(client)
            print("PASS: eventuale istanza Android precedente chiusa tramite UI «Esci»; app riavviata prima degli scenari E2E.")
        functional_flow(client, window, root)
        print(f"ESITO: UI E2E {args.target} superato.")
        return 0
    except BlockedError as error:
        print(f"BLOCKED: UI E2E {args.target}: {error}")
        return 2
    except (OSError, RuntimeError, subprocess.TimeoutExpired, urllib.error.URLError) as error:
        print(f"FAIL: UI E2E {args.target}: {error}")
        if client:
            try:
                windows = client.tool("list_windows").get("windowHandles", [])
                if windows:
                    properties = client.tool("get_window_properties", {"windowHandle": windows[0]})
                    root = properties.get("rootElementHandle")
                    if root:
                        if ACTIVE_TEST_GROUP:
                            navigate_to_todo(client, root)
                            delete_label = f"Elimina gruppo: {ACTIVE_TEST_GROUP}"
                            delete_control = client.wait_element_scrolling(
                                root, lambda e: e.get("accessibleLabel") == delete_label,
                                delete_label, ("group_list", "group-list", "mobile_rows_list", "mobile-rows-list"), timeout=3.0,
                            )
                            if delete_control:
                                client.click(delete_control)
                                client.press_return(windows[0])
                        report = desktop_build_root() / "test-reports"
                        report.mkdir(parents=True, exist_ok=True)
                        client.screenshot(windows[0], report / f"{args.target}-ui-e2e-failure.png")
            except Exception:
                pass
        return 1
    finally:
        cleanup()


if __name__ == "__main__":
    raise SystemExit(main())
