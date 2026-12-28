#!/usr/bin/env python3
"""Orchestrates Android targets on an already booted GitHub Actions emulator."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Callable, Sequence

ROOT = Path(__file__).resolve().parents[2]
RUNNER_SCRIPT = ROOT / "tools/android/app-test-runner/app-test-runner.py"


def run_run_only_scenario(
    avd_name: str,
    config_path: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> int:
    """Exercise the real RUN-only profile and verify its reported contract."""
    command = [
        sys.executable,
        str(RUNNER_SCRIPT),
        "--scenario",
        "run",
        "--avd-name",
        avd_name,
    ]
    if config_path:
        command.extend(["-c", config_path])

    print(f"[RUN] scenario Android RUN-only avd={avd_name}", flush=True)
    result = runner(
        command, cwd=ROOT, check=False, text=True, capture_output=True
    )
    stdout = result.stdout or ""
    stderr = result.stderr or ""
    if stdout:
        print(stdout, end="" if stdout.endswith("\n") else "\n", flush=True)
    if stderr:
        print(stderr, end="" if stderr.endswith("\n") else "\n", file=sys.stderr, flush=True)
    if result.returncode:
        print(f"[FAIL] scenario Android RUN-only: exit code {result.returncode}", flush=True)
        return result.returncode

    marker = "APP_TEST_RUNNER_RESULT="
    payloads = [line[len(marker):] for line in stdout.splitlines() if line.startswith(marker)]
    if len(payloads) != 1:
        print("[FAIL] scenario RUN-only: report strutturato assente o duplicato.", flush=True)
        return 1
    try:
        report = json.loads(payloads[0])
    except json.JSONDecodeError as error:
        print(f"[FAIL] scenario RUN-only: report JSON non valido: {error}", flush=True)
        return 1

    if not isinstance(report, dict):
        print("[FAIL] scenario RUN-only: il report deve essere un oggetto JSON.", flush=True)
        return 1
    phases = report.get("phases", {})
    if not isinstance(phases, dict):
        print("[FAIL] scenario RUN-only: phases assente o non valido.", flush=True)
        return 1
    required_passes = ("build", "install", "launch", "cleanup")
    failures = [
        f"fase {name}={phases.get(name, {}).get('status')!r}"
        for name in required_passes
        if phases.get(name, {}).get("status") != "PASS"
    ]
    if report.get("mode") != "run":
        failures.append(f"mode={report.get('mode')!r}")
    if report.get("result") != "SUCCESS":
        failures.append(f"result={report.get('result')!r}")
    if phases.get("test", {}).get("status") != "SKIP":
        failures.append(f"test={phases.get('test', {}).get('status')!r}, atteso SKIP")
    cleanup = phases.get("cleanup", {})
    if cleanup.get("avd_policy") != "keep_open":
        failures.append(f"cleanup.avd_policy={cleanup.get('avd_policy')!r}")
    if cleanup.get("configured_avd_policy") != "keep_open":
        failures.append(
            f"cleanup.configured_avd_policy={cleanup.get('configured_avd_policy')!r}"
        )
    diagnostic = cleanup.get("diagnostic", {})
    if not isinstance(diagnostic, dict):
        failures.append("cleanup.diagnostic assente o non valido")
        diagnostic = {}
    final_app = diagnostic.get("app_final_state", {})
    if not isinstance(final_app, dict):
        failures.append("cleanup.diagnostic.app_final_state assente o non valido")
        final_app = {}
    if diagnostic.get("device_type") != "emulator":
        failures.append(f"cleanup.device_type={diagnostic.get('device_type')!r}")
    if diagnostic.get("avd_name") != avd_name:
        failures.append(f"cleanup.avd_name={diagnostic.get('avd_name')!r}")
    if final_app.get("process_running") is not True:
        failures.append("cleanup.app_final_state.process_running non è true")
    if final_app.get("foreground") is not True:
        failures.append("cleanup.app_final_state.foreground non è true")
    if failures:
        print("[FAIL] Contratto RUN-only non rispettato: " + "; ".join(failures), flush=True)
        return 1

    print("[PASS] RUN-only: build/install/launch PASS, test SKIP, app e AVD mantenuti.", flush=True)
    return 0


def run_targets(
    targets: Sequence[str],
    avd_name: str,
    config_path: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    *,
    include_run_only: bool = False,
) -> int:
    if not avd_name.strip():
        print("FAIL: nome AVD vuoto.")
        return 2

    for target in targets:
        command = [
            sys.executable,
            str(ROOT / "scripts/test/test-suite.py"),
            "--target",
            target,
            "--avd-name",
            avd_name,
        ]
        if config_path:
            command.extend(["-c", config_path])
        print(f"[RUN] suite Android target={target} avd={avd_name}", flush=True)
        result = runner(command, cwd=ROOT, check=False)
        if result.returncode:
            print(f"[FAIL] target Android {target}: exit code {result.returncode}", flush=True)
            return result.returncode
        print(f"[PASS] target Android {target}", flush=True)

    if include_run_only:
        return run_run_only_scenario(avd_name, config_path, runner)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--avd-name", required=True)
    parser.add_argument("--full-android", action="store_true")
    parser.add_argument("-c", "--config", dest="config_path")
    args = parser.parse_args(argv)

    targets = ["android", "android-tools"] if args.full_android else ["android-tools"]
    return run_targets(
        targets,
        args.avd_name,
        args.config_path,
        include_run_only=args.full_android,
    )


if __name__ == "__main__":
    raise SystemExit(main())
