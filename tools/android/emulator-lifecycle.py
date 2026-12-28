#!/usr/bin/env python3
"""Gestisce AVD o dispositivi Android fisici e il ciclo di vita di un'app.

Carica la sezione execution.tools.android.lifecycle da project.json. L'opzione -c FILE
seleziona una configurazione di progetto alternativa.
SDK, ADB ed Emulator vengono rilevati dall'ambiente tecnico.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from config import ConfigError, validate_boolean, validate_choice, validate_number  # noqa: E402
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config,
)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from avd_selection import AvdSelectionError, choose_avd, list_available_avds  # noqa: E402
from app_process import AndroidAppProcessError, force_stop_and_verify  # noqa: E402

APP_NAME = "Ciao-GUI"
APP_PACKAGE = "com.dave2k.ciaogui"
AVD_NAME: str | None = None
TIMEOUT = 10.0
ADB_TIMEOUT = 10.0
BOOT_TIMEOUT = 60.0
APP_TIMEOUT = 20.0
WAIT_TIME = 5.0
DRY_RUN = False
VERBOSE = False
CURRENT_STAGE = "inizializzazione"
FINAL_DIAGNOSTICS: dict[str, object] = {}
POLL_INTERVAL = 0.2
REMOTE_UI_XML = "/sdcard/ciao-gui-recents.xml"
ACTIVE_DEADLINE: float | None = None
ACTIVE_ADB: str | None = None
ACTIVE_SERIAL: str | None = None
ACTIVE_AVD_NAME: str | None = None
ACTIVE_EMULATOR_PROCESS: subprocess.Popen | None = None
AVD_STARTED_BY_SCRIPT = False
EMULATOR_POLICY = "keep_open"


class LifecycleError(RuntimeError):
    """Errore operativo che interrompe la procedura."""


class CommandTimeoutError(LifecycleError):
    """Un singolo comando esterno ha superato il proprio limite massimo."""


def show_step(number: int, title: str) -> None:
    global CURRENT_STAGE
    CURRENT_STAGE = title
    FINAL_DIAGNOSTICS["stage"] = title
    print(f"\n=== {number:02d} {title} ===", flush=True)


def debug(message: str) -> None:
    if VERBOSE:
        print(f"[DEBUG] {message}", flush=True)


def fail(message: str) -> None:
    raise LifecycleError(message)


def should_shutdown_emulator(*, is_emulator: bool, emulator_policy: str) -> bool:
    """La policy definisce lo stato finale, indipendentemente dallo stato iniziale."""
    return is_emulator and emulator_policy == "close_after"


def cleanup_owned_emulator_on_error() -> None:
    """Applica la policy close_after anche se la procedura termina con un errore."""
    global AVD_STARTED_BY_SCRIPT
    if EMULATOR_POLICY != "close_after" or not ACTIVE_ADB:
        return
    serial = ACTIVE_SERIAL
    try:
        if not serial and ACTIVE_AVD_NAME:
            serial = find_running_avd(ACTIVE_ADB, ACTIVE_AVD_NAME)
        if serial and serial.startswith("emulator-"):
            result = command(
                [ACTIVE_ADB, "-s", serial, "emu", "kill"],
                timeout=max(ADB_TIMEOUT, 5.0),
            )
            if result.returncode == 0:
                AVD_STARTED_BY_SCRIPT = False
                print(f"Cleanup di emergenza: AVD {ACTIVE_AVD_NAME} ({serial}) arrestato.", flush=True)
                return
            print(f"AVVISO: adb emu kill non riuscito: {result.stdout.strip()}", file=sys.stderr)
        process = ACTIVE_EMULATOR_PROCESS
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            AVD_STARTED_BY_SCRIPT = False
            print(f"Cleanup di emergenza: processo AVD {ACTIVE_AVD_NAME} terminato.", flush=True)
    except (OSError, subprocess.TimeoutExpired, LifecycleError) as error:
        print(f"AVVISO: cleanup di emergenza AVD non riuscito: {error}", file=sys.stderr)


def find_sdk() -> Path:
    candidates: list[Path] = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = os.environ.get(key, "").strip()
        if value:
            candidates.append(Path(value).expanduser())

    home = Path.home()
    if sys.platform == "win32":
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        if local_app_data:
            candidates.append(Path(local_app_data) / "Android" / "Sdk")
    elif sys.platform == "darwin":
        candidates.append(home / "Library" / "Android" / "sdk")
    candidates.append(home / "Android" / "Sdk")

    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    fail("Android SDK non trovato. Impostare ANDROID_HOME o ANDROID_SDK_ROOT.")
    raise AssertionError("unreachable")


def find_tool(env_name: str, sdk_path: Path, relative: str, executable: str) -> str:
    configured = os.environ.get(env_name, "").strip()
    if configured:
        candidate = Path(configured).expanduser()
        if candidate.is_file():
            return str(candidate)
        located = shutil.which(configured)
        if located:
            return located
        fail(f"{env_name} indica un eseguibile non trovato: {configured}")

    candidate = sdk_path / relative / executable
    if candidate.is_file():
        return str(candidate)
    located = shutil.which(executable)
    if located:
        return located
    fail(f"Comando {executable} non trovato. Percorso controllato: {candidate}")
    raise AssertionError("unreachable")


def command(
    args: list[str],
    *,
    timeout: float | None = None,
    check: bool = False,
) -> subprocess.CompletedProcess[str]:
    effective_timeout = timeout if timeout is not None else max(ADB_TIMEOUT, 1.0)
    debug(f"exec: {' '.join(args)} (timeout={effective_timeout:g}s)")
    if ACTIVE_DEADLINE is not None:
        remaining = ACTIVE_DEADLINE - time.monotonic()
        if remaining <= 0:
            fail(f"Tempo esaurito durante il comando: {' '.join(args)}")
        effective_timeout = min(effective_timeout, remaining)

    started = time.monotonic()
    process = None
    try:
        process = subprocess.Popen(
            args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        if 0 < WAIT_TIME < effective_timeout:
            try:
                output, _ = process.communicate(timeout=WAIT_TIME)
            except subprocess.TimeoutExpired as warning:
                elapsed = time.monotonic() - started
                partial = warning.output or ""
                if isinstance(partial, bytes):
                    partial = partial.decode(errors="replace")
                print(
                    f"WARNING [Android/lifecycle]: comando ancora in esecuzione dopo "
                    f"{elapsed:.1f}s; wait_time={WAIT_TIME:g}s, "
                    f"timeout={effective_timeout:g}s. Fase={CURRENT_STAGE}; "
                    f"AVD={AVD_NAME or 'n/d'}; seriale={ACTIVE_SERIAL or 'n/d'}; "
                    f"comando={' '.join(args)}. Continuo ad attendere; Ctrl+C interrompe. "
                    f"Ultimo output: {partial.strip()[-1000:] or 'nessun output.'}",
                    flush=True,
                )
                try:
                    output, _ = process.communicate(timeout=max(0.01, effective_timeout - elapsed))
                except subprocess.TimeoutExpired:
                    process.kill()
                    output, _ = process.communicate()
                    raise CommandTimeoutError(
                        f"TIMEOUT dopo {effective_timeout:g}s durante {CURRENT_STAGE}: "
                        f"{' '.join(args)}\n{(output or '').strip()[-3000:]}"
                    )
        else:
            try:
                output, _ = process.communicate(timeout=effective_timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                output, _ = process.communicate()
                raise CommandTimeoutError(
                    f"TIMEOUT dopo {effective_timeout:g}s durante {CURRENT_STAGE}: "
                    f"{' '.join(args)}\n{(output or '').strip()[-3000:]}"
                )
    except KeyboardInterrupt:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
        raise
    except OSError as error:
        fail(f"Impossibile eseguire {' '.join(args)}: {error}")

    result = subprocess.CompletedProcess(args, process.returncode, output or "")
    if check and result.returncode != 0:
        fail(f"Comando non riuscito ({result.returncode}): {' '.join(args)}\n{result.stdout.strip()}")
    return result


def adb_command(adb: str, *args: str, serial: str | None = None, timeout: float | None = None) -> subprocess.CompletedProcess[str]:
    argv = [adb]
    if serial:
        argv.extend(["-s", serial])
    argv.extend(args)
    return command(argv, timeout=timeout)


def device_rows(adb: str) -> list[tuple[str, str]]:
    result = adb_command(adb, "devices", "-l")
    if result.returncode != 0:
        return []
    rows: list[tuple[str, str]] = []
    for line in result.stdout.splitlines()[1:]:
        fields = line.split()
        if len(fields) >= 2:
            rows.append((fields[0], fields[1]))
    return rows


def avd_for_serial(adb: str, serial: str) -> str:
    result = adb_command(adb, "emu", "avd", "name", serial=serial, timeout=ADB_TIMEOUT)
    if result.returncode != 0:
        return ""
    return result.stdout.splitlines()[0].strip() if result.stdout.splitlines() else ""


def find_running_avd(adb: str, avd_name: str | None = None) -> str:
    wanted = avd_name or AVD_NAME
    if not wanted:
        return ""
    for serial, state in device_rows(adb):
        if serial.startswith("emulator-") and state == "device":
            if avd_for_serial(adb, serial) == wanted:
                return serial
    return ""


def wait_for(
    description: str,
    predicate: Callable[[], tuple[bool, str]],
    *, timeout: float | None = None,
) -> None:
    global ACTIVE_DEADLINE
    limit = TIMEOUT if timeout is None else timeout
    started = time.monotonic()
    deadline = started + limit
    last_detail = "nessun risultato"
    warned = False
    while True:
        ACTIVE_DEADLINE = deadline
        try:
            complete, detail = predicate()
            last_detail = detail or last_detail
            if complete:
                return
        except CommandTimeoutError:
            raise
        except LifecycleError as error:
            last_detail = str(error)
        finally:
            ACTIVE_DEADLINE = None

        now = time.monotonic()
        elapsed = now - started
        if not warned and 0 < WAIT_TIME < limit and elapsed >= WAIT_TIME:
            print(
                f"WARNING [Android/lifecycle]: {description} ancora in attesa "
                f"dopo {elapsed:.1f}s. Fase={CURRENT_STAGE}; AVD={AVD_NAME or 'n/d'}; "
                f"seriale={ACTIVE_SERIAL or 'n/d'}; wait_time={WAIT_TIME:g}s; "
                f"timeout={limit:g}s. Ultima risposta: {last_detail}. "
                "Continuo ad attendere; premi Ctrl+C per interrompere.",
                flush=True,
            )
            warned = True
        remaining = deadline - now
        if remaining <= 0:
            fail(
                f"TIMEOUT dopo {limit:g}s: {description} non confermata.\n"
                f"Fase: {CURRENT_STAGE}; AVD: {AVD_NAME or 'n/d'}; "
                f"seriale: {ACTIVE_SERIAL or 'n/d'}.\n"
                f"Ultima diagnostica: {last_detail}"
            )
        time.sleep(min(POLL_INTERVAL, remaining))


def app_is_open(adb: str, serial: str) -> tuple[bool, str]:
    result = adb_command(adb, "shell", "dumpsys", "activity", "recents", serial=serial, timeout=ADB_TIMEOUT)
    if result.returncode != 0:
        fail(
            "Impossibile determinare se l'app è aperta: "
            f"dumpsys activity recents exit={result.returncode}. "
            f"Dettaglio: {result.stdout.strip()[-1200:]}"
        )
    output = result.stdout.strip()
    if not output:
        fail("Impossibile determinare se l'app è aperta: dumpsys activity recents non ha restituito dati.")
    # Android può mantenere le task rimosse da Recenti nell'elenco interno
    # mHiddenTasks. Non sono schede visibili e non devono impedire il cleanup.
    matches = [
        line.strip()
        for line in output.splitlines()
        if APP_PACKAGE in line and not re.search(r"\bmHiddenTasks\s*=", line)
    ]
    return bool(matches), "\n".join(matches[-4:]) or f"Nessuna attività recente visibile per {APP_PACKAGE}."


def app_in_foreground(adb: str, serial: str) -> tuple[bool, str]:
    window = adb_command(adb, "shell", "dumpsys", "window", "windows", serial=serial, timeout=ADB_TIMEOUT)
    activity = adb_command(adb, "shell", "dumpsys", "activity", "activities", serial=serial, timeout=ADB_TIMEOUT)
    if window.returncode != 0 or activity.returncode != 0:
        fail(
            "Impossibile determinare se l'app è aperta: "
            f"dumpsys window exit={window.returncode}; "
            f"dumpsys activity exit={activity.returncode}. "
            f"Dettaglio: {(window.stdout + chr(10) + activity.stdout).strip()[-1200:]}"
        )
    combined = window.stdout + "\n" + activity.stdout
    if not combined.strip():
        fail("Impossibile determinare se l'app è aperta: ADB non ha restituito dati da dumpsys.")
    markers = ("mCurrentFocus", "mFocusedApp", "topResumedActivity", "ResumedActivity", "mResumedActivity")
    matches = [
        line.strip() for line in combined.splitlines()
        if APP_PACKAGE in line and any(marker in line for marker in markers)
    ]
    return bool(matches), "\n".join(matches[-4:]) or combined[-1200:].strip()


def read_recents_xml(adb: str, serial: str) -> str:
    dump = adb_command(
        adb, "shell", "uiautomator", "dump", "--compressed", REMOTE_UI_XML,
        serial=serial, timeout=TIMEOUT,
    )
    if dump.returncode != 0 or "dumped to" not in dump.stdout.lower():
        fail(f"UIAutomator non ha prodotto la gerarchia Recenti: {dump.stdout.strip()}")
    read = adb_command(adb, "shell", "cat", REMOTE_UI_XML, serial=serial, timeout=ADB_TIMEOUT)
    adb_command(adb, "shell", "rm", "-f", REMOTE_UI_XML, serial=serial, timeout=ADB_TIMEOUT)
    if read.returncode != 0 or "<hierarchy" not in read.stdout:
        fail(f"Impossibile leggere la gerarchia Recenti: {read.stdout.strip()}")
    return read.stdout


def normalized_app_label(value: str) -> frozenset[str]:
    """Normalizza le etichette UI, ignorando il suffisso descrittivo Android."""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    ascii_text = "".join(char for char in decomposed if not unicodedata.combining(char))
    tokens = re.findall(r"[a-z0-9]+", ascii_text)
    return frozenset(token for token in tokens if token != "android")


def app_card_bounds(xml_text: str) -> tuple[int, int, int, int] | None:
    root = ET.fromstring(xml_text)
    needle_name = normalized_app_label(APP_NAME)
    needle_package = APP_PACKAGE.casefold()

    # Pixel Launcher espone le schede come task_view_single e il nome
    # localizzato dell'app nel content-desc del nodo snapshot discendente.
    for card in root.iter("node"):
        resource_id = card.attrib.get("resource-id", "")
        if not resource_id.endswith(":id/task_view_single"):
            continue

        labels: list[str] = []
        for node in card.iter("node"):
            labels.extend((
                node.attrib.get("text", ""),
                node.attrib.get("content-desc", ""),
                node.attrib.get("resource-id", ""),
            ))
        package_match = any(needle_package in label.casefold() for label in labels)
        label_match = any(
            needle_name and normalized_app_label(label) == needle_name
            for label in labels if label
        )
        if not package_match and not label_match:
            continue

        bounds = card.attrib.get("bounds", "")
        match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
        if match and card.attrib.get("clickable") == "true":
            return tuple(map(int, match.groups()))

    # Compatibilità con launcher che espongono direttamente il nome/package
    # sotto un antenato cliccabile, senza task_view_single.
    parents: dict[ET.Element, ET.Element] = {}
    for parent in root.iter():
        for child in parent:
            parents[child] = parent

    for node in root.iter("node"):
        labels = (
            node.attrib.get("text", ""),
            node.attrib.get("content-desc", ""),
            node.attrib.get("resource-id", ""),
        )
        if not any(
            needle_package in label.casefold()
            or (needle_name and normalized_app_label(label) == needle_name)
            for label in labels
        ):
            continue
        candidate: ET.Element | None = node
        while candidate is not None:
            bounds = candidate.attrib.get("bounds", "")
            match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
            if match and candidate.attrib.get("clickable") == "true":
                return tuple(map(int, match.groups()))
            candidate = parents.get(candidate)
    return None

def recents_contains_app(adb: str, serial: str) -> tuple[bool, str, tuple[int, int, int, int] | None]:
    xml_text = read_recents_xml(adb, serial)
    bounds = app_card_bounds(xml_text)
    return bounds is not None, f"scheda {APP_NAME} presente" if bounds else f"scheda {APP_NAME} assente", bounds


def dismiss_app_card(adb: str, serial: str) -> None:
    try:
        present, detail, bounds = recents_contains_app(adb, serial)
    except (LifecycleError, ET.ParseError) as error:
        fail(f"Impossibile individuare la scheda di {APP_NAME} in Recenti: {error}")
    if not present or bounds is None:
        fail(f"Scheda di {APP_NAME} non trovata in Recenti; impossibile rimuoverla. {detail}")

    x1, y1, x2, y2 = bounds
    center_x = (x1 + x2) // 2
    start_y = max(y1 + 1, y2 - max(20, (y2 - y1) // 10))
    end_y = min(y2 - 1, y1 + max(20, (y2 - y1) // 10))
    if start_y <= end_y:
        start_y, end_y = y2 - 1, y1 + 1

    dismissed = adb_command(
        adb, "shell", "input", "swipe",
        str(center_x), str(start_y), str(center_x), str(end_y), "350",
        serial=serial, timeout=3,
    )
    if dismissed.returncode != 0:
        fail(f"Swipe per rimuovere la scheda di {APP_NAME} non riuscito: {dismissed.stdout.strip()}")
    print(f"Swipe di rimozione eseguito sulla scheda di {APP_NAME}.")

    def card_removed() -> tuple[bool, str]:
        still_present, detail, _ = recents_contains_app(adb, serial)
        return not still_present, detail

    wait_for(
        f"rimozione della scheda di {APP_NAME} da Recenti",
        card_removed,
        timeout=APP_TIMEOUT,
    )
    print(f"Scheda di {APP_NAME} rimossa da Recenti e verifica completata.")


def go_home_and_wait(adb: str, serial: str, reason: str) -> None:
    home = adb_command(adb, "shell", "input", "keyevent", "KEYCODE_HOME", serial=serial, timeout=ADB_TIMEOUT)
    if home.returncode != 0:
        fail(f"Impossibile tornare alla Home {reason}: {home.stdout.strip()}")

    def app_left_foreground() -> tuple[bool, str]:
        foreground, detail = app_in_foreground(adb, serial)
        return not foreground, detail

    wait_for(
        f"uscita di {APP_NAME} dal primo piano {reason}",
        app_left_foreground,
        timeout=APP_TIMEOUT,
    )
    print(f"Home confermata {reason}.")


def display_dimensions_from_xml(xml_text: str) -> tuple[int, int] | None:
    """Restituisce le dimensioni UI effettive, già adattate alla rotazione del display."""
    root = ET.fromstring(xml_text)
    first_node = next(root.iter("node"), None)
    if first_node is None:
        return None
    match = re.fullmatch(
        r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]",
        first_node.attrib.get("bounds", ""),
    )
    if not match:
        return None
    left, top, right, bottom = map(int, match.groups())
    width, height = right - left, bottom - top
    return (width, height) if width > 0 and height > 0 else None


def open_recents(adb: str, serial: str) -> None:
    size = adb_command(adb, "shell", "wm", "size", serial=serial, timeout=ADB_TIMEOUT)
    if size.returncode != 0:
        fail(f"Impossibile rilevare la dimensione dello schermo per aprire Recenti: {size.stdout.strip()}")

    # wm size restituisce la dimensione fisica naturale, che può avere
    # orientamento diverso da quello attualmente usato dall'interfaccia.
    # I bounds UIAutomator rappresentano invece il sistema di coordinate
    # effettivo dopo la rotazione (ad esempio 1200x1920 su un display 1920x1200).
    current_ui = read_recents_xml(adb, serial)
    dimensions = display_dimensions_from_xml(current_ui)
    if dimensions is None:
        fail(
            "Impossibile determinare le dimensioni UI effettive per il gesto Recenti. "
            f"wm size={size.stdout.strip()}; gerarchia UI senza bounds validi."
        )
    width, height = dimensions
    center_x = width // 2
    start_y = height - 10
    hold_y = int(height * 0.71)

    down = adb_command(
        adb, "shell", "input", "motionevent", "DOWN",
        str(center_x), str(start_y), serial=serial, timeout=ADB_TIMEOUT,
    )
    if down.returncode != 0:
        fail(f"Impossibile iniziare il gesto per aprire Recenti: {down.stdout.strip()}")
    move = adb_command(
        adb, "shell", "input", "motionevent", "MOVE",
        str(center_x), str(hold_y), serial=serial, timeout=ADB_TIMEOUT,
    )
    if move.returncode != 0:
        adb_command(adb, "shell", "input", "motionevent", "CANCEL",
                    str(center_x), str(hold_y), serial=serial, timeout=ADB_TIMEOUT)
        fail(f"Impossibile completare il movimento per aprire Recenti: {move.stdout.strip()}")
    # Breve permanenza richiesta dal gesto touch per aprire Recenti:
    # non è un'attesa di disponibilità e non sostituisce le verifiche di stato.
    time.sleep(0.8)
    up = adb_command(
        adb, "shell", "input", "motionevent", "UP",
        str(center_x), str(hold_y), serial=serial, timeout=ADB_TIMEOUT,
    )
    if up.returncode != 0:
        fail(f"Impossibile rilasciare il gesto per aprire Recenti: {up.stdout.strip()}")

    xml_text = read_recents_xml(adb, serial)
    if not any(
        node.attrib.get("resource-id", "").endswith(":id/overview_panel")
        for node in ET.fromstring(xml_text).iter("node")
    ):
        window = adb_command(
            adb, "shell", "dumpsys", "window", "windows",
            serial=serial, timeout=ADB_TIMEOUT,
        )
        fail(
            "Il gesto non ha aperto la schermata Recenti. "
            f"wm size={size.stdout.strip()}; "
            f"finestra attiva={(window.stdout.strip()[-1000:] if window.returncode == 0 else window.stdout.strip())}"
        )


def app_state_diagnostics(adb: str, serial: str) -> dict[str, object]:
    recent, recent_detail = app_is_open(adb, serial)
    foreground, foreground_detail = app_in_foreground(adb, serial)
    process = adb_command(adb, "shell", "pidof", APP_PACKAGE, serial=serial, timeout=ADB_TIMEOUT)
    running = process.returncode == 0 and bool(process.stdout.strip())
    return {
        "package": APP_PACKAGE,
        "in_recents": recent,
        "foreground": foreground,
        "process_running": running,
        "pid": process.stdout.strip() if running else None,
        "recents_detail": recent_detail,
        "foreground_detail": foreground_detail,
    }


def force_stop_app_process(adb: str, serial: str) -> None:
    """Arresta il package e verifica la scomparsa del PID entro il timeout."""
    try:
        result = force_stop_and_verify(
            adb, serial, APP_PACKAGE,
            timeout=APP_TIMEOUT, warning_after=WAIT_TIME,
            adb_timeout=ADB_TIMEOUT, poll_interval=POLL_INTERVAL,
        )
    except AndroidAppProcessError as error:
        fail(str(error))
    print(
        f"Processo {APP_PACKAGE} arrestato; assenza del PID verificata "
        f"(PID precedente: {result.get('pid_before') or 'nessuno'})."
    )


def close_app_from_recents(adb: str, serial: str) -> None:
    go_home_and_wait(adb, serial, "prima di aprire Recenti")
    open_recents(adb, serial)
    present, detail, _ = recents_contains_app(adb, serial)
    if present:
        dismiss_app_card(adb, serial)
    else:
        print(f"Nessuna scheda dell'app da chiudere: {detail}.")


def parse_arguments(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description="Gestione lifecycle Android.")
    add_config_argument(parser)
    device = parser.add_mutually_exclusive_group()
    device.add_argument("--serial", metavar="SERIALE", help="seriale ADB del dispositivo per questa esecuzione")
    device.add_argument("--avd-name", metavar="NOME", help="nome AVD selezionato per questa esecuzione")
    return parser.parse_args(argv)


def load_configuration(argv: list[str] | None = None) -> SimpleNamespace:
    """Carica i parametri persistenti dal progetto e i riferimenti dispositivo dalla CLI."""
    args = parse_arguments(argv)
    try:
        project = load_project_config(ROOT, args.config_path)
    except ProjectConfigError as error:
        raise ConfigError(str(error)) from error
    params = (
        project.get("execution", {}).get("tools", {}).get("android", {}).get("lifecycle")
    )
    if not isinstance(params, dict):
        raise ConfigError("Sezione execution.tools.android.lifecycle mancante o non valida.")
    allowed = {
        "app_name", "app_package", "timeout", "adb_timeout", "boot_timeout",
        "app_timeout", "wait_time", "app_mode", "emulator_policy", "dry_run", "verbose",
    }
    unknown = sorted(set(params) - allowed)
    missing = sorted(allowed - set(params))
    if unknown or missing:
        detail = []
        if unknown:
            detail.append("chiavi non riconosciute: " + ", ".join(unknown))
        if missing:
            detail.append("chiavi mancanti: " + ", ".join(missing))
        raise ConfigError("Configurazione lifecycle non valida: " + "; ".join(detail))
    text_values: dict[str, str] = {}
    for key in ("app_name", "app_package"):
        value = params[key]
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"Il parametro {key!r} deve essere una stringa non vuota.")
        text_values[key] = value.strip()

    for key, value in (("serial", args.serial), ("avd_name", args.avd_name)):
        if value is not None and not value.strip():
            raise ConfigError(f"L'argomento --{key.replace('_', '-')} non può essere vuoto.")

    return SimpleNamespace(
        **text_values,
        avd_name=args.avd_name.strip() if args.avd_name else None,
        serial=args.serial.strip() if args.serial else None,
        timeout=validate_number(params, "timeout", minimum=0),
        adb_timeout=validate_number(params, "adb_timeout", minimum=0),
        boot_timeout=validate_number(params, "boot_timeout", minimum=0),
        app_timeout=validate_number(params, "app_timeout", minimum=0),
        wait_time=validate_number(params, "wait_time", minimum=0, allow_zero=True),
        app_mode=validate_choice(params, "app_mode", ("restart", "start", "keep", "stop", "none")),
        emulator_policy=validate_choice(params, "emulator_policy", ("keep_open", "close_after")),
        dry_run=validate_boolean(params, "dry_run"),
        verbose=validate_boolean(params, "verbose"),
    )


def main() -> int:
    global APP_NAME, APP_PACKAGE, AVD_NAME, TIMEOUT, ADB_TIMEOUT
    global BOOT_TIMEOUT, APP_TIMEOUT, WAIT_TIME, DRY_RUN, VERBOSE
    global ACTIVE_ADB, ACTIVE_SERIAL, ACTIVE_AVD_NAME, ACTIVE_EMULATOR_PROCESS, AVD_STARTED_BY_SCRIPT
    global EMULATOR_POLICY

    try:
        args = load_configuration()
    except ConfigError as error:
        fail(str(error))

    APP_NAME = args.app_name
    APP_PACKAGE = args.app_package
    AVD_NAME = args.avd_name
    TIMEOUT = args.timeout
    ADB_TIMEOUT = args.adb_timeout
    BOOT_TIMEOUT = args.boot_timeout
    APP_TIMEOUT = args.app_timeout
    WAIT_TIME = args.wait_time
    DRY_RUN = args.dry_run
    VERBOSE = args.verbose
    EMULATOR_POLICY = args.emulator_policy
    AVD_STARTED_BY_SCRIPT = False
    ACTIVE_SERIAL = None
    ACTIVE_AVD_NAME = AVD_NAME
    ACTIVE_EMULATOR_PROCESS = None

    sdk = find_sdk()
    executable_suffix = ".exe" if sys.platform == "win32" else ""
    adb = find_tool("ADB", sdk, "platform-tools", f"adb{executable_suffix}")
    ACTIVE_ADB = adb
    emulator = None
    if not args.serial or str(args.serial).startswith("emulator-"):
        emulator = find_tool("EMULATOR", sdk, "emulator", f"emulator{executable_suffix}")

    if not args.serial and not DRY_RUN and not AVD_NAME:
        try:
            AVD_NAME = choose_avd(str(emulator))
        except AvdSelectionError as error:
            fail(str(error))
        ACTIVE_AVD_NAME = AVD_NAME

    print("Configurazione:")
    print(f"  APP_NAME={APP_NAME}")
    print(f"  APP_PACKAGE={APP_PACKAGE}")
    print(f"  AVD_NAME={AVD_NAME or 'da selezionare'}")
    print(f"  TIMEOUT={TIMEOUT:g} secondi")
    print(f"  ADB_TIMEOUT={ADB_TIMEOUT:g} secondi")
    print(f"  BOOT_TIMEOUT={BOOT_TIMEOUT:g} secondi")
    print(f"  APP_TIMEOUT={APP_TIMEOUT:g} secondi")
    print(f"  WAIT_TIME={WAIT_TIME:g} secondi")
    print(f"  SERIAL={args.serial or 'automatico'}")
    print(f"  APP_MODE={args.app_mode}")
    print(f"  EMULATOR_POLICY={args.emulator_policy}")
    print(f"  DRY_RUN={args.dry_run}")
    print(f"  VERBOSE={args.verbose}")
    print(f"  Android SDK={sdk}")
    print("Configurazione caricata da project.json → execution.tools.android.lifecycle.")

    if args.dry_run:
        FINAL_DIAGNOSTICS.update({
            "result": "DRY_RUN", "app_mode": args.app_mode,
            "app_name": APP_NAME, "app_package": APP_PACKAGE,
            "avd_name": AVD_NAME, "serial": args.serial,
            "timeouts": {"adb": ADB_TIMEOUT, "boot": BOOT_TIMEOUT, "app": APP_TIMEOUT},
        })
        print("[DRY-RUN] Nessun comando ADB o input UI verrà eseguito.")
        if args.serial:
            print(f"[DRY-RUN] Dispositivo esplicito: {args.serial}.")
        elif AVD_NAME:
            print(f"[DRY-RUN] AVD selezionato: {AVD_NAME}.")
        else:
            try:
                available = list_available_avds(str(emulator))
                print("[DRY-RUN] AVD installati: " + (", ".join(available) or "nessuno"))
            except AvdSelectionError as error:
                print(f"[DRY-RUN] Elenco AVD non disponibile: {error}")
        print(f"[DRY-RUN] Modalità app: {args.app_mode}.")
        print("[DRY-RUN] Chiusura AVD: dipende dall'ownership rilevata durante l'esecuzione reale.")
        print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False))
        return 0

    show_step(1, "Avvio server ADB")
    command([adb, "start-server"], timeout=max(TIMEOUT, 5.0), check=True)

    show_step(2, "Verifica server ADB")
    wait_for(
        "server ADB operativo",
        lambda: (
            (lambda result: (result.returncode == 0, result.stdout.strip() or f"exit code {result.returncode}"))(
                adb_command(adb, "devices", timeout=ADB_TIMEOUT)
            )
        ),
        timeout=ADB_TIMEOUT,
    )
    print("Server ADB operativo.")

    show_step(3, "Selezione dispositivo Android")
    serial = str(args.serial).strip() if args.serial else ""
    is_emulator = False
    if serial:
        states = {device: state for device, state in device_rows(adb)}
        if serial not in states:
            if args.emulator_policy == "close_after" and serial.startswith("emulator-"):
                FINAL_DIAGNOSTICS.update({
                    "result": "SUCCESS", "exit_code": 0, "stage": "AVD già arrestato",
                    "serial": serial, "device_type": "emulator", "avd_started_by_script": False,
                })
                print(f"AVD {serial} già disconnesso: nessuna chiusura necessaria.")
                print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False))
                return 0
            fail(f"Dispositivo {serial} non trovato. Dispositivi ADB: {states}")
        if states[serial] != "device":
            fail(f"Dispositivo {serial} non pronto o non autorizzato: stato ADB={states[serial]}.")
        is_emulator = serial.startswith("emulator-")
        if is_emulator:
            actual_avd = avd_for_serial(adb, serial)
            if not actual_avd:
                fail(f"Impossibile determinare il nome AVD del seriale {serial}.")
            try:
                choose_avd(str(emulator), selected=actual_avd, interactive=False)
            except AvdSelectionError as error:
                fail(str(error))
            AVD_NAME = actual_avd
            ACTIVE_AVD_NAME = actual_avd
            print(f"Emulatore selezionato esplicitamente: {serial} ({AVD_NAME}).")
        else:
            AVD_NAME = None
            ACTIVE_AVD_NAME = None
            print(f"Dispositivo fisico selezionato: {serial}.")
    else:
        if not AVD_NAME:
            fail("Nessun AVD selezionato dall'elenco degli emulatori installati.")
        serial = find_running_avd(adb, AVD_NAME)
        is_emulator = bool(serial)
        if serial:
            print(f"AVD già avviato: {AVD_NAME} ({serial}). Verrà riutilizzato.")
        else:
            print(f"AVD {AVD_NAME} non avviato: verrà avviato al passaggio successivo.")

    if args.emulator_policy == "close_after" and not serial and not args.serial:
        FINAL_DIAGNOSTICS.update({
            "result": "SUCCESS", "exit_code": 0, "stage": "AVD già arrestato",
            "serial": None, "device_type": "none", "avd_started_by_script": False,
        })
        print(f"AVD {AVD_NAME} non attivo: nessuna chiusura necessaria.")
        print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False))
        return 0

    show_step(4, "Avvio emulatore")
    if serial:
        print("Saltato: il dispositivo selezionato è già collegato.")
    else:
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        try:
            ACTIVE_EMULATOR_PROCESS = subprocess.Popen(
                [str(emulator), "-avd", AVD_NAME],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=(sys.platform != "win32"),
                creationflags=creation_flags,
            )
        except OSError as error:
            fail(f"Avvio dell'AVD '{AVD_NAME}' non riuscito: {error}")
        AVD_STARTED_BY_SCRIPT = True
        FINAL_DIAGNOSTICS["avd_started_by_script"] = True
        print(f"Richiesto avvio dell'AVD {AVD_NAME}.")

    show_step(5, "Verifica collegamento emulatore")

    def connected() -> tuple[bool, str]:
        if args.serial:
            rows = {device: state for device, state in device_rows(adb)}
            return rows.get(serial) == "device", f"serial={serial}; dispositivi ADB={rows}"
        return bool(find_running_avd(adb, AVD_NAME)), f"AVD={AVD_NAME}; dispositivi ADB={device_rows(adb)}"

    if not serial:
        wait_for(f"collegamento ADB dell'AVD {AVD_NAME}", connected, timeout=BOOT_TIMEOUT)
        serial = find_running_avd(adb, AVD_NAME)
        is_emulator = bool(serial)
    ACTIVE_SERIAL = serial
    FINAL_DIAGNOSTICS["serial"] = serial
    FINAL_DIAGNOSTICS["avd_started_by_script"] = AVD_STARTED_BY_SCRIPT
    FINAL_DIAGNOSTICS["device_type"] = "emulator" if is_emulator else "physical"
    FINAL_DIAGNOSTICS["avd_name"] = AVD_NAME if is_emulator else None
    print(f"Dispositivo collegato: {serial}.")

    show_step(6, "Verifica avvio completo emulatore")

    def booted() -> tuple[bool, str]:
        result = adb_command(adb, "shell", "getprop", "sys.boot_completed", serial=serial, timeout=ADB_TIMEOUT)
        value = result.stdout.strip()
        return result.returncode == 0 and value == "1", f"sys.boot_completed={value!r}; {result.stdout.strip()}"

    wait_for("completamento dell'avvio Android", booted, timeout=BOOT_TIMEOUT)
    print("Android ha completato l'avvio.")

    show_step(7, "Conferma emulatore aperto")

    def emulator_ready() -> tuple[bool, str]:
        state = adb_command(adb, "get-state", serial=serial, timeout=ADB_TIMEOUT)
        if not is_emulator:
            ready = state.returncode == 0 and state.stdout.strip() == "device"
            return ready, f"ADB={state.stdout.strip()!r}; tipo=dispositivo fisico"
        qemu = adb_command(adb, "shell", "getprop", "ro.kernel.qemu", serial=serial, timeout=ADB_TIMEOUT)
        ready = state.returncode == 0 and state.stdout.strip() == "device" and qemu.stdout.strip() == "1"
        return ready, f"ADB={state.stdout.strip()!r}; ro.kernel.qemu={qemu.stdout.strip()!r}"

    wait_for("disponibilità del dispositivo", emulator_ready, timeout=BOOT_TIMEOUT)
    print(f"Dispositivo {serial} confermato ({'AVD' if is_emulator else 'fisico'}).")

    app_mode = args.app_mode
    FINAL_DIAGNOSTICS.update({
        "serial": serial,
        "device_type": "emulator" if is_emulator else "physical",
        "avd_name": AVD_NAME if is_emulator else None,
        "app_name": APP_NAME,
        "app_package": APP_PACKAGE,
        "app_mode": app_mode,
    })

    show_step(8, f"Diagnostica iniziale app: {APP_NAME}")
    initial_state = app_state_diagnostics(adb, serial) if app_mode != "none" else {}
    FINAL_DIAGNOSTICS["app_initial_state"] = initial_state
    if initial_state:
        print(json.dumps(initial_state, ensure_ascii=False, indent=2))
    present = bool(initial_state.get("in_recents"))
    process_running = bool(initial_state.get("process_running"))

    if app_mode == "none":
        print("SKIP: modalità none; nessuna verifica o interazione con l'app.")
    elif app_mode == "stop":
        show_step(9, f"Chiusura app: {APP_NAME}")
        # Arrestare prima il processo garantisce il cleanup anche se il gesto
        # di rimozione della task Recenti dovesse fallire.
        force_stop_app_process(adb, serial)
        if present:
            close_app_from_recents(adb, serial)
        else:
            print("Nessuna scheda visibile in Recenti.")
        # La diagnostica finale verifica che task e processo siano assenti.
    elif app_mode in ("restart", "start", "keep"):
        if app_mode == "restart" and (present or process_running):
            show_step(9, f"Chiusura iniziale app: {APP_NAME}")
            if present:
                close_app_from_recents(adb, serial)
            force_stop_app_process(adb, serial)
        elif app_mode == "keep" and process_running:
            print(f"Modalità keep: l'istanza esistente di {APP_NAME} viene conservata.")
        elif app_mode == "start" and (present or process_running):
            print(f"Modalità start: {APP_NAME} verrà avviata senza chiusura preventiva.")

        if app_mode != "keep" or not process_running:
            show_step(10, f"Verifica installazione e avvio app: {APP_NAME}")
            installed = adb_command(adb, "shell", "pm", "path", APP_PACKAGE,
                                    serial=serial, timeout=ADB_TIMEOUT)
            if installed.returncode != 0 or "package:" not in installed.stdout:
                fail(f"Package non installato: {APP_PACKAGE}. Risposta Android: {installed.stdout.strip()}")
            print(f"Package installato: {APP_PACKAGE}.")
            launched = adb_command(
                adb, "shell", "monkey", "-p", APP_PACKAGE,
                "-c", "android.intent.category.LAUNCHER", "1",
                serial=serial, timeout=APP_TIMEOUT,
            )
            if launched.returncode != 0 or "Events injected: 1" not in launched.stdout:
                fail(f"Avvio di {APP_NAME} non riuscito: {launched.stdout.strip()}")
            print(f"Comando di avvio inviato a {APP_NAME}.")
        else:
            print("SKIP: l'istanza esistente viene mantenuta senza riavvio.")

        show_step(11, "Verifica apertura app")
        if app_mode == "keep" and process_running and not initial_state.get("foreground"):
            print("L'app esiste ma non era in primo piano; modalità keep non ne modifica lo stato.")
        elif app_mode == "keep" and process_running:
            print(f"{APP_NAME} è già in primo piano.")
        else:
            wait_for(f"apertura in primo piano di {APP_NAME}",
                     lambda: app_in_foreground(adb, serial), timeout=APP_TIMEOUT)
            print(f"{APP_NAME} è in primo piano.")
    else:
        fail(f"Modalità app non riconosciuta: {app_mode}")

    show_step(12, "Diagnostica finale app")
    if app_mode != "none":
        final_state = app_state_diagnostics(adb, serial)
        FINAL_DIAGNOSTICS["app_final_state"] = final_state
        print(json.dumps(final_state, ensure_ascii=False, indent=2))
        if app_mode in ("restart", "start") and not final_state["foreground"]:
            fail(f"{APP_NAME} non risulta in primo piano dopo l'avvio.")
        if app_mode == "stop" and (final_state["in_recents"] or final_state["process_running"]):
            fail(f"{APP_NAME} risulta ancora attiva dopo la chiusura.")
    else:
        print("SKIP: modalità none.")

    if not should_shutdown_emulator(
        is_emulator=is_emulator,
        emulator_policy=EMULATOR_POLICY,
    ):
        show_step(13, "Chiusura emulatore")
        print("SKIP: policy keep_open oppure dispositivo fisico.")
        show_step(14, "Verifica chiusura emulatore")
        print("SKIP: nessuna chiusura richiesta per questo dispositivo.")
    else:
        show_step(13, "Chiusura emulatore")
        killed = adb_command(adb, "emu", "kill", serial=serial, timeout=ADB_TIMEOUT)
        if killed.returncode != 0:
            print(f"Avviso: adb emu kill ha restituito {killed.returncode}: {killed.stdout.strip()}")

        show_step(14, "Verifica chiusura emulatore")

        def emulator_stopped() -> tuple[bool, str]:
            rows = device_rows(adb)
            still_present = any(device == serial for device, _ in rows)
            return not still_present, f"serial {serial}; dispositivi ADB={rows}"

        wait_for(f"chiusura dell'emulatore {serial}", emulator_stopped, timeout=BOOT_TIMEOUT)
        AVD_STARTED_BY_SCRIPT = False
        print(f"Emulatore {AVD_NAME} ({serial}) chiuso.")

    FINAL_DIAGNOSTICS.update({"result": "SUCCESS", "exit_code": 0, "stage": "completato"})
    print("\nESITO: procedura completata.")
    print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        cleanup_owned_emulator_on_error()
        FINAL_DIAGNOSTICS.update({
            "result": "INTERRUPTED", "exit_code": 130, "stage": CURRENT_STAGE,
            "error": "Operazione interrotta dall'utente con Ctrl+C.",
        })
        print(
            f"\nINTERRUZIONE [{CURRENT_STAGE}]: operazione annullata da Ctrl+C.",
            file=sys.stderr,
            flush=True,
        )
        print(
            "DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False),
            file=sys.stderr,
        )
        raise SystemExit(130)
    except LifecycleError as error:
        cleanup_owned_emulator_on_error()
        FINAL_DIAGNOSTICS.update({
            "result": "ERROR", "exit_code": 1, "stage": CURRENT_STAGE,
            "error": str(error),
        })
        print(f"\nERRORE [{CURRENT_STAGE}]: {error}", file=sys.stderr, flush=True)
        print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)
