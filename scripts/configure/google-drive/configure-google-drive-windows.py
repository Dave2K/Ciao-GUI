#!/usr/bin/env python3
"""Configura localmente le credenziali OAuth Google Drive Desktop su Windows.

Non contatta Google, non avvia l'app e non modifica il portachiavi.
"""
from __future__ import annotations

import csv
import getpass
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from typing import Callable, Sequence

CLIENT_ID_NAME = "google-drive-client-id"
CLIENT_SECRET_NAME = "google-drive-client-secret"
SYSTEM_SID = "S-1-5-18"
ADMINISTRATORS_SID = "S-1-5-32-544"


class ConfigurationError(RuntimeError):
    """Errore controllato nella configurazione locale delle credenziali."""


def config_directory(appdata: str | Path | None) -> Path:
    if not appdata or not str(appdata).strip():
        raise ConfigurationError("La variabile APPDATA non è disponibile.")
    return Path(appdata) / "Dave2K" / "Ciao-GUI" / "config"


def read_existing(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        return ""


def validate_credential(label: str, value: str) -> str:
    if not value:
        raise ConfigurationError(f"{label} obbligatorio. Nessun file delle credenziali è stato modificato.")
    if any(character.isspace() for character in value):
        raise ConfigurationError(
            f"{label} contiene spazi o caratteri di a-capo. Nessun file delle credenziali è stato modificato."
        )
    return value


def current_user_sid(*, runner=subprocess.run) -> str:
    result = runner(
        ["whoami.exe", "/user", "/fo", "csv", "/nh"],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode:
        raise ConfigurationError(f"Impossibile rilevare il SID dell'utente corrente: {result.stderr.strip()}")
    try:
        row = next(csv.reader(line for line in result.stdout.splitlines() if line.strip()))
        sid = row[-1].strip()
    except (StopIteration, csv.Error, IndexError) as error:
        raise ConfigurationError("Output di whoami non valido: SID utente non disponibile.") from error
    if not sid.startswith("S-1-"):
        raise ConfigurationError("whoami non ha restituito un SID Windows valido.")
    return sid


def set_private_file_permissions(path: Path, user_sid: str, *, runner=subprocess.run) -> None:
    result = runner(
        [
            "icacls.exe", str(path), "/inheritance:r", "/grant:r",
            f"*{user_sid}:(F)", f"*{SYSTEM_SID}:(F)", f"*{ADMINISTRATORS_SID}:(F)",
        ],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise ConfigurationError(f"Impossibile applicare le ACL private a {path}: {detail}")


def stage_file(directory: Path, filename: str, value: str) -> Path:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{filename}.", suffix=".tmp", dir=directory)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(value + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
    return temporary_path


def save_credentials(
    app_dir: Path, client_id: str, client_secret: str, user_sid: str,
    *, runner=subprocess.run,
) -> tuple[Path, Path]:
    app_dir.mkdir(parents=True, exist_ok=True)
    id_path = app_dir / CLIENT_ID_NAME
    secret_path = app_dir / CLIENT_SECRET_NAME
    temporary_id: Path | None = None
    temporary_secret: Path | None = None
    try:
        temporary_id = stage_file(app_dir, CLIENT_ID_NAME, client_id)
        temporary_secret = stage_file(app_dir, CLIENT_SECRET_NAME, client_secret)
        os.replace(temporary_id, id_path)
        temporary_id = None
        os.replace(temporary_secret, secret_path)
        temporary_secret = None
        set_private_file_permissions(id_path, user_sid, runner=runner)
        set_private_file_permissions(secret_path, user_sid, runner=runner)
    finally:
        if temporary_id is not None:
            temporary_id.unlink(missing_ok=True)
        if temporary_secret is not None:
            temporary_secret.unlink(missing_ok=True)
    return id_path, secret_path


def configure(
    *,
    appdata: str | Path | None = None,
    input_fn: Callable[[str], str] = input,
    secret_fn: Callable[[str], str] = getpass.getpass,
    system: str | None = None,
    runner=subprocess.run,
) -> tuple[Path, Path]:
    if (system or platform.system()) != "Windows":
        raise ConfigurationError("Questo strumento è riservato a Windows.")
    actual_appdata = os.environ.get("APPDATA") if appdata is None else appdata
    app_dir = config_directory(actual_appdata)
    existing_id = read_existing(app_dir / CLIENT_ID_NAME)
    existing_secret = read_existing(app_dir / CLIENT_SECRET_NAME)

    print("\nConfigurazione Google Drive per Ciao-GUI (Windows)")
    print(f"Cartella: {app_dir}\n")
    print("Inserisci le credenziali del client OAuth di tipo Desktop app.")
    print("Un valore nuovo sostituisce quello esistente; Invio mantiene quello attuale.")
    print("I valori non vengono verificati con Google: sono ammessi anche valori errati per i test.\n")

    id_prompt = (
        "Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): "
        if existing_id else "Client ID: "
    )
    client_id = validate_credential("Il Client ID", input_fn(id_prompt) or existing_id)
    secret_prompt = (
        "Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): "
        if existing_secret else "Client Secret: "
    )
    client_secret = validate_credential("Il Client Secret", secret_fn(secret_prompt) or existing_secret)

    sid = current_user_sid(runner=runner)
    id_path, secret_path = save_credentials(app_dir, client_id, client_secret, sid, runner=runner)
    print("\nConfigurazione Desktop salvata correttamente.")
    print(f"File creati/aggiornati:\n  {id_path}\n  {secret_path}")
    print("ACL: accesso completo consentito soltanto all'utente corrente, a SYSTEM e agli amministratori locali.")
    print("I valori sono stati salvati localmente senza contattare Google.")
    print("Il portachiavi e il refresh token esistente non sono stati modificati.")
    print("Ora avvia Ciao-GUI e scegli Esporta su Google Drive per eseguire il test OAuth.\n")
    return id_path, secret_path


def main() -> int:
    try:
        configure()
        return 0
    except ConfigurationError as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1
    except EOFError:
        print("ERRORE: input interrotto. Nessun file delle credenziali è stato modificato.", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        print(f"ERRORE: impossibile salvare la configurazione locale: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
