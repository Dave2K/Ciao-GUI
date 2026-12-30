#!/usr/bin/env python3
"""Orchestra lifecycle, build, installazione, test funzionale e cleanup Android."""

from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

TOOLS_ANDROID = Path(__file__).resolve().parents[1]
ROOT = TOOLS_ANDROID.parents[1]
LIFECYCLE = TOOLS_ANDROID / "emulator-lifecycle.py"
BUILDER = TOOLS_ANDROID / "android-build.py"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "common"))
from config import ConfigError, validate_boolean, validate_choice  # noqa: E402
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)
sys.path.insert(0, str(TOOLS_ANDROID))
from app_process import AndroidAppProcessError, force_stop_and_verify  # noqa: E402
from avd_selection import AvdSelectionError, choose_avd, resolve_emulator_path  # noqa: E402

PARAM_KEYS = {
    "mode", "app_name", "app_package", "app_activity", "profile",
    "apk_path", "test_script", "test_args", "keep_app_open",
    "emulator_policy", "dry_run", "verbose",
}
OPTIONAL_PARAM_KEYS = {"app_activity"}
MODES = ("run", "pipeline", "existing_apk", "installed_app", "lifecycle_only", "ui_e2e")
LOGCAT_FILTER = re.compile(r"Ciao-GUI|AndroidRuntime|FATAL EXCEPTION|Fatal signal|linker|ActivityTaskManager|libc")
WARNING_PATTERN = re.compile(
    r"\b(?:WARNING|WARN|AVVISO|ATTENZIONE|[A-Za-z]+Warning)\b", re.IGNORECASE,
)
CAPTURED_WARNINGS: list[str] = []
UI_E2E_SUITE = ROOT / "scripts" / "test" / "test-suite.py"
ACTIVE_PROJECT_CONFIG: dict[str, Any] | None = None
ACTIVE_PROJECT_CONFIG_PATH: str | None = None
UI_E2E_PORT = 0


class RunnerError(RuntimeError):
    """Errore di orchestrazione Android."""


def required_text(params: dict[str, Any], key: str, *, allow_empty: bool = False) -> str:
    value = params[key]
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ConfigError(f"Il parametro {key!r} deve essere una stringa non vuota.")
    return value.strip()


def parse_arguments(argv: list[str] | None = None):
    import argparse
    parser = argparse.ArgumentParser(description="Orchestratore test Android.")
    add_config_argument(parser)
    parser.add_argument("--scenario", default="default", metavar="ID",
                        help="profilo in execution.tools.android.app_test_runner.profiles")
    parser.add_argument("--avd-name", metavar="NOME",
                        help="AVD da utilizzare; selezione automatica se c'è un solo AVD attivo/installato, menu se le alternative sono più di una")
    parser.add_argument(
        "--verbose", action="store_true",
        help="abilita la diagnostica dettagliata per questa esecuzione",
    )
    return parser.parse_args(argv)


