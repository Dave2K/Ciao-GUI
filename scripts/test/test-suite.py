#!/usr/bin/env python3
"""Esegue la baseline automatizzata Ciao-GUI senza dipendenze Python esterne."""

from __future__ import annotations

import argparse
import builtins
import importlib.util
import json
import os
import platform
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


VERBOSE = False
WARNING_OUTPUT_PATTERN = re.compile(
    r"\b(?:warn(?:ing)?s?|avvis[oi]|attenzion[ei])\b|\b[a-z][a-z0-9_]*warning\b",
    re.IGNORECASE,
)


def is_warning_output_line(line: str) -> bool:
    """Identifica warning utili da mostrare anche senza --verbose."""
    return WARNING_OUTPUT_PATTERN.search(line) is not None


def print(*args: Any, **kwargs: Any) -> None:
    """In modalità silent mostra i warning; --verbose abilita tutto l'output."""
    message = " ".join(str(arg) for arg in args)
    if VERBOSE or is_warning_output_line(message):
        builtins.print(*args, **kwargs)
LOG_CHUNKS: list[str] = []
LOG_PATH: Path | None = None
COMMAND_TIMEOUT: int | None = None
TARGET_STEP_TIMEOUT: int | None = None


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "android"))
sys.path.insert(0, str(ROOT / "tools" / "common"))
from project_config import ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path  # noqa: E402
from app_process import AndroidAppProcessError, force_stop_and_verify  # noqa: E402
from avd_selection import AvdSelectionError, choose_avd, choose_running_avd, resolve_emulator_path, running_avds  # noqa: E402


def host_name() -> str:
    system = platform.system().lower()
    return {"linux": "linux", "windows": "windows", "darwin": "macos"}.get(
        system, system
    )


def diagnostic_excerpt(stdout: str, stderr: str, *, max_lines: int = 3) -> str:
    """Restituisce le ultime righe utili per spiegare un esito negativo."""
    source = stderr if stderr.strip() else stdout
    lines = [line.strip() for line in source.splitlines() if line.strip()]
    return " | ".join(lines[-max_lines:])


def result_line(name: str, status: str, reason: str | None = None) -> str:
    """Formatta un esito sintetico senza perdere la motivazione dei problemi."""
    suffix = f" - {reason}" if reason and status in ("FAIL", "BLOCKED", "SKIP") else ""
    return f"[{status}] {name}{suffix}"


def emit_summary(
    counts: dict[str, int],
    results: list[dict[str, Any]],
    *,
    report_path: Path,
    log_path: Path,
    heading: str = "RIEPILOGO",
) -> None:
    """Mostra solo PASS/FAIL/BLOCKED; i dettagli compaiono solo per esiti negativi."""
    if VERBOSE:
        builtins.print(f"\n===== {heading} =====")
        builtins.print(" ".join(f"{key}={value}" for key, value in counts.items()))
        builtins.print(f"Report: {report_path.relative_to(ROOT).as_posix()}")
        if LOG_CHUNKS:
            builtins.print(f"Log dettagliato: {log_path.relative_to(ROOT).as_posix()}")
        return

    for item in results:
        status = item.get("status", "BLOCKED")
        if status in ("FAIL", "BLOCKED"):
            builtins.print(result_line(item.get("name", "Controllo"), status, item.get("reason")))
    builtins.print(" ".join(f"{key}={counts.get(key, 0)}" for key in ("PASS", "FAIL", "BLOCKED")))



