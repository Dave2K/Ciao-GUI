#!/usr/bin/env python3
"""Esegue la baseline automatizzata Ciao-GUI senza dipendenze Python esterne."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]


def host_name() -> str:
    system = platform.system().lower()
    return {"linux": "linux", "windows": "windows", "darwin": "macos"}.get(
        system, system
    )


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
        print(f"[{status}] {name}: comando non disponibile: {executable}")
        results.append(
            {"name": name, "status": status, "command": command, "reason": "missing executable"}
        )
        return

    print(f"\n===== {name} =====")
    print("$ " + subprocess.list2cmdline(command))
    started = time.monotonic()
    try:
        completed = subprocess.run(
            command,
            cwd=ROOT,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        duration = round(time.monotonic() - started, 3)
        if completed.stdout:
            print(completed.stdout, end="" if completed.stdout.endswith("\n") else "\n")
        if completed.stderr:
            print(completed.stderr, end="" if completed.stderr.endswith("\n") else "\n", file=sys.stderr)
        status = "PASS" if completed.returncode == 0 else ("BLOCKED" if completed.returncode in blocked_codes else "FAIL")
        print(f"[{status}] {name} ({duration}s, exit={completed.returncode})")
        results.append(
            {
                "name": name,
                "status": status,
                "command": command,
                "exit_code": completed.returncode,
                "duration_seconds": duration,
            }
        )
    except OSError as error:
        duration = round(time.monotonic() - started, 3)
        print(f"[BLOCKED] {name}: {error}")
        results.append(
            {
                "name": name,
                "status": "BLOCKED",
                "command": command,
                "reason": str(error),
                "duration_seconds": duration,
            }
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Esegue la suite Ciao-GUI per passaggi.")
    parser.add_argument(
        "--step",
        choices=("manifest", "format", "native-tests", "native-check", "web-tests", "wasm", "shell", "web-e2e", "native-logging", "native-storage", "android-cloud-auth", "android-auth-bridge", "android-smoke", "android-ui-probe", "native-ui-e2e", "android-ui-e2e", "setup-environment", "all"),
        default=None,
        help="Esegue un singolo controllo; non compatibile con --target.",
    )
    parser.add_argument(
        "--target",
        choices=("linux-desktop", "web", "android", "windows-desktop", "macos-desktop"),
        help="Esegue in sequenza tutti i controlli assegnati al target selezionato.",
    )
    args = parser.parse_args()
    if args.target and args.step:
        parser.error("--target e --step non possono essere usati insieme")

    os.chdir(ROOT)
    host = host_name()
    target_steps = {
        "linux-desktop": ("manifest", "format", "setup-environment", "native-tests", "native-check", "native-logging", "native-storage", "native-ui-e2e"),
        "web": ("web-tests", "wasm", "web-e2e"),
        "android": ("android-cloud-auth", "android-auth-bridge", "android-smoke", "android-ui-probe", "android-ui-e2e"),
        "windows-desktop": ("manifest", "format", "native-tests", "native-check", "native-ui-e2e", "web-e2e"),
        "macos-desktop": ("manifest", "format", "native-tests", "native-check", "shell"),
    }
    if args.target:
        required_host = {
            "linux-desktop": "linux",
            "android": "linux",
            "windows-desktop": "windows",
            "macos-desktop": "macos",
        }.get(args.target)
        if required_host and host != required_host:
            parser.error(f"il target {args.target} richiede host {required_host}; host rilevato: {host}")
        selected_steps = target_steps[args.target]
        if args.target == "web" and host != "linux":
            selected_steps = ("web-tests", "wasm")
        report_dir = ROOT / "build" / host / "test-reports"
        report_dir.mkdir(parents=True, exist_ok=True)
        aggregate_results = []
        for step in selected_steps:
            print(f"\n===== TARGET {args.target}: {step} =====")
            step_report = report_dir / f"test-suite-{step}.json"
            if step_report.exists():
                step_report.unlink()
            step_result_start = len(aggregate_results)
            completed = subprocess.run(
                [sys.executable, str(Path(__file__).resolve()), "--step", step],
                cwd=ROOT,
                check=False,
            )
            if step_report.is_file():
                try:
                    step_data = json.loads(step_report.read_text(encoding="utf-8"))
                    aggregate_results.extend(step_data.get("results", []))
                except (OSError, json.JSONDecodeError):
                    aggregate_results.append({"name": step, "status": "BLOCKED", "reason": "report step non leggibile"})
            else:
                aggregate_results.append({"name": step, "status": "BLOCKED", "reason": "report step non generato"})
            step_results = aggregate_results[step_result_start:]
            if completed.returncode != 0 and not any(item.get("status") in ("FAIL", "BLOCKED") for item in step_results):
                aggregate_results.append({"name": step, "status": "FAIL", "reason": f"exit code {completed.returncode}"})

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
        print("\n===== RIEPILOGO TARGET =====")
        print(" ".join(f"{key}={value}" for key, value in counts.items()))
        print(f"Report: {aggregate_path.relative_to(ROOT).as_posix()}")
        return 1 if counts["FAIL"] or counts["BLOCKED"] else 0

    if args.step is None:
        args.step = "all"
    build_root = ROOT / "build" / host
    native_target = build_root / "native" / "cargo"
    web_target = build_root / "web" / "cargo"
    report_dir = build_root / "test-reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    native_target.mkdir(parents=True, exist_ok=True)
    web_target.mkdir(parents=True, exist_ok=True)

    base_env = os.environ.copy()
    base_env["CARGO_TERM_COLOR"] = "never"
    results: list[dict[str, Any]] = []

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
        if host not in ("linux", "windows"):
            results.append(
                {"name": "Web browser E2E", "status": "BLOCKED", "reason": "step supportato su Kubuntu/Linux e Windows"}
            )
            print("[BLOCKED] Web browser E2E: step supportato su Kubuntu/Linux e Windows.")
        elif shutil.which("trunk") is None:
            results.append(
                {"name": "Web browser E2E", "status": "BLOCKED", "reason": "Trunk non disponibile nel PATH"}
            )
            print("[BLOCKED] Trunk non disponibile nel PATH.")
        else:
            try:
                venv_root = ROOT / "build" / host / "web-e2e-venv"
                venv_python = venv_root / ("Scripts/python.exe" if host == "windows" else "bin/python")
                python_executable = str(venv_python) if venv_python.is_file() else sys.executable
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
                        [python_executable, str(ROOT / "scripts" / "test" / "test-web-e2e.py")],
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
                {"name": "Logging Native Linux", "status": "BLOCKED", "reason": "step supportato solo su Kubuntu/Linux"}
            )
            print("[BLOCKED] Logging Native: step supportato solo su Kubuntu/Linux.")
        else:
            run_command(
                "Test logging Native Linux",
                [sys.executable, str(ROOT / "scripts" / "test" / "test-native-logging.py")],
                base_env,
                results,
            )

    if args.step == "native-storage":
        if host != "linux":
            results.append(
                {"name": "Storage To Do Native Linux", "status": "BLOCKED", "reason": "step supportato solo su Kubuntu/Linux"}
            )
            print("[BLOCKED] Storage Native: step supportato solo su Kubuntu/Linux.")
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
        # Test JVM del gateway Google: usa AuthorizationClient mockato, mai account o rete reali.
        gradle = ROOT / "build" / "android" / "cache" / "tools" / "gradle" / "gradle-9.3.1" / "bin" / "gradle"
        if host != "linux":
            results.append({"name": "Test JVM bridge Google Authorization", "status": "BLOCKED", "reason": "step supportato su Kubuntu/Linux"})
            print("[BLOCKED] Test JVM bridge Google: step supportato su Kubuntu/Linux.")
        elif not gradle.is_file():
            results.append({"name": "Test JVM bridge Google Authorization", "status": "BLOCKED", "reason": "Gradle 9.3.1 non predisposto: eseguire prima la preparazione Android"})
            print("[BLOCKED] Gradle 9.3.1 non predisposto: eseguire prima la preparazione Android.")
        else:
            android_test_env = base_env.copy()
            android_test_env["GRADLE_USER_HOME"] = str(ROOT / "build" / "android" / "cache" / "gradle" / "user-home")
            android_test_env["CIAO_GUI_ANDROID_GRADLE_BUILD_DIR"] = str(ROOT / "build" / "android" / "gradle" / "build")
            run_command(
                "Test JVM Google Authorization gateway (mock Play Services)",
                [
                    str(gradle), "--no-daemon", "--console=plain",
                    "--project-cache-dir", str(ROOT / "build" / "android" / "cache" / "gradle" / "project-cache"),
                    "-p", str(ROOT / "sources" / "apps" / "native" / "android"),
                    ":app:testDebugUnitTest",
                ],
                android_test_env,
                results,
            )

    if args.step == "android-smoke":
        if host != "linux":
            results.append(
                {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": "step supportato solo su Kubuntu/Linux"}
            )
            print("[BLOCKED] Smoke test Android: step supportato solo su Kubuntu/Linux.")
        elif shutil.which("adb") is None:
            results.append(
                {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": "adb non disponibile nel PATH"}
            )
            print("[BLOCKED] Smoke test Android: adb non disponibile.")
        else:
            device_result = subprocess.run(
                ["adb", "devices"],
                cwd=ROOT, env=base_env, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            online_devices = [
                line.split()[0]
                for line in device_result.stdout.splitlines()[1:]
                if len(line.split()) >= 2 and line.split()[1] == "device"
            ]
            selected_device = base_env.get("CIAO_GUI_ANDROID_SERIAL", "").strip()
            if device_result.returncode != 0:
                results.append(
                    {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": device_result.stderr.strip() or "adb devices fallito"}
                )
                print("[BLOCKED] Smoke test Android: impossibile interrogare ADB.")
            elif selected_device and selected_device not in online_devices:
                results.append(
                    {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": f"seriale selezionato non disponibile: {selected_device}"}
                )
                print(f"[BLOCKED] Dispositivo Android non disponibile: {selected_device}.")
            elif not selected_device and len(online_devices) != 1:
                reason = "nessun dispositivo ADB autorizzato" if not online_devices else "più dispositivi ADB: impostare CIAO_GUI_ANDROID_SERIAL"
                results.append(
                    {"name": "Smoke test Android ADB", "status": "BLOCKED", "reason": reason}
                )
                print(f"[BLOCKED] Smoke test Android: {reason}.")
            else:
                selected_device = selected_device or online_devices[0]
                android_env = base_env.copy()
                android_env["CIAO_GUI_ANDROID_SERIAL"] = selected_device
                run_command(
                    f"Smoke test Android ({selected_device})",
                    [sys.executable, str(ROOT / "scripts" / "test" / "test-android-smoke.py")],
                    android_env,
                    results,
                )


    if args.step == "native-ui-e2e":
        if host not in ("linux", "windows"):
            results.append({"name": "UI E2E Native Desktop", "status": "BLOCKED", "reason": "step supportato su Kubuntu/Linux e Windows"})
            print("[BLOCKED] UI E2E Native Desktop: step supportato su Kubuntu/Linux e Windows.")
        else:
            run_command(
                "UI E2E Native Desktop Slint",
                [sys.executable, str(ROOT / "scripts" / "test" / "test-native-ui-e2e.py"), "--target", "desktop"],
                base_env,
                results,
                blocked_codes=(2,),
            )

    if args.step == "android-ui-e2e":
        if host != "linux":
            results.append({"name": "UI E2E Android AVD", "status": "BLOCKED", "reason": "step supportato su Kubuntu/Linux"})
            print("[BLOCKED] UI E2E Android: step supportato su Kubuntu/Linux.")
        else:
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
                    [sys.executable, str(ROOT / "scripts" / "test" / "test-native-ui-e2e.py"), "--target", "android"],
                    base_env,
                    results,
                    blocked_codes=(2,),
                )

    if args.step == "android-ui-probe":
        if host != "linux":
            results.append(
                {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": "step supportato solo su Kubuntu/Linux"}
            )
            print("[BLOCKED] Probe UI Android: step supportato solo su Kubuntu/Linux.")
        elif shutil.which("adb") is None:
            results.append(
                {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": "adb non disponibile nel PATH"}
            )
            print("[BLOCKED] Probe UI Android: adb non disponibile.")
        else:
            device_result = subprocess.run(
                ["adb", "devices"],
                cwd=ROOT, env=base_env, text=True,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            online_devices = [
                line.split()[0]
                for line in device_result.stdout.splitlines()[1:]
                if len(line.split()) >= 2 and line.split()[1] == "device"
            ]
            selected_device = base_env.get("CIAO_GUI_ANDROID_SERIAL", "").strip()
            if device_result.returncode != 0:
                results.append(
                    {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": device_result.stderr.strip() or "adb devices fallito"}
                )
                print("[BLOCKED] Probe UI Android: impossibile interrogare ADB.")
            elif selected_device and selected_device not in online_devices:
                results.append(
                    {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": f"seriale selezionato non disponibile: {selected_device}"}
                )
                print(f"[BLOCKED] Dispositivo Android non disponibile: {selected_device}.")
            elif not selected_device and len(online_devices) != 1:
                reason = "nessun dispositivo ADB autorizzato" if not online_devices else "più dispositivi ADB: impostare CIAO_GUI_ANDROID_SERIAL"
                results.append(
                    {"name": "Probe UI Android ADB", "status": "BLOCKED", "reason": reason}
                )
                print(f"[BLOCKED] Probe UI Android: {reason}.")
            else:
                selected_device = selected_device or online_devices[0]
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
    report = {
        "project": "Ciao-GUI",
        "host": host,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "root": str(ROOT),
        "step": args.step,
        "results": results,
        "summary": counts,
    }
    report_path = report_dir / f"test-suite-{args.step}.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("\n===== RIEPILOGO =====")
    print(" ".join(f"{key}={value}" for key, value in counts.items()))
    print(f"Report: {report_path.relative_to(ROOT).as_posix()}")

    return 1 if counts["FAIL"] or counts["BLOCKED"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
