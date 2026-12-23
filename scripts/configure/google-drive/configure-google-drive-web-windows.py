#!/usr/bin/env python3
"""Configura localmente le credenziali OAuth Google Drive Web su Windows."""
from __future__ import annotations

import csv
import getpass
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
from typing import Callable

CLIENT_ID_NAME = "google-drive-web-client-id"
CLIENT_SECRET_NAME = "google-drive-web-client-secret"
CLIENT_ID_SUFFIX = ".apps.googleusercontent.com"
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


def validate_value(label: str, value: str) -> str:
    if not value:
        raise ConfigurationError(f"{label} obbligatorio. Nessun file è stato modificato.")
    if any(character.isspace() for character in value):
        raise ConfigurationError(f"{label} contiene spazi o caratteri di a-capo. Nessun file è stato modificato.")
    return value


def validate_client_id(value: str) -> str:
    value = validate_value("Il Client ID", value)
    if not value.lower().endswith(CLIENT_ID_SUFFIX):
        raise ConfigurationError("Il valore non ha il suffisso previsto per un Client ID Google.")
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


def set_private_permissions(path: Path, user_sid: str, *, directory: bool, runner=subprocess.run) -> None:
    inheritance = "(OI)(CI)(F)" if directory else "(F)"
    result = runner(
        [
            "icacls.exe", str(path), "/inheritance:r", "/grant:r",
            f"*{user_sid}:{inheritance}", f"*{SYSTEM_SID}:{inheritance}",
            f"*{ADMINISTRATORS_SID}:{inheritance}",
        ],
        check=False, capture_output=True, text=True, encoding="utf-8",
    )
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        raise ConfigurationError(f"Impossibile applicare le ACL private a {path}: {detail}")


def stage_file(directory: Path, filename: str, value: str) -> Path:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{filename}.", suffix=".tmp", dir=directory)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\\n") as stream:
            stream.write(value + "\\n")
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise
    return temporary


def save_credentials(directory: Path, client_id: str, client_secret: str, user_sid: str,
                     *, runner=subprocess.run) -> tuple[Path, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    id_path = directory / CLIENT_ID_NAME
    secret_path = directory / CLIENT_SECRET_NAME
    temporary_id = temporary_secret = None
    try:
        temporary_id = stage_file(directory, CLIENT_ID_NAME, client_id)
        temporary_secret = stage_file(directory, CLIENT_SECRET_NAME, client_secret)
        os.replace(temporary_id, id_path)
        temporary_id = None
        os.replace(temporary_secret, secret_path)
        temporary_secret = None
        set_private_permissions(id_path, user_sid, directory=False, runner=runner)
        set_private_permissions(secret_path, user_sid, directory=False, runner=runner)
        set_private_permissions(directory, user_sid, directory=True, runner=runner)
    finally:
        if temporary_id is not None:
            temporary_id.unlink(missing_ok=True)
        if temporary_secret is not None:
            temporary_secret.unlink(missing_ok=True)
    return id_path, secret_path


def configure(*, appdata: str | Path | None = None,
              input_fn: Callable[[str], str] = input,
              secret_fn: Callable[[str], str] = getpass.getpass,
              system: str | None = None, runner=subprocess.run,
              output=print) -> tuple[Path, Path]:
    if (system or platform.system()) != "Windows":
        raise ConfigurationError("Questo strumento è riservato a Windows.")
    actual_appdata = os.environ.get("APPDATA") if appdata is None else appdata
    directory = config_directory(actual_appdata)
    id_path = directory / CLIENT_ID_NAME
    secret_path = directory / CLIENT_SECRET_NAME
    existing_id, existing_secret = read_existing(id_path), read_existing(secret_path)

    output("\\nConfigurazione Google Drive Web per Ciao-GUI (Windows)")
    output(f"Cartella: {directory}\\n")
    output("Inserisci le credenziali del client OAuth di tipo Applicazione web.")
    output("Invio senza digitare un valore mantiene il dato già salvato.")
    output("Le credenziali non vengono verificate con Google: puoi inserire valori errati per i test.\\n")

    id_prompt = ("Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): "
                 if existing_id else "Client ID OAuth Web: ")
    client_id = validate_client_id(input_fn(id_prompt) or existing_id)
    secret_prompt = ("Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): "
                     if existing_secret else "Client Secret OAuth Web: ")
    client_secret = validate_value("Il Client Secret", secret_fn(secret_prompt) or existing_secret)

    sid = current_user_sid(runner=runner)
    id_path, secret_path = save_credentials(directory, client_id, client_secret, sid, runner=runner)
    output("\\nCredenziali OAuth Web salvate correttamente.")
    output(f"Client ID:     {id_path}")
    output(f"Client Secret: {secret_path}")
    output("ACL: accesso completo consentito soltanto all'utente corrente, a SYSTEM e agli amministratori locali.")
    output("Il Client Secret non è stato mostrato né aggiunto al repository.")
    output("Il backend Google Drive Web viene avviato dal launcher Web Windows.\\n")
    return id_path, secret_path


def main() -> int:
    try:
        configure()
        return 0
    except ConfigurationError as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1
    except EOFError:
        print("ERRORE: input interrotto. Nessun file è stato modificato.", file=sys.stderr)
        return 1
    except (OSError, UnicodeError, subprocess.SubprocessError) as error:
        print(f"ERRORE: impossibile salvare la configurazione locale: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
