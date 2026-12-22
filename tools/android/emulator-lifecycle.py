#!/usr/bin/env python3
"""Gestisce AVD o dispositivi Android fisici e il ciclo di vita di un'app.

Supporta configurazione CLI, JSON e variabili d'ambiente, timeout distinti,
modalità applicazione, dry-run e diagnostica strutturata.

Uso:
    python3 tools/android/emulator-lifecycle.py --avd-name NOME
    python3 tools/android/emulator-lifecycle.py --serial SERIAL --app-mode restart
    python3 tools/android/emulator-lifecycle.py --config FILE.json --dry-run

Le opzioni storiche --leave-app-open e --keep-app-open-if-running restano
disponibili come alias delle modalità restart e keep.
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
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable

APP_NAME = os.environ.get("APP_NAME", "Ciao-GUI")
APP_PACKAGE = os.environ.get("APP_PACKAGE", "com.dave2k.ciaogui")
AVD_NAME = os.environ.get("AVD_NAME", "Medium_Phone_API_37.0")
try:
    TIMEOUT = float(os.environ.get("TIMEOUT", "10"))
    ADB_TIMEOUT = float(os.environ.get("ADB_TIMEOUT", str(TIMEOUT)))
    BOOT_TIMEOUT = float(os.environ.get("BOOT_TIMEOUT", "60"))
    APP_TIMEOUT = float(os.environ.get("APP_TIMEOUT", "20"))
    WAIT_TIME = float(os.environ.get("WAIT_TIME", "5"))
except ValueError as error:
    print(f"ERRORE: variabile di timeout non numerica: {error}", file=sys.stderr)
    raise SystemExit(2)
DRY_RUN = False
VERBOSE = False
CURRENT_STAGE = "inizializzazione"
FINAL_DIAGNOSTICS: dict[str, object] = {}
POLL_INTERVAL = 0.2
REMOTE_UI_XML = "/sdcard/ciao-gui-recents.xml"
ACTIVE_DEADLINE: float | None = None


class LifecycleError(RuntimeError):
    """Errore operativo che interrompe la procedura."""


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

    try:
        result = subprocess.run(
            args,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=effective_timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        output = error.stdout or ""
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        fail(f"Comando scaduto: {' '.join(args)}\n{output.strip()}")
    except OSError as error:
        fail(f"Impossibile eseguire {' '.join(args)}: {error}")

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
    deadline = time.monotonic() + limit
    last_detail = "nessun risultato"
    while True:
        ACTIVE_DEADLINE = deadline
        try:
            complete, detail = predicate()
            last_detail = detail or last_detail
            if complete:
                return
        except LifecycleError as error:
            last_detail = str(error)
        finally:
            ACTIVE_DEADLINE = None

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            fail(
                f"TIMEOUT: {description} non confermata entro {limit:g} secondi.\n"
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
    matches = [line.strip() for line in output.splitlines() if APP_PACKAGE in line]
    return bool(matches), "\n".join(matches[-4:]) or f"Nessuna attività recente per {APP_PACKAGE}."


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


def app_card_bounds(xml_text: str) -> tuple[int, int, int, int] | None:
    root = ET.fromstring(xml_text)
    screen_area = 0
    root_bounds = root.attrib.get("bounds", "")
    root_match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", root_bounds)
    if root_match:
        rx1, ry1, rx2, ry2 = map(int, root_match.groups())
        screen_area = max(0, rx2 - rx1) * max(0, ry2 - ry1)
    parents: dict[ET.Element, ET.Element] = {}
    for parent in root.iter():
        for child in parent:
            parents[child] = parent

    needle_name = APP_NAME.casefold()
    needle_package = APP_PACKAGE.casefold()
    for node in root.iter("node"):
        searchable = " ".join((
            node.attrib.get("text", ""),
            node.attrib.get("content-desc", ""),
            node.attrib.get("resource-id", ""),
        )).casefold()
        if needle_name not in searchable and needle_package not in searchable:
            continue

        candidate: ET.Element | None = node
        best: tuple[int, int, int, int] | None = None
        best_area = 0
        while candidate is not None:
            bounds = candidate.attrib.get("bounds", "")
            match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
            if match:
                x1, y1, x2, y2 = map(int, match.groups())
                area = max(0, x2 - x1) * max(0, y2 - y1)
                current_bounds = (x1, y1, x2, y2)
                if candidate.attrib.get("clickable") == "true":
                    return current_bounds
                if area > best_area and (not screen_area or area < screen_area * 0.9):
                    best = current_bounds
                    best_area = area
            candidate = parents.get(candidate)
        if best:
            return best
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
    print(f"Attendo {WAIT_TIME:g} secondi dopo lo swipe.")
    time.sleep(WAIT_TIME)


def go_home_and_wait(adb: str, serial: str, reason: str) -> None:
    home = adb_command(adb, "shell", "input", "keyevent", "KEYCODE_HOME", serial=serial, timeout=ADB_TIMEOUT)
    if home.returncode != 0:
        fail(f"Impossibile tornare alla Home {reason}: {home.stdout.strip()}")
    print(f"Home richiesta {reason}. Attendo {WAIT_TIME:g} secondi.")
    time.sleep(WAIT_TIME)


def open_recents(adb: str, serial: str) -> None:
    recent_switch = adb_command(adb, "shell", "input", "keyevent", "KEYCODE_APP_SWITCH", serial=serial, timeout=ADB_TIMEOUT)
    if recent_switch.returncode != 0:
        fail(f"Impossibile aprire le applicazioni Recenti: {recent_switch.stdout.strip()}")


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


def close_app_from_recents(adb: str, serial: str) -> None:
    go_home_and_wait(adb, serial, "prima di aprire Recenti")
    open_recents(adb, serial)
    present, detail, _ = recents_contains_app(adb, serial)
    if present:
        dismiss_app_card(adb, serial)
    else:
        print(f"Nessuna scheda dell'app da chiudere: {detail}.")


def main() -> int:
    global APP_NAME, APP_PACKAGE, AVD_NAME, TIMEOUT, ADB_TIMEOUT
    global BOOT_TIMEOUT, APP_TIMEOUT, WAIT_TIME, DRY_RUN, VERBOSE

    config_parser = argparse.ArgumentParser(add_help=False)
    config_parser.add_argument("--config")
    config_args, _ = config_parser.parse_known_args()
    config: dict[str, object] = {}
    if config_args.config:
        try:
            loaded = json.loads(Path(config_args.config).expanduser().read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            fail(f"File di configurazione non leggibile o JSON non valido: {error}")
        if not isinstance(loaded, dict):
            fail("Il file di configurazione deve contenere un oggetto JSON.")
        allowed = {"app_name", "app_package", "avd_name", "serial", "timeout",
                   "adb_timeout", "boot_timeout", "app_timeout", "wait_time", "app_mode",
                   "keep_emulator_open"}
        unknown = set(loaded) - allowed
        if unknown:
            fail(f"Chiavi non riconosciute nel file di configurazione: {', '.join(sorted(unknown))}")
        config = loaded

    defaults = {
        "app_name": "Ciao-GUI", "app_package": "com.dave2k.ciaogui",
        "avd_name": "Medium_Phone_API_37.0", "serial": None,
        "timeout": 10.0, "adb_timeout": 10.0, "boot_timeout": 60.0,
        "app_timeout": 20.0, "wait_time": 5.0, "app_mode": "restart",
        "keep_emulator_open": False,
    }
    defaults.update(config)
    env_values = {
        "app_name": os.environ.get("APP_NAME"),
        "app_package": os.environ.get("APP_PACKAGE"),
        "avd_name": os.environ.get("AVD_NAME"),
        "serial": os.environ.get("ANDROID_SERIAL"),
        "timeout": os.environ.get("TIMEOUT"),
        "adb_timeout": os.environ.get("ADB_TIMEOUT"),
        "boot_timeout": os.environ.get("BOOT_TIMEOUT"),
        "app_timeout": os.environ.get("APP_TIMEOUT"),
        "wait_time": os.environ.get("WAIT_TIME"),
        "app_mode": os.environ.get("APP_MODE"),
    }
    for key, value in env_values.items():
        if value not in (None, ""):
            defaults[key] = value

    parser = argparse.ArgumentParser(
        prog="emulator-lifecycle.py",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
        description=(
            "Gestisce il ciclo di vita di un AVD o di un dispositivo Android fisico "
            "e dell'app selezionata. Per impostazione predefinita riutilizza o avvia "
            "l'AVD configurato, riavvia l'app e spegne l'AVD al termine."
        ),
        epilog="""MODALITÀ APP (--app-mode):
  restart  Chiude l'eventuale istanza e avvia l'app (predefinita).
  start    Avvia l'app senza chiusura preventiva.
  keep     Conserva il processo esistente, oppure avvia se assente.
  stop     Chiude l'app e ne verifica la terminazione.
  none     Non interroga né modifica lo stato dell'app.