def load_configuration(argv: list[str] | None = None) -> dict[str, Any]:
    cli = parse_arguments(argv)
    try:
        project = load_project_config(ROOT, cli.config_path)
    except ProjectConfigError as error:
        raise ConfigError(str(error)) from error
    global ACTIVE_PROJECT_CONFIG, ACTIVE_PROJECT_CONFIG_PATH
    ACTIVE_PROJECT_CONFIG = project
    ACTIVE_PROJECT_CONFIG_PATH = cli.config_path
    native_ui_e2e = project.get("execution", {}).get("tools", {}).get("native_ui_e2e", {})
    port = native_ui_e2e.get("port") if isinstance(native_ui_e2e, dict) else None
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ConfigError("execution.tools.native_ui_e2e.port deve essere un intero tra 1 e 65535.")
    global UI_E2E_PORT
    UI_E2E_PORT = port
    profiles = (
        project.get("execution", {}).get("tools", {}).get("android", {})
        .get("app_test_runner", {}).get("profiles")
    )
    if not isinstance(profiles, dict) or cli.scenario not in profiles:
        available = ", ".join(sorted(profiles)) if isinstance(profiles, dict) else "nessuno"
        raise ConfigError(
            f"Scenario Android sconosciuto {cli.scenario!r}. Disponibili: {available}."
        )
    params = profiles[cli.scenario]
    if not isinstance(params, dict):
        raise ConfigError(f"Profilo Android {cli.scenario!r} non valido.")
    unknown = sorted(set(params) - PARAM_KEYS)
    missing = sorted((PARAM_KEYS - OPTIONAL_PARAM_KEYS) - set(params))
    if unknown or missing:
        detail = []
        if unknown:
            detail.append("chiavi non riconosciute: " + ", ".join(unknown))
        if missing:
            detail.append("chiavi mancanti: " + ", ".join(missing))
        raise ConfigError("Configurazione runner non valida: " + "; ".join(detail))
    if cli.avd_name is not None and not cli.avd_name.strip():
        raise ConfigError("L'argomento --avd-name non può essere vuoto.")
    result: dict[str, Any] = {
        "mode": validate_choice(params, "mode", MODES),
        "app_name": required_text(params, "app_name"),
        "app_package": required_text(params, "app_package"),
        "app_activity": (
            required_text(params, "app_activity")
            if params.get("app_activity") is not None else None
        ),
        "avd_name": cli.avd_name.strip() if cli.avd_name else None,
        "profile": validate_choice(params, "profile", ("Debug", "Release")),
        "apk_path": params["apk_path"],
        "test_script": params["test_script"],
        "test_args": params["test_args"],
        "keep_app_open": validate_boolean(params, "keep_app_open"),
        "emulator_policy": validate_choice(params, "emulator_policy", ("keep_open", "close_after", "restore_initial")),
        "dry_run": validate_boolean(params, "dry_run"),
        "verbose": validate_boolean(params, "verbose") or cli.verbose,
    }
    if result["apk_path"] is not None and (
        not isinstance(result["apk_path"], str) or not result["apk_path"].strip()
    ):
        raise ConfigError("Il parametro 'apk_path' deve essere null oppure un percorso non vuoto.")
    if result["test_script"] is not None and (
        not isinstance(result["test_script"], str) or not result["test_script"].strip()
    ):
        raise ConfigError("Il parametro 'test_script' deve essere null oppure un percorso non vuoto.")
    if not isinstance(result["test_args"], list) or any(not isinstance(item, str) for item in result["test_args"]):
        raise ConfigError("Il parametro 'test_args' deve essere un array di stringhe.")
    result["apk_path"] = result["apk_path"].strip() if result["apk_path"] else None
    result["test_script"] = result["test_script"].strip() if result["test_script"] else None
    if result["mode"] == "existing_apk" and not result["apk_path"]:
        raise ConfigError("'apk_path' è obbligatorio con mode=existing_apk.")
    if result["mode"] in ("pipeline", "run") and result["apk_path"]:
        raise ConfigError("'apk_path' deve essere null con mode=pipeline/run: l'APK viene prodotto dal builder.")
    if result["mode"] in ("pipeline", "existing_apk", "installed_app") and not result["test_script"]:
        raise ConfigError("'test_script' è obbligatorio quando è previsto un test funzionale.")
    if result["mode"] == "run" and result["test_script"] is not None:
        raise ConfigError("'test_script' deve essere null con mode=run: RUN non esegue test funzionali.")
    if result["mode"] == "run" and result["test_args"]:
        raise ConfigError("test_args deve essere vuoto con mode=run: RUN non esegue test funzionali.")
    if result["mode"] == "run" and result["apk_path"] is not None:
        raise ConfigError("'apk_path' deve essere null con mode=run: APK prodotto dal builder.")
    if result["mode"] == "run" and not result["keep_app_open"]:
        raise ConfigError("keep_app_open deve essere true con mode=run.")
    if result["mode"] == "run" and result["emulator_policy"] != "keep_open":
        raise ConfigError("emulator_policy deve essere keep_open con mode=run.")
    if result["mode"] == "ui_e2e" and result["test_script"] is not None:
        raise ConfigError("'test_script' deve essere null con mode=ui_e2e: viene usata la suite android-ui-e2e.")
    if result["mode"] == "ui_e2e" and result["apk_path"] is not None:
        raise ConfigError("'apk_path' deve essere null con mode=ui_e2e: l'APK viene prodotto dal builder.")
    if result["mode"] == "ui_e2e" and not result["app_activity"]:
        raise ConfigError("mode=ui_e2e richiede app_activity non vuota.")
    if result["mode"] == "ui_e2e" and result["test_args"]:
        raise ConfigError("test_args deve essere vuoto con mode=ui_e2e: la suite ha argomenti fissi.")
    if result["mode"] == "ui_e2e" and result["keep_app_open"]:
        raise ConfigError("mode=ui_e2e richiede keep_app_open=false.")
    return result


def android_log_directory(profile: str) -> Path:
    if ACTIVE_PROJECT_CONFIG is None:
        raise RunnerError("Configurazione project.json non inizializzata.")
    if profile.lower() not in ("debug", "release"):
        raise RunnerError(f"Profilo Android non valido per la directory log: {profile!r}")
    try:
        return resolve_build_layout_path(
            ROOT, ACTIVE_PROJECT_CONFIG, "host.linux",
            "target.native-android", f"android/logs/{profile.lower()}",
        )
    except ProjectConfigError as error:
        raise RunnerError(f"Directory log Android non valida: {error}") from error


def android_report_directory() -> Path:
    if ACTIVE_PROJECT_CONFIG is None:
        raise RunnerError("Configurazione project.json non inizializzata.")
    try:
        return resolve_build_layout_path(
            ROOT, ACTIVE_PROJECT_CONFIG, "host.linux",
            "target.native-android", "android/test-reports",
        )
    except ProjectConfigError as error:
        raise RunnerError(f"Directory report Android non valida: {error}") from error


def ui_e2e_test_command(*, verbose: bool = False) -> list[str]:
    """Invoca la suite UI E2E con configurazione e modalità verbose del runner."""
    command = [sys.executable, str(UI_E2E_SUITE), "--step", "android-ui-e2e"]
    if ACTIVE_PROJECT_CONFIG_PATH:
        command.extend(["-c", ACTIVE_PROJECT_CONFIG_PATH])
    if verbose:
        command.append("--verbose")
    return command


