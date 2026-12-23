#!/usr/bin/env python3
"""Test isolato del configuratore OAuth Google Drive Desktop per Windows.

Usa credenziali fittizie e APPDATA temporanea; non contatta Google.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from unittest.mock import patch

SCRIPT_DIR = Path(__file__).resolve().parent
HELPER = SCRIPT_DIR.parent / "configure" / "google-drive" / "configure-google-drive-windows.py"
CLIENT_ID = "123456789012-abcdefghijklmnopqrstuvwxyz.apps.googleusercontent.com"
CLIENT_SECRET = "K03-Test-Only-Fake-Secret-123"


class TestFailure(RuntimeError):
    pass


def read_acl(path: Path) -> list[dict[str, object]]:
    # Get-Acl è usato soltanto come lettore delle ACL NTFS; configurazione e
    # applicazione delle ACL restano responsabilità del configuratore Python.
    command = [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
        "$ErrorActionPreference='Stop'; "
        "$a=Get-Acl -LiteralPath $args[0]; "
        "$rules=@($a.Access | ForEach-Object { "
        "[pscustomobject]@{Sid=$_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value; "
        "Type=$_.AccessControlType.ToString(); Rights=[int]$_.FileSystemRights; Inherited=$_.IsInherited} }); "
        "[pscustomobject]@{Protected=$a.AreAccessRulesProtected; Rules=$rules} | ConvertTo-Json -Depth 4 -Compress",
        str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", check=False)
    if result.returncode:
        raise TestFailure(f"Impossibile leggere ACL NTFS di {path.name}: {result.stderr.strip()}")
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise TestFailure(f"Output ACL non valido per {path.name}: {result.stdout!r}") from error
    rules = data.get("Rules", [])
    if isinstance(rules, dict):
        rules = [rules]
    return [{"protected": data.get("Protected", False), **rule} for rule in rules]


def verify_acl(path: Path, expected_sids: set[str]) -> None:
    rules = read_acl(path)
    if not rules or not all(rule["protected"] for rule in rules):
        raise TestFailure(f"ACL non protetta: {path.name}")
    actual_sids = {str(rule["Sid"]) for rule in rules}
    if actual_sids != expected_sids:
        raise TestFailure(f"SID ACL inattesi in {path.name}: {sorted(actual_sids)}")
    if len(rules) != 3:
        raise TestFailure(f"Numero di regole ACL inatteso in {path.name}: {len(rules)}")
    for rule in rules:
        if rule["Type"] != "Allow" or rule["Rights"] != 2032127 or rule["Inherited"]:
            raise TestFailure(f"Regola ACL non conforme in {path.name}: {rule}")


def main() -> int:
    if platform.system() != "Windows" or os.environ.get("OS") != "Windows_NT":
        print("SKIP/ERRORE: questo test va eseguito su Windows.", file=sys.stderr)
        return 2
    if not HELPER.is_file():
        print(f"ERRORE: helper non trovato: {HELPER}", file=sys.stderr)
        return 1

    original_appdata = os.environ.get("APPDATA")
    try:
        with tempfile.TemporaryDirectory(prefix="Ciao-GUI-K03-") as temp:
            os.environ["APPDATA"] = temp
            prompt_values = iter([CLIENT_ID])
            secret_values = iter([CLIENT_SECRET])
            with patch("builtins.input", side_effect=lambda _prompt: next(prompt_values)), \
                 patch("getpass.getpass", side_effect=lambda _prompt: next(secret_values)):
                spec_name = "ciao_gui_oauth_windows_test_helper"
                import importlib.util
                spec = importlib.util.spec_from_file_location(spec_name, HELPER)
                if spec is None or spec.loader is None:
                    raise TestFailure("Impossibile caricare il configuratore Python.")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                id_path, secret_path = module.configure(system="Windows")

            expected = {
                id_path: CLIENT_ID,
                secret_path: CLIENT_SECRET,
            }
            for path, value in expected.items():
                if not path.is_file():
                    raise TestFailure(f"File non creato: {path}")
                if path.read_text(encoding="utf-8").strip() != value:
                    raise TestFailure(f"Contenuto inatteso: {path.name}")
                print(f"[OK] Contenuto verificato: {path.name}")

            current_sid = module.current_user_sid()
            expected_sids = {current_sid, "S-1-5-18", "S-1-5-32-544"}
            for path in expected:
                verify_acl(path, expected_sids)
                print(f"[OK] Contenuto e ACL NTFS verificati: {path.name}")

            print("PASS — helper OAuth Windows: file fittizi e ACL attese.")
            return 0
    except (TestFailure, module.ConfigurationError, OSError, subprocess.SubprocessError, StopIteration) as error:
        print(f"FAIL — {error}", file=sys.stderr)
        return 1
    finally:
        if original_appdata is None:
            os.environ.pop("APPDATA", None)
        else:
            os.environ["APPDATA"] = original_appdata


if __name__ == "__main__":
    raise SystemExit(main())