CONFIGURAZIONE:
  Precedenza: valori predefiniti < file JSON (--config) < ambiente < CLI.
  --serial seleziona un dispositivo ADB già collegato, anche fisico.
  --dry-run mostra il piano senza eseguire comandi ADB o input Android.
  --keep-emulator-open mantiene acceso l'AVD; --close-emulator ne forza lo spegnimento.
  --verbose mostra i dettagli dei comandi e della diagnostica.
  Variabili: APP_NAME, APP_PACKAGE, AVD_NAME, ANDROID_SERIAL, APP_MODE,
  TIMEOUT, ADB_TIMEOUT, BOOT_TIMEOUT, APP_TIMEOUT, WAIT_TIME,
  ANDROID_HOME, ANDROID_SDK_ROOT, ADB ed EMULATOR.

ESEMPI:
  python emulator-lifecycle.py --help
  python emulator-lifecycle.py --avd-name "Medium_Phone_API_37.0"
  python emulator-lifecycle.py --serial emulator-5554 --app-mode keep
  python emulator-lifecycle.py --config android-lifecycle.json --dry-run

ESITI:
  0 = completato; 1 = errore operativo; 2 = argomenti non validi.
  La riga DIAGNOSTICA_FINALE contiene il riepilogo JSON dell'esecuzione.