def write_tool_config(
    folder: Path, name: str, tool: str, data: dict[str, Any],
    *, project_document: dict[str, Any] | None = None,
) -> Path:
    """Crea un project-test.json completo preservando la configurazione selezionata."""
    source = project_document or ACTIVE_PROJECT_CONFIG
    if source is None:
        source = load_project_config(ROOT)
    project = copy.deepcopy(source)
    project["execution"]["tools"]["android"][tool] = data
    path = folder / name
    path.write_text(json.dumps(project, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def run_process(
    argv: list[str],
    *,
    label: str | None = None,
    env: dict[str, str] | None = None,
    cwd: Path = ROOT,
    verbose: bool = False,
) -> subprocess.CompletedProcess[str]:
    printable = subprocess.list2cmdline([str(item) for item in argv])
    if verbose:
        print(f"$ {printable}", flush=True)
    process = None
    try:
        process = subprocess.Popen(
            [str(item) for item in argv],
            cwd=cwd, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        output, _ = process.communicate()
    except KeyboardInterrupt:
        if process is not None and process.poll() is None:
            process.terminate()
            process.communicate()
        raise
    except OSError as error:
        raise RunnerError(f"Impossibile eseguire {printable}: {error}") from error
    completed = subprocess.CompletedProcess(
        [str(item) for item in argv], process.returncode, output or "",
    )
    for line in completed.stdout.splitlines():
        value = line.strip()
        if WARNING_PATTERN.search(value) and value and value not in CAPTURED_WARNINGS:
            CAPTURED_WARNINGS.append(value)
    if verbose:
        if completed.stdout:
            print(completed.stdout, end="" if completed.stdout.endswith("\n") else "\n", flush=True)
        print(f"[DEBUG] exit={completed.returncode}")
    return completed

def collect_failure_logcat(
    serial: str, *, profile: str, verbose: bool, max_lines: int,
) -> dict[str, Any]:
    """Salva le righe Logcat pertinenti in caso di avvio o UI E2E falliti."""
    try:
        adb = find_adb()
        captured = run_process(
            [adb, "-s", serial, "logcat", "-d", "-t", "5000"],
            label="raccolta Logcat diagnostico", verbose=verbose,
        )
        if captured.returncode != 0:
            raise RunnerError(
                f"Logcat non disponibile (exit {captured.returncode}): {captured.stdout[-3000:]}"
            )
        matched = [
            line for line in captured.stdout.splitlines()
            if LOGCAT_FILTER.search(line)
        ][-max_lines:]
        log_dir = android_log_directory(profile)
        log_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        serial_label = "".join(
            char if char.isalnum() or char in "-_" else "_" for char in serial
        )
        log_path = log_dir / f"android-failure-{timestamp}-{serial_label}.log"
        content = (
            "\n".join(matched)
            if matched else "Nessuna riga Logcat corrispondente ai filtri diagnostici."
        )
        log_path.write_text(content + "\n", encoding="utf-8")
        for line in matched:
            print(f"[LOGCAT] {line}", file=sys.stderr, flush=True)
        return {
            "status": "SAVED",
            "path": str(log_path.relative_to(ROOT)),
            "matched_lines": len(matched),
        }
    except (RunnerError, OSError, ValueError) as error:
        return {"status": "UNAVAILABLE", "error": str(error)}

def builder_params(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "profile": config["profile"],
        "ui_testing": config["mode"] == "ui_e2e",
        "dry_run": False,
        "verbose": config["verbose"],
    }

def builder_command(
    config_path: Path, serial: str, *, verbose: bool = False,
) -> list[str]:
    """Invoca il builder con seriale e modalità verbose del singolo run."""
    if not serial.strip():
        raise ValueError("Il seriale ADB del builder non può essere vuoto.")
    command = [
        sys.executable, str(BUILDER), "-c", str(config_path),
        "--serial", serial.strip(),
    ]
    if verbose:
        command.append("--verbose")
    return command


def lifecycle_params(
    config: dict[str, Any], *, app_mode: str,
    emulator_policy: str | None = None,
) -> dict[str, Any]:
    """Costruisce soltanto la configurazione persistente del lifecycle."""
    return {
        "app_name": config["app_name"],
        "app_package": config["app_package"],
        "app_mode": app_mode,
        "emulator_policy": emulator_policy or config["emulator_policy"],
        "dry_run": False,
        "verbose": config["verbose"],
    }

def lifecycle_command(
    config_path: Path, *, serial: str | None = None, avd_name: str | None = None,
    verbose: bool = False,
) -> list[str]:
    """Aggiunge alla CLI dispositivo e modalità verbose del singolo run."""
    if serial is not None and avd_name is not None:
        raise ValueError("Specificare serial oppure avd_name, non entrambi.")
    if serial is None and avd_name is None:
        raise ValueError("Specificare serial oppure avd_name per il lifecycle.")
    if serial is not None and not serial.strip():
        raise ValueError("Il seriale ADB non può essere vuoto.")
    if avd_name is not None and not avd_name.strip():
        raise ValueError("Il nome AVD non può essere vuoto.")
    command = [sys.executable, str(LIFECYCLE), "-c", str(config_path)]
    if serial is not None:
        command.extend(["--serial", serial.strip()])
    elif avd_name is not None:
        command.extend(["--avd-name", avd_name.strip()])
    if verbose:
        command.append("--verbose")
    return command


def functional_test_command(
    script: Path, serial: str, test_args: list[str], *, verbose: bool,
) -> list[str]:
    """Invoca il test funzionale propagando --verbose quando richiesto."""
    command = [sys.executable, str(script), "--serial", serial, *test_args]
    if verbose and "--verbose" not in command:
        command.append("--verbose")
    return command


def cleanup_app_mode(config: dict[str, Any], *, primary_error: str | None) -> str:
    """Evita di avviare un'app vecchia durante il cleanup di un RUN fallito."""
    if config["mode"] == "lifecycle_only":
        return "none"
    if config["mode"] == "ui_e2e":
        return "stop"
    if config["mode"] == "run" and primary_error:
        return "none"
    return "keep" if config["keep_app_open"] else "stop"


def cleanup_emulator_policy(
    config: dict[str, Any], *, avd_started_by_runner: bool,
    aggregate_suite: bool = False,
) -> str:
    """Resolve the runner policy to the lifecycle's explicit end-state policy."""
    policy = config["emulator_policy"]
    if policy == "restore_initial":
        if aggregate_suite and config["mode"] == "ui_e2e":
            # The target coordinator still needs the AVD for smoke and probe.
            return "keep_open"
        return "close_after" if avd_started_by_runner else "keep_open"
    return policy


def extract_diagnostic(output: str, marker: str) -> dict[str, Any]:
    for line in reversed(output.splitlines()):
        if line.startswith(marker):
            try:
                value = json.loads(line[len(marker):])
            except json.JSONDecodeError as error:
                raise RunnerError(f"Diagnostica JSON non valida restituita da {marker.strip()}") from error
            if isinstance(value, dict):
                return value
    raise RunnerError(f"Il componente non ha restituito {marker.strip()}")


def force_stop_app_process(
    adb: str, serial: str, package: str, *, verbose: bool,
) -> dict[str, Any]:
    """Arresta il package e verifica la scomparsa del PID."""
    print(f"Arresto e verifica processo Android: {package}", flush=True)
    try:
        return force_stop_and_verify(adb, serial, package)
    except AndroidAppProcessError as error:
        raise RunnerError(str(error)) from error

def start_ui_e2e(
    adb: str, serial: str, package: str, activity: str, *,
    verbose: bool,
) -> None:
    """Avvia l'Activity UI-test e conferma che sia in primo piano."""
    started = run_process(
        [adb, "-s", serial, "shell", "am", "start", "-n", f"{package}/{activity}",
         "--ez", "ciao_gui_ui_testing", "true",
         "--ei", "ciao_gui_ui_testing_port", str(UI_E2E_PORT)],
        label="avvio Activity Android", verbose=verbose,
    )
    if started.returncode != 0:
        raise RunnerError(f"Avvio Activity UI-testing non riuscito: {started.stdout[-3000:]}")
    print(f"Comando di avvio Activity accettato: {package}/{activity}.", flush=True)
    while True:
        state = run_process(
            [adb, "-s", serial, "shell", "dumpsys", "activity", "activities"],
            label="verifica Activity in primo piano", verbose=verbose,
        )
        if state.returncode != 0:
            raise RunnerError(f"Verifica Activity Android non riuscita: {state.stdout[-3000:]}")
        resumed = [
            line.strip() for line in state.stdout.splitlines()
            if ("mResumedActivity" in line or "topResumedActivity" in line)
            and package in line and activity.rsplit('.', 1)[-1] in line
        ]
        if resumed:
            print(f"PASS: Activity {package}/{activity} confermata in primo piano.", flush=True)
            break
        time.sleep(0.5)

    forwarded = run_process(
        [adb, "-s", serial, "forward", f"tcp:{UI_E2E_PORT}", f"tcp:{UI_E2E_PORT}"],
        label="port forwarding ADB", verbose=verbose,
    )
    if forwarded.returncode != 0:
        raise RunnerError(f"Port forwarding MCP non riuscito: {forwarded.stdout[-3000:]}")
    listed = run_process(
        [adb, "forward", "--list"], label="verifica port forwarding ADB", verbose=verbose,
    )
    if listed.returncode != 0:
        raise RunnerError(f"Impossibile verificare il port forwarding ADB: {listed.stdout[-3000:]}")
    expected = (serial, f"tcp:{UI_E2E_PORT}", f"tcp:{UI_E2E_PORT}")
    mappings = [tuple(line.split()[:3]) for line in listed.stdout.splitlines() if len(line.split()) >= 3]
    if expected not in mappings:
        raise RunnerError(f"Port forwarding MCP non confermato: {expected!r}")
    print(f"PASS: port forwarding MCP confermato su http://127.0.0.1:{UI_E2E_PORT}/mcp", flush=True)

def remove_ui_e2e_forward(adb: str, serial: str, *, verbose: bool) -> None:
    listed = run_process(
        [adb, "forward", "--list"], label="verifica port forwarding ADB", verbose=verbose,
    )
    if listed.returncode != 0:
        raise RunnerError(f"Impossibile verificare il port forwarding ADB: {listed.stdout[-3000:]}")
    expected = (serial, f"tcp:{UI_E2E_PORT}", f"tcp:{UI_E2E_PORT}")
    mappings = [tuple(line.split()[:3]) for line in listed.stdout.splitlines() if len(line.split()) >= 3]
    if expected in mappings:
        removed = run_process(
            [adb, "-s", serial, "forward", "--remove", f"tcp:{UI_E2E_PORT}"],
            label="rimozione port forwarding MCP", verbose=verbose,
        )
        if removed.returncode != 0:
            raise RunnerError(f"Rimozione port forwarding MCP non riuscita: {removed.stdout[-3000:]}")
    verified = run_process(
        [adb, "forward", "--list"], label="verifica rimozione port forwarding", verbose=verbose,
    )
    if verified.returncode != 0:
        raise RunnerError(f"Impossibile verificare la rimozione del port forwarding: {verified.stdout[-3000:]}")
    remaining = [tuple(line.split()[:3]) for line in verified.stdout.splitlines() if len(line.split()) >= 3]
    if expected in remaining:
        raise RunnerError(f"Port forwarding MCP ancora presente dopo la rimozione: {expected!r}")
    print("PASS: port forwarding MCP rimosso e assenza verificata.", flush=True)

def find_adb() -> str:
    candidates = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = os.environ.get(key, "").strip()
        if value:
            candidates.append(Path(value).expanduser())
    home = Path.home()
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            candidates.append(Path(local) / "Android" / "Sdk")
    elif sys.platform == "darwin":
        candidates.append(home / "Library" / "Android" / "sdk")
    candidates.append(home / "Android" / "Sdk")
    for sdk in candidates:
        adb = sdk / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb")
        if adb.is_file():
            return str(adb)
    from shutil import which
    located = which(os.environ.get("ADB", "adb"))
    if located:
        return located
    raise RunnerError("ADB non trovato. Impostare ANDROID_HOME oppure rendere adb disponibile nel PATH.")


def print_result_summary(report: dict[str, Any], report_path: Path) -> None:
    """Mostra in modalità predefinita soltanto anomalie e relative cause."""
    phases = report.get("phases", {})
    failures: list[tuple[str, dict[str, Any]]] = []
    warnings: list[str] = []
    warnings.extend(CAPTURED_WARNINGS)
    warning_pattern = WARNING_PATTERN
    for name, phase in phases.items():
        if not isinstance(phase, dict):
            continue
        if phase.get("status") in ("FAIL", "BLOCKED", "ERROR"):
            failures.append((name, phase))
        output = phase.get("output")
        if isinstance(output, str):
            for line in output.splitlines():
                if warning_pattern.search(line):
                    value = line.strip()
                    if value and value not in warnings:
                        warnings.append(value)

    print(f"ESITO: {report.get('result', 'UNKNOWN')}")
    for name, phase in failures:
        diagnostic = phase.get("diagnostic")
        reason = None
        if isinstance(diagnostic, dict):
            reason = diagnostic.get("error") or diagnostic.get("message")
        reason = reason or phase.get("error") or phase.get("reason")
        if not reason:
            reason = f"exit {phase['exit_code']}" if phase.get("exit_code") is not None else "controllo non riuscito"
        print(f"{phase.get('status', 'FAIL')} {name}: {reason}")
        output = phase.get("output")
        if isinstance(output, str):
            details = [
                line.strip() for line in output.splitlines()
                if line.strip() and (
                    re.search(r"\b(?:ERROR|FAIL|FATAL|Exception|Traceback)\b", line, re.IGNORECASE)
                )
            ]
            for line in details[-5:]:
                print(f"  {line[:500]}")

    if report.get("primary_error") and not failures:
        print(f"FAIL orchestrazione: {report['primary_error']}")
    if report.get("cleanup_error") and not any(name == "cleanup" for name, _ in failures):
        print(f"FAIL cleanup: {report['cleanup_error']}")
    if report.get("failure_diagnostics"):
        logcat = report["failure_diagnostics"].get("logcat", {})
        if isinstance(logcat, dict) and logcat.get("status") == "SAVED":
            print(f"Diagnostica Logcat: {logcat.get('path')}")
        elif isinstance(logcat, dict) and logcat.get("status") == "UNAVAILABLE":
            print(f"WARNING Logcat non disponibile: {logcat.get('error')}")

    for warning in warnings:
        print(warning[:500])
    print(f"Report completo: {report_path}")


def main(argv: list[str] | None = None) -> int:
    CAPTURED_WARNINGS.clear()
    started = time.monotonic()
    report: dict[str, Any] = {
        "tool": "app-test-runner",
        "host": sys.platform,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "phases": {},
    }
    config: dict[str, Any] | None = None
    serial: str | None = None
    primary_error: str | None = None
    cleanup_error: str | None = None
    ui_forward_cleanup_error: str | None = None
    avd_started_by_runner = False
    interrupted = False
    temp_context = tempfile.TemporaryDirectory(prefix="ciao-android-runner-")
    temp_root = Path(temp_context.name)

    try:
        config = load_configuration(argv)
        report["mode"] = config["mode"]
        report["profile"] = config["profile"]
        report["dry_run"] = config["dry_run"]
        if config["dry_run"]:
            print("PIANO DRY-RUN:")
            print(f"  modalità: {config['mode']}")
            print(f"  AVD: {config['avd_name'] or 'da scegliere dall’elenco AVD'}")
            print(f"  app: {config['app_name']} ({config['app_package']})")
            print(f"  build: {'sì' if config['mode'] in ('pipeline', 'ui_e2e', 'run') else 'no'}")
            print(f"  installazione: {'sì' if config['mode'] in ('pipeline', 'ui_e2e', 'run', 'existing_apk') else 'no'}")
            test_label = "suite android-ui-e2e" if config["mode"] == "ui_e2e" else (config["test_script"] or "nessuno")
            cleanup_label = f"cleanup app/forwarding; policy AVD={config['emulator_policy']}"
            print(f"  test: {test_label}")
            print(f"  cleanup: {cleanup_label}")
            report["result"] = "DRY_RUN"
            report["phases"]["cleanup"] = {"status": "SKIP", "reason": "dry_run"}
            report["finished_utc"] = datetime.now(timezone.utc).isoformat()
            report["duration_seconds"] = round(time.monotonic() - started, 2)
            dry_report_dir = android_report_directory()
            dry_report_dir.mkdir(parents=True, exist_ok=True)
            dry_report_path = dry_report_dir / f"app-test-runner-dry-run-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
            dry_report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\\n", encoding="utf-8")
            if config["verbose"]:
                print("APP_TEST_RUNNER_RESULT=" + json.dumps(report, ensure_ascii=False))
                print(f"Report salvato: {dry_report_path}")
            else:
                print_result_summary(report, dry_report_path)
            return 0

        # Ogni test funzionale usa un AVD presente nell'elenco SDK.
        try:
            if config["avd_name"]:
                config["avd_name"] = choose_avd(
                    resolve_emulator_path(), selected=config["avd_name"], interactive=False
                )
            else:
                config["avd_name"] = choose_avd(resolve_emulator_path())
        except AvdSelectionError as error:
            raise RunnerError(str(error)) from error
        report["avd_name"] = config["avd_name"]
        print(f"AVD selezionato: {config['avd_name']}", flush=True)

        # Il lifecycle avvia/riutilizza l'AVD scelto e restituisce il seriale effettivo.
        preflight_file = write_tool_config(
            temp_root, "lifecycle-preflight.json", "lifecycle",
            lifecycle_params(
                config, app_mode="none", emulator_policy="keep_open",
            ),
        )
        preflight = run_process(
            lifecycle_command(
                preflight_file, avd_name=config["avd_name"], verbose=config["verbose"],
            ),
            label="preparazione e boot AVD",
            verbose=config["verbose"],
        )
        preflight_diag = extract_diagnostic(preflight.stdout, "DIAGNOSTICA_FINALE=")
        avd_started_by_runner = preflight_diag.get("avd_started_by_script") is True
        report["avd_started_by_runner"] = avd_started_by_runner
        candidate_serial = preflight_diag.get("serial")
        if isinstance(candidate_serial, str) and candidate_serial:
            serial = candidate_serial
            report["serial"] = serial
        if preflight.returncode != 0 or preflight_diag.get("result") != "SUCCESS":
            report["phases"]["lifecycle"] = {
                "status": "FAIL",
                "diagnostic": preflight_diag,
                "output": preflight.stdout[-12000:],
            }
            raise RunnerError(f"Preparazione ADB/AVD non riuscita: {preflight_diag.get('error', preflight.stdout[-3000:])}")
        if not serial:
            raise RunnerError("Il lifecycle non ha restituito il seriale ADB selezionato.")
        report["phases"]["lifecycle"] = {"status": "PASS", "diagnostic": preflight_diag}

        apk_path: Path | None = None
        mode = config["mode"]
        if mode in ("pipeline", "ui_e2e", "run"):
            build_file = write_tool_config(temp_root, "build-params.json", "builder", builder_params(config))
            built = run_process(
                builder_command(build_file, serial, verbose=config["verbose"]),
                label="build Android Debug/Release",
                verbose=config["verbose"],
            )
            build_diag = extract_diagnostic(built.stdout, "ANDROID_BUILD_RESULT=")
            if built.returncode != 0 or build_diag.get("result") != "SUCCESS":
                report["phases"]["build"] = {
                    "status": "FAIL",
                    "diagnostic": build_diag,
                    "output": built.stdout[-12000:],
                }
                raise RunnerError(f"Build Android non riuscita: {build_diag.get('error', built.stdout[-3000:])}")
            apk_path = Path(str(build_diag.get("apk", ""))).expanduser()
            if not apk_path.is_absolute():
                apk_path = (ROOT / apk_path).resolve()
            if not apk_path.is_file():
                raise RunnerError(f"APK dichiarato dal builder non trovato: {apk_path}")
            report["phases"]["build"] = {"status": "PASS", "diagnostic": build_diag}
        elif mode == "existing_apk":
            apk_path = Path(config["apk_path"]).expanduser()
            if not apk_path.is_absolute():
                apk_path = (ROOT / apk_path).resolve()
            if not apk_path.is_file():
                raise RunnerError(f"APK non trovato: {apk_path}")
            report["phases"]["build"] = {"status": "SKIP", "reason": "APK esistente"}
        else:
            report["phases"]["build"] = {"status": "SKIP", "reason": f"mode={mode}"}

        adb = find_adb()
        if apk_path is not None:
            installed = run_process(
                [adb, "-s", serial, "install", "-r", str(apk_path)],
                label="installazione APK sull'AVD",
                verbose=config["verbose"],
            )
            if installed.returncode != 0 or "Success" not in installed.stdout:
                raise RunnerError(f"Installazione APK non riuscita: {installed.stdout[-3000:]}")
            package_path = run_process(
                [adb, "-s", serial, "shell", "pm", "path", config["app_package"]],
                label="verifica package installato", verbose=config["verbose"],
            )
            if package_path.returncode != 0 or "package:" not in package_path.stdout:
                raise RunnerError(
                    f"Installazione eseguita ma package non rilevato da pm path: "
                    f"{package_path.stdout[-3000:]}"
                )
            print(f"PASS: package {config['app_package']} installato e rilevato da pm path.", flush=True)
            report["phases"]["install"] = {
                "status": "PASS", "apk": str(apk_path),
                "package_path": package_path.stdout.strip(),
            }
        else:
            report["phases"]["install"] = {"status": "SKIP", "reason": "app già installata"}

        if mode == "ui_e2e":
            report["phases"]["prelaunch_cleanup"] = force_stop_app_process(
                adb, serial, config["app_package"], verbose=config["verbose"],
            )
            start_ui_e2e(
                adb, serial, config["app_package"], config["app_activity"], verbose=config["verbose"],
            )
            report["phases"]["launch"] = {
                "status": "PASS",
                "method": "am start con ciao_gui_ui_testing=true",
                "mcp_url": f"http://127.0.0.1:{UI_E2E_PORT}/mcp",
            }
        else:
            start_file = write_tool_config(
                temp_root, "lifecycle-start.json", "lifecycle",
                lifecycle_params(
                    config,
                    app_mode="none" if mode == "lifecycle_only" else "start",
                    emulator_policy="keep_open",
                ),
            )
            launched = run_process(
                lifecycle_command(start_file, serial=serial, verbose=config["verbose"]),
                label="avvio e verifica applicazione",
                verbose=config["verbose"],
            )
            start_diag = extract_diagnostic(launched.stdout, "DIAGNOSTICA_FINALE=")
            if launched.returncode != 0 or start_diag.get("result") != "SUCCESS":
                report["phases"]["launch"] = {
                    "status": "FAIL",
                    "diagnostic": start_diag,
                    "output": launched.stdout[-12000:],
                }
                raise RunnerError(f"Avvio/verifica app non riuscito: {start_diag.get('error', launched.stdout[-3000:])}")
            report["phases"]["launch"] = (
                {"status": "SKIP", "reason": "mode=lifecycle_only"}
                if mode == "lifecycle_only"
                else {"status": "PASS", "diagnostic": start_diag}
            )

        if mode == "ui_e2e":
            test_env = os.environ.copy()
            test_env.update({
                "ADB": adb,
                "CIAO_GUI_ANDROID_SERIAL": serial,
                "CIAO_GUI_ANDROID_RUNNER_ACTIVE": "1",
            })
            tested = run_process(
                ui_e2e_test_command(verbose=config["verbose"]),
                label="test Android",
                env=test_env,
                verbose=config["verbose"],
            )
            report["phases"]["test"] = {
                "status": "PASS" if tested.returncode == 0 else "FAIL",
                "exit_code": tested.returncode,
                "script": "scripts/test/test-suite.py --step android-ui-e2e",
                "output": tested.stdout[-12000:],
            }
            if tested.returncode != 0:
                raise RunnerError(f"Suite UI E2E Android non superata (exit {tested.returncode}).")
        elif mode == "run":
            report["phases"]["test"] = {"status": "SKIP", "reason": "mode=run: esecuzione applicativa senza test"}
        elif mode != "lifecycle_only":
            test_script = (ROOT / config["test_script"]).resolve()
            if not test_script.is_file() or ROOT not in test_script.parents:
                raise RunnerError(f"Script di test non trovato o esterno alla repository: {test_script}")
            test_env = os.environ.copy()
            test_env["ADB"] = adb
            test_env.update({
                "CIAO_GUI_ANDROID_SERIAL": serial,
                "CIAO_GUI_ANDROID_APP_NAME": config["app_name"],
                "CIAO_GUI_ANDROID_PACKAGE": config["app_package"],
                "CIAO_GUI_ANDROID_APK": str(apk_path) if apk_path else "",
                "CIAO_GUI_ANDROID_PROFILE": config["profile"],
            })
            tested = run_process(
                functional_test_command(
                    test_script, serial, config["test_args"], verbose=config["verbose"],
                ),
                label="test Android",
                env=test_env,
                verbose=config["verbose"],
            )
            report["phases"]["test"] = {
                "status": "PASS" if tested.returncode == 0 else "FAIL",
                "exit_code": tested.returncode,
                "script": str(test_script.relative_to(ROOT)),
                "output": tested.stdout[-8000:],
            }
            if tested.returncode != 0:
                raise RunnerError(f"Test funzionale fallito (exit {tested.returncode}).")
        else:
            report["phases"]["test"] = {"status": "SKIP", "reason": "mode=lifecycle_only"}

    except KeyboardInterrupt:
        interrupted = True
        primary_error = "Operazione interrotta dall'utente con Ctrl+C."
        report["primary_error"] = primary_error
        print(f"INTERRUZIONE ORCHESTRAZIONE ANDROID: {primary_error}", file=sys.stderr)
    except (ConfigError, RunnerError, OSError, ValueError) as error:
        primary_error = str(error)
        report["primary_error"] = primary_error
        print(f"ERRORE ORCHESTRAZIONE ANDROID: {primary_error}", file=sys.stderr)

    finally:
        launch_failed = report["phases"].get("launch", {}).get("status") == "FAIL"
        ui_e2e_failed = (
            config is not None
            and config["mode"] == "ui_e2e"
            and (
                report["phases"].get("test", {}).get("status") == "FAIL"
                or (
                    primary_error is not None
                    and report["phases"].get("install", {}).get("status") == "PASS"
                )
            )
        )
        if config is not None and serial and not config["dry_run"] and (launch_failed or ui_e2e_failed):
            logcat_diagnostic = collect_failure_logcat(
                serial,
                profile=config["profile"],
                verbose=config["verbose"],
                max_lines=160 if ui_e2e_failed else 120,
            )
            report["failure_diagnostics"] = {"logcat": logcat_diagnostic}
            if logcat_diagnostic["status"] == "SAVED":
                print(f"Logcat Android salvato: {logcat_diagnostic['path']}", file=sys.stderr)
            else:
                print(
                    f"AVVISO: raccolta Logcat non riuscita: {logcat_diagnostic['error']}",
                    file=sys.stderr,
                )

        if config is not None and serial and not config["dry_run"] and config["mode"] == "ui_e2e":
            try:
                remove_ui_e2e_forward(find_adb(), serial, verbose=config["verbose"])
            except (RunnerError, OSError, ValueError) as error:
                ui_forward_cleanup_error = str(error)
        if config is not None and not config["dry_run"] and (serial or avd_started_by_runner):
            cleanup_mode = cleanup_app_mode(config, primary_error=primary_error)
            effective_emulator_policy = cleanup_emulator_policy(
                config,
                avd_started_by_runner=avd_started_by_runner,
                aggregate_suite=os.environ.get("CIAO_GUI_ANDROID_AGGREGATE") == "1",
            )
            cleanup_file = write_tool_config(
                temp_root, "lifecycle-cleanup.json", "lifecycle",
                lifecycle_params(
                    config, app_mode=cleanup_mode,
                    emulator_policy=effective_emulator_policy,
                ),
            )
            try:
                cleaned = run_process(
                    lifecycle_command(cleanup_file, serial=serial, verbose=config["verbose"]),
                    label="cleanup app ed emulatore",
                    verbose=config["verbose"],
                )
                cleanup_diag = extract_diagnostic(cleaned.stdout, "DIAGNOSTICA_FINALE=")
                cleanup_ok = cleaned.returncode == 0 and cleanup_diag.get("result") == "SUCCESS"
                report["phases"]["cleanup"] = {
                    "status": "PASS" if cleanup_ok else "FAIL",
                    "diagnostic": cleanup_diag,
                    "avd_policy": effective_emulator_policy,
                    "configured_avd_policy": config["emulator_policy"],
                    "avd_started_by_runner": avd_started_by_runner,
                    "port_forwarding": "rimosso" if config["mode"] == "ui_e2e" else "non applicabile",
                    "output": cleaned.stdout[-12000:] if not cleanup_ok else "",
                }
                if not cleanup_ok:
                    cleanup_error = str(cleanup_diag.get("error", cleaned.stdout[-3000:]))
            except (RunnerError, OSError, ValueError) as error:
                cleanup_error = str(error)
                report["phases"]["cleanup"] = {"status": "FAIL", "error": cleanup_error}
        elif config is not None:
            report["phases"]["cleanup"] = {"status": "SKIP", "reason": "nessun dispositivo avviato"}
        if cleanup_error:
            report["cleanup_error"] = cleanup_error
            print(f"ERRORE CLEANUP ANDROID: {cleanup_error}", file=sys.stderr)
        if ui_forward_cleanup_error:
            report["cleanup_error"] = ui_forward_cleanup_error
            print(f"ERRORE CLEANUP PORT FORWARDING ANDROID: {ui_forward_cleanup_error}", file=sys.stderr)
        temp_context.cleanup()

    report["duration_seconds"] = round(time.monotonic() - started, 2)
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    phase_statuses = [item.get("status") for item in report["phases"].values()]
    if interrupted:
        report["result"] = "INTERRUPTED"
        exit_code = 130
    elif primary_error or cleanup_error or ui_forward_cleanup_error or "FAIL" in phase_statuses:
        report["result"] = "FAIL"
        exit_code = 1
    else:
        report["result"] = "SUCCESS"
        exit_code = 0

    report_dir = android_report_directory()
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / f"app-test-runner-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if config is not None and config["verbose"]:
        print("APP_TEST_RUNNER_RESULT=" + json.dumps(report, ensure_ascii=False))
        print(f"Report salvato: {report_path}")
    else:
        print_result_summary(report, report_path)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
