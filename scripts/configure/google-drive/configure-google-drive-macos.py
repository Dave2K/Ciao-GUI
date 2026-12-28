#!/usr/bin/env python3
"""Configura localmente le credenziali OAuth Google Drive Desktop su macOS."""
from __future__ import annotations

import getpass
import os
from pathlib import Path
import platform
import sys
import tempfile
from typing import Callable

CLIENT_ID_NAME = "google-drive-client-id"
CLIENT_SECRET_NAME = "google-drive-client-secret"


class ConfigurationError(RuntimeError):
    """Errore controllato nella configurazione locale delle credenziali."""


def config_directory(home: str | Path | None = None) -> Path:
    actual_home = Path.home() if home is None else Path(home)
    if not str(actual_home).strip():
        raise ConfigurationError("La directory HOME non è disponibile.")
    return actual_home / "Library" / "Application Support" / "com.Dave2K.Ciao-GUI"


def read_existing(path: Path) -> str:
    try:
        with path.open("r", encoding="utf-8", newline="") as stream:
            value = stream.read()
        # Bash command substitution rimuove soltanto i newline finali,
        # senza eliminare spazi o BOM presenti nel contenuto.
        return value.rstrip("\\n")
    except FileNotFoundError:
        return ""


def validate_credential(label: str, value: str) -> str:
    if not value:
        raise ConfigurationError(f"{label} obbligatorio. Nessun file è stato modificato.")
    if any(character.isspace() for character in value):
        raise ConfigurationError(
            f"{label} contiene spazi o caratteri di a-capo. Nessun file è stato modificato."
        )
    return value


def stage_file(directory: Path, filename: str, value: str) -> Path:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{filename}.", suffix=".tmp", dir=directory)
    temporary_path = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(value + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary_path.chmod(0o600)
    except BaseException:
        temporary_path.unlink(missing_ok=True)
        raise
    return temporary_path


def save_credentials(app_dir: Path, client_id: str, client_secret: str) -> tuple[Path, Path]:
    app_dir.mkdir(parents=True, exist_ok=True)
    app_dir.chmod(0o700)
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
        id_path.chmod(0o600)
        secret_path.chmod(0o600)
    finally:
        if temporary_id is not None:
            temporary_id.unlink(missing_ok=True)
        if temporary_secret is not None:
            temporary_secret.unlink(missing_ok=True)
    return id_path, secret_path


def configure(
    *,
    home: str | Path | None = None,
    input_fn: Callable[[str], str] = input,
    secret_fn: Callable[[str], str] = getpass.getpass,
    system: str | None = None,
) -> tuple[Path, Path]:
    if (system or platform.system()) != "Darwin":
        raise ConfigurationError("Questo strumento è riservato a macOS.")
    app_dir = config_directory(home)
    app_dir.mkdir(parents=True, exist_ok=True)
    app_dir.chmod(0o700)
    id_path = app_dir / CLIENT_ID_NAME
    secret_path = app_dir / CLIENT_SECRET_NAME
    existing_id = read_existing(id_path)
    existing_secret = read_existing(secret_path)

    print("\nConfigurazione Google Drive per Ciao-GUI (macOS)")
    print(f"Cartella: {app_dir}\n")
    print("Incolla le credenziali del client OAuth di tipo Desktop app creato in Google Cloud.")
    print("Lascia vuoto un campo per mantenere il valore già salvato.")
    print("Le credenziali non vengono verificate con Google: puoi inserire valori errati per i test.\n")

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

    id_path, secret_path = save_credentials(app_dir, client_id, client_secret)
    print("\nConfigurazione salvata correttamente.")
    print(f"File creati/aggiornati:\n  {id_path}\n  {secret_path}")
    print("Permessi: cartella 700, file 600.")
    print("Ora avvia Ciao-GUI e scegli Esporta su Google Drive per completare il consenso nel browser.\n")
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
    except (OSError, UnicodeError) as error:
        print(f"ERRORE: impossibile salvare la configurazione locale: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