def emit_skipped_target(
    target: str,
    host: str,
    required_host: str,
    report_dir: Path,
) -> int:
    """Registra come SKIP un target non applicabile all'host corrente."""
    report_dir.mkdir(parents=True, exist_ok=True)
    reason = f"supportato solo su host {required_host}; host rilevato: {host}"
    results = [{"name": f"Target {target}", "status": "SKIP", "reason": reason}]
    counts = {"PASS": 0, "FAIL": 0, "BLOCKED": 0, "SKIP": 1}
    report_path = report_dir / f"test-suite-target-{target}.json"
    log_path = report_path.with_suffix(".log")
    aggregate = {
        "project": "Ciao-GUI",
        "host": host,
        "target": target,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "steps": [],
        "results": results,
        "summary": counts,
    }
    report_path.write_text(
        json.dumps(aggregate, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    log_path.write_text(
        result_line(results[0]["name"], "SKIP", reason) + "\n",
        encoding="utf-8",
    )
    emit_summary(
        counts, results,
        report_path=report_path,
        log_path=log_path,
        heading="RIEPILOGO TARGET",
    )
    return 0

def report(message: str, verbalize: bool = False, *, marker: bool = True) -> None:
    """Stampa timestamp e nome del controllo; un solo punto all'avvio in modalità essenziale."""
    timestamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    if verbalize or not marker:
        print(f"[{timestamp}] {message}" if verbalize else f"[{timestamp}]", flush=True)
    else:
        print(f"[{timestamp}] . {message}", flush=True)


def app_test_runner_command(
    scenario: str, *, config_path: str | None = None, avd_name: str | None = None,
) -> list[str]:
    """Costruisce il comando runner preservando la configurazione selezionata."""
    command = [
        sys.executable,
        str(ROOT / "tools" / "android" / "app-test-runner" / "app-test-runner.py"),
        "--scenario",
        scenario,
    ]
    if config_path:
        command.extend(["-c", config_path])
    if avd_name:
        command.extend(["--avd-name", avd_name])
    return command


def native_ui_e2e_command(target: str, *, config_path: str | None = None) -> list[str]:
    """Invoca il test Native UI E2E mantenendo il project.json selezionato."""
    command = [
        sys.executable,
        str(ROOT / "scripts" / "test" / "test-native-ui-e2e.py"),
        "--target",
        target,
    ]
    if config_path:
        command.extend(["-c", config_path])
    return command


def propagate_android_serial(
    env: dict[str, str],
    adb: str,
    emulator: str,
    avd_name: str,
) -> str:
    """Propaga agli step aggregati il seriale dell'AVD scelto all'ingresso."""
    active_avds = running_avds(adb, emulator)
    selected_serial = active_avds.get(avd_name)
    if not selected_serial:
        raise AvdSelectionError(
            f"L'AVD scelto {avd_name!r} non risulta attivo e pronto dopo UI E2E."
        )
    env["CIAO_GUI_ANDROID_SERIAL"] = selected_serial
    return selected_serial


def capture_android_target_avd_state(
    adb: str, emulator: str, *, avd_name: str,
) -> str | None:
    """Restituisce il seriale dell'AVD scelto se era già attivo all'ingresso."""
    return running_avds(adb, emulator).get(avd_name)


def report_android_target_avd_state(message: str) -> None:
    """Mostra in modalità verbose lo stato AVD ripristinato dal target."""
    if VERBOSE:
        print(f"[PASS] Ripristino stato iniziale AVD: {message}", flush=True)


def run_adb_command_with_warning(
    command: list[str],
    *,
    timeout: float,
    warning_after: float,
    description: str,
    serial: str,
) -> subprocess.CompletedProcess[str]:
    """Esegue un comando ADB: wait_time avvisa, timeout termina il comando."""
    started = time.monotonic()
    process = subprocess.Popen(
        command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        if 0 < warning_after < timeout:
            try:
                output, _ = process.communicate(timeout=warning_after)
            except subprocess.TimeoutExpired as warning:
                elapsed = time.monotonic() - started
                partial = warning.output or ""
                if isinstance(partial, bytes):
                    partial = partial.decode(errors="replace")
                print(
                    f"WARNING [Android/test-suite]: {description} ancora in corso dopo "
                    f"{elapsed:.1f}s; AVD serial={serial}; wait_time={warning_after:g}s; "
                    f"timeout={timeout:g}s; comando={' '.join(command)}. "
                    "Continuo ad attendere; Ctrl+C interrompe. "
                    f"Ultima risposta: {partial.strip()[-1000:] or 'nessun output.'}",
                    flush=True,
                )
                try:
                    output, _ = process.communicate(timeout=max(0.01, timeout - elapsed))
                except subprocess.TimeoutExpired:
                    process.kill()
                    output, _ = process.communicate()
                    raise AvdSelectionError(
                        f"TIMEOUT dopo {timeout:g}s durante {description} per AVD {serial}: "
                        f"{' '.join(command)}. Output: {(output or '').strip()[-2000:]}"
                    )
        else:
            try:
                output, _ = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                output, _ = process.communicate()
                raise AvdSelectionError(
                    f"TIMEOUT dopo {timeout:g}s durante {description} per AVD {serial}: "
                    f"{' '.join(command)}. Output: {(output or '').strip()[-2000:]}"
                )
    except KeyboardInterrupt:
        if process.poll() is None:
            process.terminate()
            try:
                process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, output or "")


def finalize_android_target_avd(
    adb: str, emulator: str, *, avd_name: str | None,
    initial_serial: str | None, selected_serial: str | None, timeout: float,
    warning_after: float, adb_timeout: float,
) -> str:
    """Ripristina lo stato AVD del target aggregato dopo smoke e probe."""
    active = running_avds(adb, emulator)
    if initial_serial:
        if initial_serial not in active.values():
            raise AvdSelectionError(
                f"L'AVD già attivo all'ingresso ({initial_serial}) non risulta più pronto al termine."
            )
        message = f"AVD preesistente {initial_serial} mantenuto acceso."
        report_android_target_avd_state(message)
        return message
    serial = selected_serial
    if not serial and avd_name:
        serial = active.get(avd_name)
    if not serial or serial not in active.values():
        message = "AVD target già spento; nessuno shutdown necessario."
        report_android_target_avd_state(message)
        return message
    if not serial.startswith("emulator-"):
        raise AvdSelectionError(f"Il seriale target {serial!r} non identifica un AVD.")
    if timeout <= 0 or adb_timeout <= 0 or warning_after < 0:
        raise AvdSelectionError("Timeout e wait_time per lo shutdown AVD non validi.")
    started = time.monotonic()
    deadline = started + timeout

    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise AvdSelectionError(f"TIMEOUT dopo {timeout:g}s prima di arrestare AVD {serial}.")
    stopped = run_adb_command_with_warning(
        [adb, "-s", serial, "emu", "kill"],
        timeout=min(adb_timeout, remaining),
        warning_after=min(warning_after, remaining),
        description="richiesta di arresto AVD",
        serial=serial,
    )
    if stopped.returncode != 0:
        raise AvdSelectionError(
            f"Arresto AVD {serial} non riuscito (exit {stopped.returncode}): {stopped.stdout.strip()}"
        )

    warned = False
    last_response = "richiesta adb emu kill completata"
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise AvdSelectionError(
                f"TIMEOUT dopo {timeout:g}s: AVD {serial} ancora presente in ADB. "
                f"Ultima risposta: {last_response}"
            )
        elapsed = time.monotonic() - started
        devices = run_adb_command_with_warning(
            [adb, "devices"],
            timeout=min(adb_timeout, remaining),
            warning_after=max(0, min(warning_after - elapsed, remaining)),
            description="verifica disconnessione AVD",
            serial=serial,
        )
        if devices.returncode != 0:
            raise AvdSelectionError(f"Verifica shutdown ADB non riuscita: {devices.stdout.strip()}")
        present = any(
            line.split() and line.split()[0] == serial
            for line in devices.stdout.splitlines()[1:]
        )
        last_response = (
            f"seriale {serial} ancora presente; output adb devices: "
            f"{devices.stdout.strip()[-1000:]}"
        )
        if not present:
            message = f"AVD avviato dalla suite ({serial}) arrestato e disconnesso da ADB."
            report_android_target_avd_state(message)
            return message
        elapsed = time.monotonic() - started
        if not warned and warning_after > 0 and elapsed >= warning_after:
            print(
                f"WARNING [Android/test-suite]: AVD {serial} ancora presente dopo "
                f"{elapsed:.1f}s; wait_time={warning_after:g}s, timeout={timeout:g}s. "
                f"Ultima risposta: {last_response}. Continuo ad attendere; Ctrl+C interrompe.",
                flush=True,
            )
            warned = True
        time.sleep(min(0.5, max(0, deadline - time.monotonic())))


def cleanup_android_target_app(env: dict[str, str], project: dict[str, Any]) -> dict[str, Any] | None:
    """Arresta l'app al termine del target aggregato, lasciando invariato lo stato AVD."""
    serial = env.get("CIAO_GUI_ANDROID_SERIAL", "").strip()
    if not serial:
        return None
    profile = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["ui_e2e"]
    package = profile["app_package"]
    return force_stop_and_verify(
        env.get("ADB", "adb"), serial, package,
        timeout=profile["cleanup_timeout"], warning_after=profile["wait_time"],
        adb_timeout=profile["adb_timeout"],
    )


def terminate_process_tree(process: subprocess.Popen[str], *, force: bool) -> None:
    """Termina il processo e i discendenti creati dal comando della suite."""
    try:
        if os.name == "nt":
            if force:
                taskkill = shutil.which("taskkill")
                if taskkill:
                    subprocess.run(
                        [taskkill, "/PID", str(process.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=5,
                        check=False,
                    )
                else:
                    process.kill()
            else:
                process.terminate()
        else:
            os.killpg(process.pid, signal.SIGKILL if force else signal.SIGTERM)
    except ProcessLookupError:
        pass
    except subprocess.TimeoutExpired:
        process.kill()


def run_streaming_process(
    command: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: float,
) -> subprocess.CompletedProcess[str]:
    """Esegue un figlio acquisendo e mostrando stdout/stderr riga per riga."""
    process = subprocess.Popen(
        command, cwd=cwd, env=env, text=True, encoding="utf-8",
        errors="replace", bufsize=1, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        start_new_session=(os.name != "nt"),
        creationflags=(subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0),
    )
    events: queue.Queue[tuple[str, str | None]] = queue.Queue()
    output: dict[str, list[str]] = {"stdout": [], "stderr": []}

    def forward(stream_name: str, stream: Any) -> None:
        try:
            for line in stream:
                events.put((stream_name, line))
        finally:
            stream.close()
            events.put((stream_name, None))

    readers = [
        threading.Thread(target=forward, args=("stdout", process.stdout), daemon=True),
        threading.Thread(target=forward, args=("stderr", process.stderr), daemon=True),
    ]
    for reader in readers:
        reader.start()

    active_readers = len(readers)
    deadline = time.monotonic() + timeout
    timed_out = False
    try:
        while active_readers:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                terminate_process_tree(process, force=True)
                break
            try:
                stream_name, line = events.get(timeout=min(0.1, remaining))
            except queue.Empty:
                continue
            if line is None:
                active_readers -= 1
                continue
            output[stream_name].append(line)
            destination = sys.stdout if stream_name == "stdout" else sys.stderr
            if VERBOSE or is_warning_output_line(line):
                destination.write(line)
                destination.flush()

        return_code = process.wait()
        drain_deadline = time.monotonic() + 3
        while active_readers:
            remaining = drain_deadline - time.monotonic()
            if remaining <= 0:
                for stream in (process.stdout, process.stderr):
                    if stream and not stream.closed:
                        stream.close()
                break
            try:
                stream_name, line = events.get(timeout=remaining)
            except queue.Empty:
                for stream in (process.stdout, process.stderr):
                    if stream and not stream.closed:
                        stream.close()
                break
            if line is None:
                active_readers -= 1
            else:
                output[stream_name].append(line)
                destination = sys.stdout if stream_name == "stdout" else sys.stderr
                if VERBOSE or is_warning_output_line(line):
                    destination.write(line)
                    destination.flush()
        for reader in readers:
            reader.join()
        stdout, stderr = "".join(output["stdout"]), "".join(output["stderr"])
        if timed_out:
            raise subprocess.TimeoutExpired(command, timeout, output=stdout, stderr=stderr)
        return subprocess.CompletedProcess(command, return_code, stdout, stderr)
    except KeyboardInterrupt:
        if process.poll() is None:
            terminate_process_tree(process, force=False)
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                terminate_process_tree(process, force=True)
                process.wait()
        for reader in readers:
            reader.join(timeout=2)
        raise


def python_unit_test_suites(host: str | None = None) -> tuple[tuple[Path, str], ...]:
    """Restituisce i gruppi unitari pertinenti all'host; esclude i test runtime."""
    if host == "macos":
        suites = (
            ("scripts/configure/google-drive/tests", "test_configure_google_drive_macos.py"),
            ("scripts/lib/tests", "test_*.py"),
            ("scripts/run/tests", "test_run_macos.py"),
            ("scripts/run/tests", "test_run_web_os.py"),
            ("scripts/run/tests", "test_vscode_build_layout.py"),
            ("scripts/setup/tests", "test_*.py"),
            ("scripts/test/tests", "test_chk_pull.py"),
            ("scripts/test/tests", "test_native_logging.py"),
            ("scripts/test/tests", "test_test_suite_output.py"),
            ("scripts/test/tests", "test_native_ui_e2e.py"),
            ("scripts/test/tests", "test_web_e2e.py"),
            ("scripts/test/tests", "test_validate_vscode_tasks.py"),
            ("tools/common", "test_*.py"),
        )
    else:
        suites = (
            ("scripts/android/tests", "test_*.py"),
            ("scripts/build/tests", "test_*.py"),
            ("scripts/configure/google-drive/tests", "test_*.py"),
            ("scripts/lib/tests", "test_*.py"),
            ("scripts/run/tests", "test_*.py"),
            ("scripts/setup/tests", "test_*.py"),
            ("scripts/setup/update-environment/tests", "test_*.py"),
            ("scripts/test/tests", "test_*.py"),
            ("tools/android/app-test-runner", "test_app_test_runner.py"),
            ("tools/android", "test_*.py"),
            ("tools/common", "test_*.py"),
        )
    return tuple((ROOT / relative, pattern) for relative, pattern in suites)


def run_command(
    name: str,
    command: list[str],
    env: dict[str, str],
    results: list[dict[str, Any]],
    *,
    required: bool = True,
    blocked_codes: tuple[int, ...] = (),
) -> None:
    executable = command[0]
    if shutil.which(executable) is None:
        status = "BLOCKED" if required else "SKIP"
        reason = f"comando non disponibile: {executable}"
        print(result_line(name, status, reason))
        results.append({"name": name, "status": status, "command": command, "reason": reason})
        return

    if VERBOSE:
        print(f"\n===== {name} =====")
        print("$ " + subprocess.list2cmdline(command))
    report(name, verbalize=VERBOSE)
    started = time.monotonic()
    child_env = env.copy()
    child_env["PYTHONUNBUFFERED"] = "1"
    try:
        completed = run_streaming_process(command, cwd=ROOT, env=child_env, timeout=TARGET_STEP_TIMEOUT)
        duration = round(time.monotonic() - started, 3)
        LOG_CHUNKS.append(
            f"===== {name} =====\n$ {subprocess.list2cmdline(command)}\n"
            f"--- stdout ---\n{completed.stdout}\n--- stderr ---\n{completed.stderr}\n"
        )
        status = "PASS" if completed.returncode == 0 else ("BLOCKED" if completed.returncode in blocked_codes else "FAIL")
        reason = None if status == "PASS" else (diagnostic_excerpt(completed.stdout, completed.stderr) or f"exit code {completed.returncode}")
        report(f"FINE {name} ({duration}s)", verbalize=VERBOSE, marker=False)
        print(f"[{status}] {name} (exit={completed.returncode})" if VERBOSE else result_line(name, status, reason))
        item = {"name": name, "status": status, "command": command, "exit_code": completed.returncode, "duration_seconds": duration}
        if reason:
            item["reason"] = reason
        if LOG_PATH is not None:
            item["log_file"] = LOG_PATH.relative_to(ROOT).as_posix()
        results.append(item)
    except subprocess.TimeoutExpired as error:
        duration = round(time.monotonic() - started, 3)
        stdout = error.output.decode(errors="replace") if isinstance(error.output, bytes) else (error.output or "")
        stderr = error.stderr.decode(errors="replace") if isinstance(error.stderr, bytes) else (error.stderr or "")
        reason = f"TIMEOUT step dopo {TARGET_STEP_TIMEOUT}s"
        LOG_CHUNKS.append(
            f"===== {name} =====\n$ {subprocess.list2cmdline(command)}\n"
            f"TIMEOUT step dopo {TARGET_STEP_TIMEOUT}s\n--- stdout parziale ---\n{stdout}\n"
            f"--- stderr parziale ---\n{stderr}\n"
        )
        report(f"FINE {name} ({duration}s)", verbalize=VERBOSE, marker=False)
        print(result_line(name, "FAIL", reason))
        item = {"name": name, "status": "FAIL", "command": command, "reason": reason, "duration_seconds": duration}
        if LOG_PATH is not None:
            item["log_file"] = LOG_PATH.relative_to(ROOT).as_posix()
        results.append(item)
    except OSError as error:
        duration = round(time.monotonic() - started, 3)
        LOG_CHUNKS.append(f"===== {name} =====\n$ {subprocess.list2cmdline(command)}\nBLOCKED: {error}\n")
        report(f"FINE {name} ({duration}s)", verbalize=VERBOSE, marker=False)
        print(result_line(name, "BLOCKED", str(error)))
        results.append({"name": name, "status": "BLOCKED", "command": command, "reason": str(error), "duration_seconds": duration})


def load_test_suite_timeouts(project: dict[str, Any]) -> tuple[int, int]:
    """Legge timeout strettamente positivi dalla sezione canonica della suite."""
    execution = project.get("execution")
    if not isinstance(execution, dict):
        raise ProjectConfigError("Sezione execution mancante o non valida.")
    tools_config = execution.get("tools")
    if not isinstance(tools_config, dict):
        raise ProjectConfigError("Sezione execution.tools mancante o non valida.")
    test_config = tools_config.get("test_suite")
    if not isinstance(test_config, dict):
        raise ProjectConfigError("Sezione execution.tools.test_suite mancante o non valida.")
    expected = {"command_timeout", "target_step_timeout"}
    unknown = sorted(set(test_config) - expected)
    missing = sorted(expected - set(test_config))
    if unknown or missing:
        details = []
        if unknown:
            details.append("chiavi non riconosciute: " + ", ".join(unknown))
        if missing:
            details.append("chiavi mancanti: " + ", ".join(missing))
        raise ProjectConfigError("Configurazione test-suite non valida: " + "; ".join(details))
    values: list[int] = []
    for key in ("command_timeout", "target_step_timeout"):
        value = test_config[key]
        if type(value) is not int or value <= 0:
            raise ProjectConfigError(f"{key} deve essere un intero positivo.")
        values.append(value)
    return values[0], values[1]


def android_gradle_executable(
    project: dict[str, Any], root: Path = ROOT, host: str = "linux",
) -> Path:
    """Risolve la release Gradle più recente già predisposta dall'updater."""
    try:
        environment = project["execution"]["environment"]
        platform_config = environment["platform"][host]
        install_directory = platform_config["targets"]["android"]["modules"]["gradle"]["install_directory"]
    except (KeyError, TypeError) as error:
        raise ProjectConfigError(
            f"execution.environment.platform.{host}.targets.android.modules.gradle.install_directory mancante."
        ) from error
    if not isinstance(install_directory, str) or not install_directory.strip():
        raise ProjectConfigError("Gradle install_directory deve essere una stringa non vuota.")
    candidate = Path(install_directory).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise ProjectConfigError("Gradle install_directory deve rimanere nella repository.") from error
    def version_key(value: str) -> tuple[int, ...] | None:
        match = re.fullmatch(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?", value)
        return tuple(int(part or 0) for part in match.groups()) if match else None
    installed = []
    for directory in resolved.glob("gradle-*"):
        version = directory.name.removeprefix("gradle-")
        parsed = version_key(version)
        binary = directory / "bin" / ("gradle.bat" if os.name == "nt" else "gradle")
        if parsed is not None and binary.is_file():
            installed.append((parsed, binary))
    if not installed:
        raise ProjectConfigError(f"Nessuna distribuzione Gradle installata in {resolved}; eseguire UPDATE.")
    return max(installed, key=lambda item: item[0])[1]

def build_layout_host_id(host: str) -> str:
    try:
        return {"linux": "host.linux", "windows": "host.windows", "macos": "host.macos"}[host]
    except KeyError as error:
        raise ProjectConfigError(f"Host senza build layout: {host}") from error


def native_target_id(host: str) -> str:
    try:
        return {
            "linux": "target.native-linux-desktop",
            "windows": "target.native-windows-desktop",
            "macos": "target.native-macos-desktop",
        }[host]
    except KeyError as error:
        raise ProjectConfigError(f"Target Native non definito per host {host}") from error


def resolve_test_report_directory(project: dict[str, Any], root: Path, host: str) -> Path:
    return resolve_build_layout_path(
        root, project, build_layout_host_id(host), native_target_id(host), "test-reports",
    )


def web_e2e_python_executable(
    project: dict[str, Any], root: Path, host: str,
) -> Path:
    """Risolve l'interprete Playwright isolato o quello previsto dall'host."""
    try:
        modules = project["execution"]["environment"]["platform"][host]["targets"]["web"]["modules"]
        playwright = modules["python"]["playwright"] if host == "linux" else modules["playwright"]
    except (KeyError, TypeError) as error:
        raise ProjectConfigError(f"Configurazione Playwright mancante per {host}.") from error

    if host == "windows":
        if playwright.get("enabled") is not True:
            raise ProjectConfigError("Playwright non è abilitato su Windows.")
        return Path(sys.executable)

    if host == "linux":
        enabled = isinstance(playwright.get("enabled_on"), list) and "linux" in playwright["enabled_on"]
        if not enabled:
            raise ProjectConfigError("Playwright non è abilitato su Linux.")
    elif host == "macos":
        if playwright.get("enabled") is not True:
            raise ProjectConfigError("Playwright non è abilitato su macOS.")
    else:
        raise ProjectConfigError(f"Playwright E2E non abilitato su {host}.")

    virtualenv = playwright.get("virtualenv")
    if not isinstance(virtualenv, str) or not virtualenv.strip():
        raise ProjectConfigError(f"Percorso virtualenv Playwright {host} mancante.")
    candidate = Path(virtualenv).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise ProjectConfigError("Virtualenv Playwright deve rimanere nella repository.") from error
    return resolved / "bin" / "python"


def web_e2e_command(python_executable: str, config_path: str | None = None) -> list[str]:
    """Invoca il browser E2E con interprete e project.json selezionati."""
    command = [python_executable, str(ROOT / "scripts" / "test" / "test-web-e2e.py")]
    if config_path:
        command.extend(["-c", config_path])
    return command


def main() -> int:
    parser = argparse.ArgumentParser(description="Esegue la suite Ciao-GUI per passaggi.")
    parser.add_argument(
        "--step",
        choices=("manifest", "format", "core-tests", "cloud-native-tests", "cloud-web-tests", "native-tests", "native-check", "web-tests", "wasm", "shell", "web-e2e", "native-logging", "native-storage", "android-cloud-auth", "android-auth-bridge", "android-smoke", "android-ui-probe", "native-ui-e2e", "android-ui-e2e", "android-suite-prepare", "android-app-process-tests", "android-build-tests", "android-avd-selection-tests", "android-emulator-lifecycle-tests", "android-app-test-runner-tests", "android-run-android-os-tests", "android-suite-settings", "setup-environment", "test-runner", "python-unit-tests", "all"),
        default=None,
        help="Esegue un singolo controllo; non compatibile con --target.",
    )
    parser.add_argument(
        "--target",
        choices=("linux-desktop", "web", "android", "android-tools", "windows-desktop", "macos-desktop", "python-unit-tests"),
        help="Esegue in sequenza tutti i controlli assegnati al target selezionato.",
    )
    add_config_argument(parser)
    parser.add_argument("--verbose", action="store_true", help="mostra output completo e diagnostica dettagliata; senza il flag stampa solo PASS/FAIL/BLOCKED")
    parser.add_argument("--avd-name", metavar="NOME", help="AVD da utilizzare; se omesso viene richiesta una scelta interattiva")
    args = parser.parse_args()
    global VERBOSE, LOG_CHUNKS, LOG_PATH, COMMAND_TIMEOUT, TARGET_STEP_TIMEOUT
    VERBOSE = args.verbose
    LOG_CHUNKS = []
    try:
        project = load_project_config(ROOT, args.config_path)
        COMMAND_TIMEOUT, TARGET_STEP_TIMEOUT = load_test_suite_timeouts(project)
    except (ProjectConfigError, KeyError, TypeError, ValueError) as error:
        parser.error(f"Configurazione test-suite non valida: {error}")
    if args.target and args.step:
        parser.error("--target e --step non possono essere usati insieme")

    os.chdir(ROOT)
    base_env = os.environ.copy()
    android_profiles = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]
    base_env["CIAO_GUI_ANDROID_WAIT_TIME"] = str(android_profiles["ui_e2e"]["wait_time"])
    base_env["CIAO_GUI_ANDROID_ADB_TIMEOUT"] = str(android_profiles["ui_e2e"]["adb_timeout"])
    host = host_name()
    target_steps = {
        "linux-desktop": ("manifest", "format", "test-runner", "setup-environment", "native-tests", "native-check", "native-logging", "native-storage", "native-ui-e2e"),
        "web": ("test-runner", "web-tests", "wasm", "web-e2e"),
        "android": ("test-runner", "android-cloud-auth", "android-auth-bridge", "android-ui-e2e", "android-smoke", "android-ui-probe"),
        "android-tools": ("android-suite-prepare", "android-app-process-tests", "android-build-tests", "android-avd-selection-tests", "android-emulator-lifecycle-tests", "android-app-test-runner-tests", "android-run-android-os-tests", "android-suite-settings"),
        "windows-desktop": ("manifest", "format", "test-runner", "native-tests", "native-check", "native-ui-e2e", "web-e2e"),
        "macos-desktop": ("manifest", "format", "test-runner", "native-tests", "native-check", "native-ui-e2e", "web-e2e", "shell"),
        "python-unit-tests": ("python-unit-tests",),
    }
    if args.target:
        required_host = {
            "linux-desktop": "linux",
            "android": "linux",
            "android-tools": "linux",
            "windows-desktop": "windows",
            "macos-desktop": "macos",
        }.get(args.target)
        if required_host and host != required_host:
            if args.target in ("android", "android-tools"):
                try:
                    report_dir = resolve_test_report_directory(project, ROOT, host)
                except ProjectConfigError as error:
                    parser.error(f"Directory report non valida per host {host}: {error}")
                return emit_skipped_target(args.target, host, required_host, report_dir)
            parser.error(f"il target {args.target} richiede host {required_host}; host rilevato: {host}")
        selected_steps = target_steps[args.target]
        if args.target == "web" and host != "linux":
            selected_steps = ("test-runner", "web-tests", "wasm")
        try:
            report_dir = resolve_test_report_directory(project, ROOT, host)
        except ProjectConfigError as error:
            parser.error(f"Directory report non valida per host {host}: {error}")
        report_dir.mkdir(parents=True, exist_ok=True)
        aggregate_results = []
        aggregate_log_chunks: list[str] = []
        android_initial_serial: str | None = None
        android_initial_state_known = True
        android_profile_name: str | None = None
        if args.target in ("android", "android-tools"):
            try:
                android_profile_name = choose_avd(
                    resolve_emulator_path(), selected=args.avd_name,
                )
                android_initial_serial = capture_android_target_avd_state(
                    base_env.get("ADB", "adb"), resolve_emulator_path(),
                    avd_name=android_profile_name,
                )
                print(f"AVD selezionato per il target {args.target}: {android_profile_name}")
            except AvdSelectionError as error:
                android_initial_state_known = False
                selected_steps = ()
                aggregate_results.append({
                    "name": "Selezione AVD e rilevamento stato iniziale",
                    "status": "BLOCKED",
                    "reason": str(error),
                })
        command_deadline = time.monotonic() + COMMAND_TIMEOUT
        for step in selected_steps:
            step_report = report_dir / f"test-suite-{step}.json"
            if step_report.exists():
                step_report.unlink()
            step_result_start = len(aggregate_results)
            step_started = time.monotonic()
            child_command = [sys.executable, str(Path(__file__).resolve()), "--step", step]
            if args.config_path:
                child_command.extend(["-c", str(args.config_path)])
            if args.target in ("android", "android-tools") and android_profile_name and step in (
                "android-ui-e2e", "android-suite-prepare", "android-suite-settings",
            ):
                child_command.extend(["--avd-name", android_profile_name])
            if VERBOSE:
                child_command.append("--verbose")
            remaining_command_time = command_deadline - time.monotonic()
            if remaining_command_time <= 0:
                aggregate_results.append({"name": step, "status": "FAIL", "reason": f"TIMEOUT comando complessivo dopo {COMMAND_TIMEOUT}s"})
                aggregate_log_chunks.append(f"===== {step} =====\nTIMEOUT comando complessivo dopo {COMMAND_TIMEOUT}s\n")
                continue
            step_timeout = min(TARGET_STEP_TIMEOUT + 10, remaining_command_time)
            command_budget_limited_step = remaining_command_time <= TARGET_STEP_TIMEOUT + 10
            report(f"TARGET {args.target}: {step}", verbalize=VERBOSE)
            step_timed_out = False
            step_interrupted = False
            try:
                child_env = base_env.copy()
                child_env["PYTHONUNBUFFERED"] = "1"
                if args.target == "android" and step == "android-ui-e2e":
                    # Il runner deve lasciare vivo l'AVD fino al termine di smoke e probe.
                    child_env["CIAO_GUI_ANDROID_AGGREGATE"] = "1"
                completed = run_streaming_process(child_command, cwd=ROOT, env=child_env, timeout=step_timeout)
            except subprocess.TimeoutExpired as error:
                step_timed_out = True
                partial_stdout = error.output.decode(errors="replace") if isinstance(error.output, bytes) else (error.output or "")
                partial_stderr = error.stderr.decode(errors="replace") if isinstance(error.stderr, bytes) else (error.stderr or "")
                completed = subprocess.CompletedProcess(child_command, 124, partial_stdout, partial_stderr)
            except KeyboardInterrupt:
                step_interrupted = True
                completed = subprocess.CompletedProcess(
                    child_command, 130, "", "Esecuzione interrotta dall'utente.",
                )
            aggregate_log_chunks.append(
                f"===== {step} =====\n--- stdout ---\n{completed.stdout}\n"
                f"--- stderr ---\n{completed.stderr}\n"
                + (f"TIMEOUT step dopo {int(step_timeout)}s\n" if step_timed_out else "")
            )
            if args.target == "android" and step == "android-ui-e2e" and completed.returncode == 0:
                # Aggiornare l'ambiente condiviso dal coordinatore: ogni step figlio
                # successivo riceve una nuova copia di base_env.
                try:
                    selected_serial = propagate_android_serial(
                        base_env,
                        base_env.get("ADB", "adb"),
                        resolve_emulator_path(),
                        android_profile_name or "",
                    )
                    if VERBOSE:
                        print(f"AVD per gli step Android successivi: {selected_serial}")
                except AvdSelectionError as error:
                    aggregate_results.append({
                        "name": "Selezione AVD per smoke/probe",
                        "status": "FAIL",
                        "reason": str(error),
                    })
            if args.target == "android-tools" and step == "android-suite-prepare" and completed.returncode == 0:
                try:
                    active_avds = running_avds(base_env.get("ADB", "adb"), resolve_emulator_path())
                    selected_serial = active_avds.get(android_profile_name or "")
                    if not selected_serial:
                        raise AvdSelectionError(
                            f"AVD della suite {android_profile_name!r} non risulta attivo e pronto dopo la preparazione."
                        )
                    base_env["CIAO_GUI_ANDROID_SERIAL"] = selected_serial
                    if VERBOSE:
                        print(f"AVD selezionato per i sette test Android: {selected_serial}")
                except (AvdSelectionError, OSError, subprocess.TimeoutExpired) as error:
                    aggregate_results.append({
                        "name": "Selezione AVD per suite sette test Android",
                        "status": "FAIL",
                        "reason": str(error),
                    })
            if step_timed_out:
                timeout_reason = (f"TIMEOUT comando complessivo dopo {COMMAND_TIMEOUT}s" if command_budget_limited_step else f"TIMEOUT step dopo {TARGET_STEP_TIMEOUT}s")
                aggregate_results.append({"name": step, "status": "FAIL", "reason": timeout_reason})
            elif step_report.is_file():
                try:
                    step_data = json.loads(step_report.read_text(encoding="utf-8"))
                    aggregate_results.extend(step_data.get("results", []))
                except (OSError, json.JSONDecodeError):
                    aggregate_results.append({"name": step, "status": "BLOCKED", "reason": "report step non leggibile: " + (diagnostic_excerpt(completed.stdout, completed.stderr) or "contenuto JSON non valido")})
            else:
                aggregate_results.append({"name": step, "status": "BLOCKED", "reason": diagnostic_excerpt(completed.stdout, completed.stderr) or f"report step non generato (exit code {completed.returncode})"})
            step_results = aggregate_results[step_result_start:]
            if completed.returncode != 0 and not any(item.get("status") in ("FAIL", "BLOCKED") for item in step_results):
                aggregate_results.append({"name": step, "status": "FAIL", "reason": f"exit code {completed.returncode}"})
            elapsed = time.monotonic() - step_started
            report(
                f"FINE TARGET {args.target}: {step} ({elapsed:.1f}s)",
                verbalize=VERBOSE,
                marker=False,
            )
            if args.target == "android-tools" and step == "android-suite-prepare" and completed.returncode != 0:
                for pending_step in selected_steps[selected_steps.index(step) + 1:]:
                    aggregate_results.append({
                        "name": pending_step,
                        "status": "BLOCKED",
                        "reason": "Suite interrotta: preparazione AVD non riuscita.",
                    })
                break
            if args.target == "android-tools" and step_interrupted:
                for pending_step in selected_steps[selected_steps.index(step) + 1:]:
                    aggregate_results.append({
                        "name": pending_step,
                        "status": "SKIP",
                        "reason": "Suite interrotta dall'utente.",
                    })
                break

        if args.target in ("android", "android-tools"):
            try:
                if args.target == "android":
                    app_cleanup = cleanup_android_target_app(base_env, project)
                else:
                    settings_profile = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"]["android_suite_settings"]
                    serial = base_env.get("CIAO_GUI_ANDROID_SERIAL", "").strip()
                    if not serial:
                        active_avds = running_avds(base_env.get("ADB", "adb"), resolve_emulator_path())
                        serial = active_avds.get(android_profile_name or "", "")
                    app_cleanup = (
                        force_stop_and_verify(
                            base_env.get("ADB", "adb"), serial, settings_profile["app_package"],
                            timeout=settings_profile["cleanup_timeout"],
                            warning_after=settings_profile["wait_time"],
                            adb_timeout=settings_profile["adb_timeout"],
                        )
                        if serial else None
                    )
                if app_cleanup is not None:
                    aggregate_results.append({
                        "name": "Cleanup finale app Android - processo arrestato e verificato",
                        "status": "PASS",
                    })
            except (AndroidAppProcessError, AvdSelectionError, OSError, subprocess.TimeoutExpired) as error:
                aggregate_results.append({
                    "name": "Cleanup finale app Android",
                    "status": "FAIL",
                    "reason": str(error),
                })

            if not android_initial_state_known:
                aggregate_results.append({
                    "name": "Ripristino stato iniziale AVD",
                    "status": "BLOCKED",
                    "reason": "Stato iniziale non determinabile; nessuno shutdown automatico eseguito.",
                })
            else:
                try:
                    cleanup_profile_name = "ui_e2e" if args.target == "android" else "android_suite_settings"
                    cleanup_profile = project["execution"]["tools"]["android"]["app_test_runner"]["profiles"][cleanup_profile_name]
                    cleanup_message = finalize_android_target_avd(
                        base_env.get("ADB", "adb"),
                        resolve_emulator_path(),
                        avd_name=android_profile_name,
                        initial_serial=android_initial_serial,
                        selected_serial=base_env.get("CIAO_GUI_ANDROID_SERIAL") or None,
                        timeout=cleanup_profile["cleanup_timeout"],
                        warning_after=cleanup_profile["wait_time"],
                        adb_timeout=cleanup_profile["adb_timeout"],
                    )
                    aggregate_results.append({
                        "name": "Ripristino stato iniziale AVD - " + cleanup_message,
                        "status": "PASS",
                    })
                except (AvdSelectionError, OSError, subprocess.TimeoutExpired) as error:
                    aggregate_results.append({
                        "name": "Ripristino stato iniziale AVD",
                        "status": "FAIL",
                        "reason": str(error),
                    })

        counts = {status: sum(1 for item in aggregate_results if item.get("status") == status) for status in ("PASS", "FAIL", "BLOCKED", "SKIP")}
        aggregate = {
            "project": "Ciao-GUI",
            "host": host,
            "target": args.target,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "steps": list(selected_steps),
            "results": aggregate_results,
            "summary": counts,
        }
        aggregate_path = report_dir / f"test-suite-target-{args.target}.json"
        aggregate_path.write_text(json.dumps(aggregate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        aggregate_log_path = aggregate_path.with_suffix(".log")
        aggregate_log_path.write_text("\n".join(aggregate_log_chunks), encoding="utf-8")
        emit_summary(
            counts, aggregate_results,
            report_path=aggregate_path,
            log_path=aggregate_log_path,
            heading="RIEPILOGO TARGET",
        )
        return 1 if counts["FAIL"] or counts["BLOCKED"] else 0

    if args.step is None:
        args.step = "all"
    try:
        host_id = build_layout_host_id(host)
        native_target = resolve_build_layout_path(
            ROOT, project, host_id, native_target_id(host), "native/cargo",
        )
        web_target = resolve_build_layout_path(
            ROOT, project, host_id, "target.web-browser", "web/cargo",
        )
        report_dir = resolve_test_report_directory(project, ROOT, host)
    except ProjectConfigError as error:
        parser.error(f"Layout build/report non valido per host {host}: {error}")
    report_dir.mkdir(parents=True, exist_ok=True)
    LOG_PATH = report_dir / f"test-suite-{args.step}.log"
    if LOG_PATH.exists():
        LOG_PATH.unlink()
    native_target.mkdir(parents=True, exist_ok=True)
    web_target.mkdir(parents=True, exist_ok=True)

    base_env["CARGO_TERM_COLOR"] = "never"
    results: list[dict[str, Any]] = []

    if args.step == "python-unit-tests":
        for test_directory, pattern in python_unit_test_suites(host_name()):
            relative_directory = test_directory.relative_to(ROOT).as_posix()
            run_command(
                f"Test unitari Python: {relative_directory} ({pattern})",
                [
                    sys.executable, "-m", "unittest", "discover",
                    "-s", str(test_directory), "-p", pattern, "-v",
                ],
                base_env,
                results,
            )

    if args.step == "android-suite-prepare":
        run_command(
            "Avvio AVD per la suite Android (senza spegnerlo)",
            app_test_runner_command("android_suite_prepare", config_path=args.config_path, avd_name=args.avd_name),
            base_env,
            results,
        )

    android_file_tests = {
        "android-app-process-tests": ROOT / "tools" / "android" / "test_android_app_process.py",
        "android-build-tests": ROOT / "tools" / "android" / "test_android_build.py",
        "android-avd-selection-tests": ROOT / "tools" / "android" / "test_avd_selection.py",
        "android-emulator-lifecycle-tests": ROOT / "tools" / "android" / "test_emulator_lifecycle.py",
        "android-app-test-runner-tests": ROOT / "tools" / "android" / "app-test-runner" / "test_app_test_runner.py",
        "android-run-android-os-tests": ROOT / "scripts" / "run" / "tests" / "test_run_android_os.py",
    }
    if args.step in android_file_tests:
        test_file = android_file_tests[args.step]
        run_command(
            f"Test Android: {test_file.relative_to(ROOT).as_posix()}",
            [sys.executable, "-m", "unittest", "discover", "-s", str(test_file.parent), "-p", test_file.name, "-v"],
            base_env,
            results,
        )

    if args.step == "android-suite-settings":
        run_command(
            "Test d'integrazione Android Settings (ultimo test della suite)",
            app_test_runner_command("android_suite_settings", config_path=args.config_path, avd_name=args.avd_name),
            base_env,
            results,
        )

    if args.step in ("all", "test-runner"):
        run_command(
            "Validazione configurazione task e workspace VS Code",
            [sys.executable, str(ROOT / "scripts" / "test" / "validate-vscode-tasks.py")],
            base_env,
            results,
        )
        run_command(
            "Test automatici del runner e della messaggistica",
            [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "scripts" / "test" / "tests"), "-p", "test_test_suite_output.py"],
            base_env,
            results,
        )
        run_command(
            "Test default branch dell'utility check-pull",
            [sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "scripts" / "test" / "tests"), "-p", "test_chk_pull.py"],
            base_env,
            results,
        )

    if args.step in ("all", "setup-environment"):
        run_command(
            "Test unitari update-environment Linux",
            [
                sys.executable, "-m", "unittest", "discover",
                "-s", str(ROOT / "scripts" / "setup" / "update-environment" / "tests"),
                "-p", "test_update_environment.py", "-v",
            ],
            base_env,
            results,
        )

    if args.step in ("all", "manifest"):
        run_command(
            "Manifest Cargo",
            ["cargo", "metadata", "--locked", "--no-deps", "--format-version", "1"],
            base_env,
            results,
        )

    if args.step in ("all", "format"):
        run_command(
            "Formattazione Rust",
            ["cargo", "fmt", "--all", "--", "--check"],
            base_env,
            results,
        )

    native_env = base_env.copy()
    native_env["CARGO_TARGET_DIR"] = str(native_target)
    if args.step == "core-tests":
        run_command("Test Rust ciao-core", ["cargo", "test", "--locked", "-p", "ciao-core"], native_env, results)

    if args.step == "cloud-native-tests":
        run_command("Test Cloud Native", ["cargo", "test", "--locked", "-p", "ciao-gui-native"], native_env, results)

    if args.step in ("all", "native-tests"):
        run_command(
            "Test Rust Native e crate condivisi",
            [
                "cargo", "test", "--locked",
                "-p", "ciao-core",
                "-p", "ciao-i18n",
                "-p", "ciao-gui-native",
            ],
            native_env,
            results,
        )

    if args.step in ("all", "native-check"):
        run_command(
            "Controllo compilazione Native Linux",
            ["cargo", "check", "--locked", "-p", "ciao-gui-native"],
            native_env,
            results,
        )

    web_env = base_env.copy()
    web_env["CARGO_TARGET_DIR"] = str(web_target)
    if args.step == "cloud-web-tests":
        run_command("Test Cloud Web", ["cargo", "test", "--locked", "-p", "ciao-gui-web-server"], web_env, results)

    if args.step in ("all", "web-tests"):
        run_command(
            "Test Rust backend Web",
            ["cargo", "test", "--locked", "-p", "ciao-gui-web-server"],
            web_env,
            results,
        )

    if args.step in ("all", "wasm"):
        target_check = subprocess.run(
            ["rustup", "target", "list", "--installed"],
            cwd=ROOT,
            env=base_env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        ) if shutil.which("rustup") else None

        if target_check is None or target_check.returncode != 0:
            results.append(
                {
                    "name": "Target WebAssembly installato",
                    "status": "BLOCKED",
                    "reason": "rustup non disponibile o controllo target fallito",
                }
            )
            print("[BLOCKED] Target WebAssembly: impossibile verificare rustup.")
        elif "wasm32-unknown-unknown" not in target_check.stdout.split():
            results.append(
                {
                    "name": "Target WebAssembly installato",
                    "status": "BLOCKED",
                    "reason": "installare wasm32-unknown-unknown con rustup",
                }
            )
            print("[BLOCKED] Target WebAssembly: wasm32-unknown-unknown non installato.")
        else:
            run_command(
                "Controllo compilazione WebAssembly",
                [
                    "cargo", "check", "--locked",
                    "--target", "wasm32-unknown-unknown",
                    "-p", "ciao-gui-web",
                ],
                web_env,
                results,
            )

    if args.step == "web-e2e":
        if host not in ("linux", "windows", "macos"):
            results.append(
                {"name": "Web browser E2E", "status": "BLOCKED", "reason": "step supportato su Linux, Windows e macOS"}
            )
            print("[BLOCKED] Web browser E2E: step supportato su Linux, Windows e macOS.")
        elif shutil.which("trunk") is None:
            results.append(
                {"name": "Web browser E2E", "status": "BLOCKED", "reason": "Trunk non disponibile nel PATH"}
            )
            print("[BLOCKED] Trunk non disponibile nel PATH.")
        else:
            try:
                venv_python = web_e2e_python_executable(project, ROOT, host)
                if not venv_python.is_file():
                    raise ProjectConfigError(
                        f"Interprete Playwright non predisposto nel percorso configurato: {venv_python}"
                    )
                python_executable = str(venv_python)
                probe = subprocess.run(
                    [python_executable, "-c", "from playwright.sync_api import sync_playwright; p=sync_playwright().start(); print(p.chromium.executable_path); p.stop()"],
                    cwd=ROOT, text=True, capture_output=True, check=False,
                )
                if probe.returncode != 0:
                    results.append(
                        {"name": "Web browser E2E", "status": "BLOCKED", "reason": "Playwright non installato: eseguire la task 30 di aggiornamento ambiente"}
                    )
                    print("[BLOCKED] Playwright non predisposto: eseguire la task 30 di aggiornamento ambiente.")
                elif not probe.stdout.strip() or not Path(probe.stdout.strip().splitlines()[-1]).is_file():
                    results.append(
                        {"name": "Web browser E2E", "status": "BLOCKED", "reason": "Chromium Playwright non installato: eseguire la task 30 di aggiornamento ambiente"}
                    )
                    print("[BLOCKED] Chromium Playwright non predisposto: eseguire la task 30 di aggiornamento ambiente.")
                else:
                    run_command(
                        "Test browser Web Playwright",
                        web_e2e_command(python_executable, args.config_path),
                        base_env,
                        results,
                    )
            except Exception as error:
                results.append(
                    {"name": "Web browser E2E", "status": "BLOCKED", "reason": str(error)}
                )
                print(f"[BLOCKED] Impossibile inizializzare Playwright: {error}")

    if args.step == "native-logging":
        if host != "linux":
            results.append(
                {"name": "Logging Native Linux", "status": "BLOCKED", "reason": "step supportato solo su Linux"}
            )
            print("[BLOCKED] Logging Native: step supportato solo su Linux.")
        else:
            run_command(
                "Test logging Native Linux",
                [sys.executable, str(ROOT / "scripts" / "test" / "test-native-logging.py")],
                native_env,
                results,
            )

    if args.step == "native-storage":
        if host != "linux":
            results.append(
                {"name": "Storage To Do Native Linux", "status": "BLOCKED", "reason": "step supportato solo su Linux"}
            )
            print("[BLOCKED] Storage Native: step supportato solo su Linux.")
        else:
            run_command(
                "Test storage To Do Native Linux",
                ["cargo", "test", "--locked", "-p", "ciao-gui-native", "todo::storage::tests"],
                native_env,
                results,
            )

    if args.step == "android-cloud-auth":
        # Esegue su host Linux i test deterministici della logica Android 401:
        # invalidazione, rinnovo, retry singolo e mancato retry per altri errori.
        run_command(
            "Test Google Drive Android: rinnovo token dopo HTTP 401",
            [
                "cargo", "test", "--locked",
                "-p", "ciao-gui-native",
                "cloud::tests::android",
            ],
            native_env,
            results,
        )

    if args.step == "android-auth-bridge":
        # Test JVM del gateway Google: proxy locale, nessun account o accesso di rete.
        if host != "linux":
            results.append({"name": "Test JVM bridge Google Authorization", "status": "BLOCKED", "reason": "step supportato su Linux"})
            print("[BLOCKED] Test JVM bridge Google: step supportato su Linux.")
        else:
            try:
                gradle = android_gradle_executable(project, ROOT, host)
                gradle_user_home = resolve_build_layout_path(
                    ROOT, project, "host.linux", "target.native-android",
                    "android/cache/gradle/user-home",
                )
                gradle_build_dir = resolve_build_layout_path(
                    ROOT, project, "host.linux", "target.native-android",
                    "android/gradle/build",
                )
                gradle_project_cache = resolve_build_layout_path(
                    ROOT, project, "host.linux", "target.native-android",
                    "android/cache/gradle/project-cache",
                )
            except ProjectConfigError as error:
                results.append({"name": "Test JVM bridge Google Authorization", "status": "BLOCKED", "reason": str(error)})
                print(f"[BLOCKED] Configurazione Gradle/build non valida: {error}")
            else:
                if not gradle.is_file():
                    reason = f"Gradle stabile non predisposto: eseguire prima la task UPDATE Android ({gradle})"
                    results.append({"name": "Test JVM bridge Google Authorization", "status": "BLOCKED", "reason": reason})
                    print(f"[BLOCKED] {reason}.")
                else:
                    android_test_env = base_env.copy()
                    android_test_env["GRADLE_USER_HOME"] = str(gradle_user_home)
                    android_test_env["CIAO_GUI_ANDROID_GRADLE_BUILD_DIR"] = str(gradle_build_dir)
                    run_command(
                        "Test JVM Google Authorization gateway (proxy Play Services)",
                        [
                            str(gradle), "--no-daemon", "--console=plain",
                            "--project-cache-dir", str(gradle_project_cache),
                            "-p", str(ROOT / "sources" / "apps" / "native" / "android"),
                            ":app:testDebugUnitTest",
                        ],
                        android_test_env,
                        results,
                    )

    if args.step == "android-smoke":
        if host != "linux":
            results.append(
                {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": "step supportato solo su Linux"}
            )
            print("[BLOCKED] Smoke test Android: step supportato solo su Linux.")
        elif shutil.which(base_env.get("ADB", "adb")) is None:
            results.append(
                {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": "adb non disponibile nel PATH"}
            )
            print("[BLOCKED] Smoke test Android: adb non disponibile.")
        else:
            try:
                selected_device = choose_running_avd(
                    base_env.get("ADB", "adb"), resolve_emulator_path(),
                    requested_serial=(
                        base_env.get("CIAO_GUI_ANDROID_SERIAL", "").strip() or None
                    ) if not args.avd_name else None,
                    requested_avd_name=args.avd_name,
                )
            except AvdSelectionError as error:
                results.append({"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": str(error)})
                print(f"[BLOCKED] Smoke test Android: {error}")
            else:
                android_env = base_env.copy()
                android_env["CIAO_GUI_ANDROID_SERIAL"] = selected_device
                run_command(
                    f"Smoke test Android ({selected_device})",
                    [sys.executable, str(ROOT / "scripts" / "test" / "test-android-smoke.py")],
                    android_env,
                    results,
                )


    if args.step == "native-ui-e2e":
        if host not in ("linux", "windows", "macos"):
            results.append({"name": "UI E2E Native Desktop", "status": "BLOCKED", "reason": "step supportato su Linux, Windows e macOS"})
            print("[BLOCKED] UI E2E Native Desktop: step supportato su Linux, Windows e macOS.")
        else:
            run_command(
                "UI E2E Native Desktop Slint",
                native_ui_e2e_command("desktop", config_path=args.config_path),
                base_env,
                results,
                blocked_codes=(2,),
            )

    if args.step == "android-ui-e2e":
        if host != "linux":
            results.append({"name": "UI E2E Android AVD", "status": "BLOCKED", "reason": "step supportato su Linux"})
            print("[BLOCKED] UI E2E Android: step supportato su Linux.")
        elif base_env.get("CIAO_GUI_ANDROID_RUNNER_ACTIVE") != "1":
            # Entry point pubblico: il runner prepara toolchain runtime, avvia l'AVD,
            # compila/installa l'APK e gestisce cleanup e report.
            run_command(
                "Orchestrazione completa UI E2E Android (AVD automatico)",
                app_test_runner_command("ui_e2e", config_path=args.config_path, avd_name=args.avd_name),
                base_env,
                results,
            )
        else:
            # Chiamata interna del runner: esegue soltanto i test, senza ricorsione.
            run_command(
                "Test unitari restart UI E2E Android",
                [
                    sys.executable, "-m", "unittest", "discover",
                    "-s", str(ROOT / "scripts" / "test" / "tests"),
                    "-p", "test_native_ui_e2e.py", "-v",
                ],
                base_env,
                results,
            )
            if results[-1]["status"] == "PASS":
                run_command(
                    "UI E2E Android AVD Slint",
                    native_ui_e2e_command("android", config_path=args.config_path),
                    base_env,
                    results,
                    blocked_codes=(2,),
                )

    if args.step == "android-ui-probe":
        if host != "linux":
            results.append(
                {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": "step supportato solo su Linux"}
            )
            print("[BLOCKED] Probe UI Android: step supportato solo su Linux.")
        elif shutil.which(base_env.get("ADB", "adb")) is None:
            results.append(
                {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": "adb non disponibile nel PATH"}
            )
            print("[BLOCKED] Probe UI Android: adb non disponibile.")
        else:
            try:
                selected_device = choose_running_avd(
                    base_env.get("ADB", "adb"), resolve_emulator_path(),
                    requested_serial=(
                        base_env.get("CIAO_GUI_ANDROID_SERIAL", "").strip() or None
                    ) if not args.avd_name else None,
                    requested_avd_name=args.avd_name,
                )
            except AvdSelectionError as error:
                results.append({"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": str(error)})
                print(f"[BLOCKED] Probe UI Android: {error}")
            else:
                android_env = base_env.copy()
                android_env["CIAO_GUI_ANDROID_SERIAL"] = selected_device
                run_command(
                    f"Probe UI Android ({selected_device})",
                    [sys.executable, str(ROOT / "scripts" / "test" / "test-android-ui-probe.py")],
                    android_env,
                    results,
                )

    if args.step == "shell":
        if host != "macos":
            results.append({
                "name": "Sintassi shell macOS/iOS",
                "status": "SKIP",
                "reason": "gli script Bash rimanenti sono specifici macOS/iOS e non vengono testati su Linux/Windows",
            })
            print("[SKIP] Sintassi shell macOS/iOS: test riservato a macOS.")
        else:
            bash = shutil.which("bash")
            shell_files = sorted(
                path for path in (ROOT / "scripts").rglob("*.sh")
                if not path.name.startswith("._")
            )
            shell_files += sorted(
                path for path in (ROOT / "sources" / "apps" / "native" / "ios").glob("*.bash")
                if not path.name.startswith("._")
            )
            if bash:
                for path in shell_files:
                    run_command(
                        f"Sintassi shell: {path.relative_to(ROOT).as_posix()}",
                        [bash, "-n", str(path)],
                        base_env,
                        results,
                    )
            else:
                results.append({
                    "name": "Sintassi script Bash",
                    "status": "SKIP",
                    "reason": "Bash non installato su macOS",
                })
                print("[SKIP] Sintassi script Bash: Bash non disponibile.")

    counts = {
        status: sum(1 for item in results if item["status"] == status)
        for status in ("PASS", "FAIL", "BLOCKED", "SKIP")
    }
    report_payload = {
        "project": "Ciao-GUI",
        "host": host,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "root": str(ROOT),
        "step": args.step,
        "results": results,
        "summary": counts,
    }
    report_path = report_dir / f"test-suite-{args.step}.json"
    report_path.write_text(json.dumps(report_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if LOG_CHUNKS:
        LOG_PATH.write_text("\n".join(LOG_CHUNKS), encoding="utf-8")

    emit_summary(
        counts, results,
        report_path=report_path,
        log_path=LOG_PATH or report_path.with_suffix(".log"),
    )

    return 1 if counts["FAIL"] or counts["BLOCKED"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
