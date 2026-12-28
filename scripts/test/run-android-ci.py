#!/usr/bin/env python3
"""Orchestrates Android targets on an already booted GitHub Actions emulator."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path
from typing import Callable, Sequence

ROOT = Path(__file__).resolve().parents[2]


def run_targets(
    targets: Sequence[str],
    avd_name: str,
    config_path: str | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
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
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--avd-name", required=True)
    parser.add_argument("--full-android", action="store_true")
    parser.add_argument("-c", "--config", dest="config_path")
    args = parser.parse_args(argv)

    targets = ["android", "android-tools"] if args.full_android else ["android-tools"]
    return run_targets(targets, args.avd_name, args.config_path)


if __name__ == "__main__":
    raise SystemExit(main())