Per dettagli su parametri, variabili d'ambiente e configurazione JSON:
  tools/android/emulator-lifecycle.md""",
    )
    parser.add_argument("--config", help="file di configurazione JSON.")
    parser.add_argument("--avd-name", default=defaults["avd_name"], help="nome dell'AVD.")
    parser.add_argument("--serial", default=defaults["serial"], help="seriale ADB, anche per dispositivo fisico.")
    parser.add_argument("--adb-timeout", type=float, default=defaults["adb_timeout"], help="timeout dei comandi ADB.")
    parser.add_argument("--boot-timeout", type=float, default=defaults["boot_timeout"], help="timeout di collegamento e boot.")
    parser.add_argument("--app-timeout", type=float, default=defaults["app_timeout"], help="timeout di apertura/verifica app.")
    parser.add_argument("--app-mode", choices=("restart", "start", "keep", "stop", "none"),
                        default=defaults["app_mode"], help="azione da eseguire sull'app.")
    parser.add_argument("--dry-run", action="store_true", help="mostra la procedura senza eseguire modifiche.")
    parser.add_argument("--verbose", action="store_true", help="mostra diagnostica dettagliata.")
    parser.add_argument(
        "--app-name",
        default=defaults["app_name"],
        help="nome visuale dell'app (default: APP_NAME o Ciao-GUI).",
    )
    parser.add_argument(
        "--app-package",
        default=defaults["app_package"],
        help="package Android dell'app (default: APP_PACKAGE o com.dave2k.ciaogui).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=None,
        metavar="SECONDI",
        help="timeout delle verifiche in secondi (default: TIMEOUT o 10).",
    )
    parser.add_argument(
        "--wait-time",
        type=float,
        default=defaults["wait_time"],
        metavar="SECONDI",
        help="durata delle attese programmate in secondi (default: WAIT_TIME o 5).",
    )
    parser.add_argument(
        "--keep-emulator-open",
        action="store_true",
        default=bool(defaults.get("keep_emulator_open", False)),
        help="lascia l'emulatore acceso al termine.",
    )
    parser.add_argument(
        "--close-emulator",
        dest="keep_emulator_open",
        action="store_false",
        default=bool(defaults.get("keep_emulator_open", False)),
        help="spegne l'AVD al termine, anche se il file JSON lo configura da mantenere acceso.",
    )
    parser.add_argument(
        "--leave-app-open",
        action="store_true",
        help="chiude un'eventuale istanza già aperta, riavvia l'app e la lascia in primo piano.",
    )
    parser.add_argument(
        "--keep-app-open-if-running",
        action="store_true",
        help="se l'app è già aperta, non la chiude né la riavvia.",
    )
    args = parser.parse_args()

    APP_NAME = str(args.app_name).strip()
    APP_PACKAGE = str(args.app_package).strip()
    AVD_NAME = str(args.avd_name).strip()
    TIMEOUT = float(args.timeout if args.timeout is not None else defaults["timeout"])
    ADB_TIMEOUT = args.adb_timeout
    BOOT_TIMEOUT = args.boot_timeout
    APP_TIMEOUT = args.app_timeout
    legacy_timeout_requested = (
        args.timeout is not None
        or "timeout" in config
        or env_values.get("timeout") not in (None, "")
    )
    if legacy_timeout_requested:
        legacy_overrides = (
            ("--adb-timeout", "adb_timeout", "ADB_TIMEOUT"),
            ("--boot-timeout", "boot_timeout", "BOOT_TIMEOUT"),
            ("--app-timeout", "app_timeout", "APP_TIMEOUT"),
        )
        for option, key, variable in legacy_overrides:
            option_was_set = any(arg == option or arg.startswith(option + "=") for arg in sys.argv)
            if not option_was_set and key not in config and env_values.get(key) in (None, ""):
                if variable == "ADB_TIMEOUT":
                    ADB_TIMEOUT = TIMEOUT
                elif variable == "BOOT_TIMEOUT":
                    BOOT_TIMEOUT = TIMEOUT
                else:
                    APP_TIMEOUT = TIMEOUT
    WAIT_TIME = args.wait_time
    DRY_RUN = args.dry_run
    VERBOSE = args.verbose

    if not APP_NAME or not APP_PACKAGE or not AVD_NAME:
        fail("--app-name, --app-package e --avd-name non possono essere vuoti.")
    if args.app_mode not in ("restart", "start", "keep", "stop", "none"):
        fail(f"Modalità app non valida: {args.app_mode}")
    if min(TIMEOUT, ADB_TIMEOUT, BOOT_TIMEOUT, APP_TIMEOUT) <= 0 or WAIT_TIME < 0:
        fail("I timeout devono essere maggiori di zero e --wait-time non può essere negativo.")

    sdk = find_sdk()
    executable_suffix = ".exe" if sys.platform == "win32" else ""
    adb = find_tool("ADB", sdk, "platform-tools", f"adb{executable_suffix}")
    emulator = None
    if not args.serial or str(args.serial).startswith("emulator-"):
        emulator = find_tool("EMULATOR", sdk, "emulator", f"emulator{executable_suffix}")

    print("Configurazione:")
    print(f"  APP_NAME={APP_NAME}")
    print(f"  APP_PACKAGE={APP_PACKAGE}")
    print(f"  AVD_NAME={AVD_NAME}")
    print(f"  TIMEOUT={TIMEOUT:g} secondi")
    print(f"  ADB_TIMEOUT={ADB_TIMEOUT:g} secondi")
    print(f"  BOOT_TIMEOUT={BOOT_TIMEOUT:g} secondi")
    print(f"  APP_TIMEOUT={APP_TIMEOUT:g} secondi")
    print(f"  WAIT_TIME={WAIT_TIME:g} secondi")
    print(f"  SERIAL={args.serial or 'automatico'}")
    print(f"  APP_MODE={args.app_mode}")
    print(f"  KEEP_EMULATOR_OPEN={args.keep_emulator_open}")
    print(f"  LEAVE_APP_OPEN={args.leave_app_open}")
    print(f"  KEEP_APP_OPEN_IF_RUNNING={args.keep_app_open_if_running}")
    print(f"  Android SDK={sdk}")
    print("Precedenza: valori predefiniti < file JSON < variabili ambiente < opzioni CLI.")

    if args.dry_run:
        FINAL_DIAGNOSTICS.update({
            "result": "DRY_RUN", "app_mode": args.app_mode,
            "app_name": APP_NAME, "app_package": APP_PACKAGE,
            "avd_name": AVD_NAME, "serial": args.serial,
            "timeouts": {"adb": ADB_TIMEOUT, "boot": BOOT_TIMEOUT, "app": APP_TIMEOUT},
        })
        print("[DRY-RUN] Nessun comando ADB o input UI verrà eseguito.")
        print(f"[DRY-RUN] Dispositivo: {args.serial or 'AVD ' + AVD_NAME}.")
        print(f"[DRY-RUN] Modalità app: {args.app_mode}.")
        dry_run_will_close = not args.keep_emulator_open and (
            not args.serial or str(args.serial).startswith("emulator-")
        )
        print(f"[DRY-RUN] Chiusura emulatore: {dry_run_will_close}.")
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
            fail(f"Dispositivo {serial} non trovato. Dispositivi ADB: {states}")
        if states[serial] != "device":
            fail(f"Dispositivo {serial} non pronto o non autorizzato: stato ADB={states[serial]}.")
        is_emulator = serial.startswith("emulator-")
        if is_emulator:
            print(f"Emulatore selezionato esplicitamente: {serial} ({avd_for_serial(adb, serial)}).")
        else:
            print(f"Dispositivo fisico selezionato: {serial}.")
    else:
        serial = find_running_avd(adb, AVD_NAME)
        is_emulator = bool(serial)
        if serial:
            print(f"AVD già avviato: {AVD_NAME} ({serial}). Verrà riutilizzato.")
        else:
            print(f"AVD {AVD_NAME} non avviato: verrà avviato al passaggio successivo.")

    show_step(4, "Avvio emulatore")
    if serial:
        print("Saltato: il dispositivo selezionato è già collegato.")
    else:
        creation_flags = 0
        if sys.platform == "win32":
            creation_flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        try:
            subprocess.Popen(
                [str(emulator), "-avd", AVD_NAME],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=(sys.platform != "win32"),
                creationflags=creation_flags,
            )
        except OSError as error:
            fail(f"Avvio dell'AVD '{AVD_NAME}' non riuscito: {error}")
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
    if args.keep_app_open_if_running:
        app_mode = "keep"
    elif args.leave_app_open:
        app_mode = "restart"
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
        if present:
            close_app_from_recents(adb, serial)
        elif process_running:
            stopped = adb_command(adb, "shell", "am", "force-stop", APP_PACKAGE,
                                  serial=serial, timeout=ADB_TIMEOUT)
            if stopped.returncode != 0:
                fail(f"Chiusura del processo {APP_PACKAGE} non riuscita: {stopped.stdout.strip()}")
        else:
            print("L'app non risulta attiva; nessuna chiusura necessaria.")
    elif app_mode in ("restart", "start", "keep"):
        if app_mode == "restart" and (present or process_running):
            show_step(9, f"Chiusura iniziale app: {APP_NAME}")
            if present:
                close_app_from_recents(adb, serial)
            else:
                stopped = adb_command(adb, "shell", "am", "force-stop", APP_PACKAGE,
                                      serial=serial, timeout=ADB_TIMEOUT)
                if stopped.returncode != 0:
                    fail(f"Chiusura iniziale di {APP_NAME} non riuscita: {stopped.stdout.strip()}")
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

    show_step(12, "Attesa programmata")
    if app_mode in ("restart", "start", "keep"):
        print(f"Attendo {WAIT_TIME:g} secondi.")
        time.sleep(WAIT_TIME)
    else:
        print("SKIP: nessuna attesa richiesta dalla modalità app.")

    show_step(13, "Diagnostica finale app")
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

    if args.keep_emulator_open or not is_emulator:
        show_step(14, "Chiusura emulatore")
        print("SKIP: dispositivo fisico oppure richiesta di mantenere acceso l'emulatore.")
        show_step(15, "Verifica chiusura emulatore")
        print("SKIP: l'emulatore deve rimanere disponibile.")
    else:
        show_step(14, "Chiusura emulatore")
        killed = adb_command(adb, "emu", "kill", serial=serial, timeout=ADB_TIMEOUT)
        if killed.returncode != 0:
            print(f"Avviso: adb emu kill ha restituito {killed.returncode}: {killed.stdout.strip()}")

        show_step(15, "Verifica chiusura emulatore")

        def emulator_stopped() -> tuple[bool, str]:
            rows = device_rows(adb)
            still_present = any(device == serial for device, _ in rows)
            return not still_present, f"serial {serial}; dispositivi ADB={rows}"

        wait_for(f"chiusura dell'emulatore {serial}", emulator_stopped, timeout=BOOT_TIMEOUT)
        print(f"Emulatore {AVD_NAME} ({serial}) chiuso.")

    FINAL_DIAGNOSTICS.update({"result": "SUCCESS", "exit_code": 0, "stage": "completato"})
    print("\nESITO: procedura completata.")
    print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except LifecycleError as error:
        FINAL_DIAGNOSTICS.update({
            "result": "ERROR", "exit_code": 1, "stage": CURRENT_STAGE,
            "error": str(error),
        })
        print(f"\nERRORE [{CURRENT_STAGE}]: {error}", file=sys.stderr, flush=True)
        print("DIAGNOSTICA_FINALE=" + json.dumps(FINAL_DIAGNOSTICS, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(1)
