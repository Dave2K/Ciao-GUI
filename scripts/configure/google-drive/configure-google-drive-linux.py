#!/usr/bin/env python3
"""Configura localmente le credenziali OAuth Google Drive Desktop su Linux.

Non contatta Google, non avvia l'app e non modifica il portachiavi.
"""
from __future__ import annotations

import getpass
import os
import platform
import sys
import tempfile
from pathlib import Path
from typing import Callable

APP_NAME = "ciao-gui"
CLIENT_ID_NAME = "google-drive-client-id"
CLIENT_SECRET_NAME = "google-drive-client-secret"


class ConfigurationError(RuntimeError):
    """Errore controllato nella configurazione locale delle credenziali."""


def config_directory(home: Path, xdg_config_home: str | None) -> Path:
    if xdg_config_home and Path(xdg_config_home).is_absolute():
        return Path(xdg_config_home)
    return home / ".config"


def read_existing(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").replace("\r", "").replace("\n", "")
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


def stage_secret(directory: Path, filename: str, value: str) -> Path:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{filename}.", dir=directory)
    temporary_path = Path(temporary_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(value + "\n")
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        temporary_path.unlink(missing_ok=True)
        raise
    return temporary_path


def save_credentials(app_dir: Path, client_id: str, client_secret: str) -> tuple[Path, Path]:
    app_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(app_dir, 0o700)

    id_path = app_dir / CLIENT_ID_NAME
    secret_path = app_dir / CLIENT_SECRET_NAME
    temporary_id: Path | None = None
    temporary_secret: Path | None = None
    try:
        # Entrambi i contenuti vengono preparati prima di sostituire i file esistenti.
        temporary_id = stage_secret(app_dir, CLIENT_ID_NAME, client_id)
        temporary_secret = stage_secret(app_dir, CLIENT_SECRET_NAME, client_secret)
        os.replace(temporary_id, id_path)
        temporary_id = None
        os.replace(temporary_secret, secret_path)
        temporary_secret = None
        os.chmod(id_path, 0o600)
        os.chmod(secret_path, 0o600)
    finally:
        if temporary_id is not None:
            temporary_id.unlink(missing_ok=True)
        if temporary_secret is not None:
            temporary_secret.unlink(missing_ok=True)
    return id_path, secret_path


def configure(
    *,
    home: Path | None = None,
    xdg_config_home: str | None = None,
    input_fn: Callable[[str], str] = input,
    secret_fn: Callable[[str], str] = getpass.getpass,
    system: str | None = None,
) -> tuple[Path, Path]:
    if (system or platform.system()) != "Linux":
        raise ConfigurationError("Questo strumento è riservato a Linux.")
    if home is None:
        home_value = os.environ.get("HOME")
        if not home_value:
            raise ConfigurationError("La variabile HOME non è disponibile.")
        actual_home = Path(home_value)
    else:
        actual_home = home

    if xdg_config_home is None:
        xdg_config_home = os.environ.get("XDG_CONFIG_HOME")
    app_dir = config_directory(actual_home, xdg_config_home) / APP_NAME
    app_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(app_dir, 0o700)

    print("\nConfigurazione Google Drive per Ciao-GUI (Linux)")
    print(f"Cartella: {app_dir}\n")
    print("Inserisci le credenziali del client OAuth di tipo Desktop app.")
    print("Un valore nuovo sostituisce quello esistente; Invio mantiene quello attuale.")
    print("I valori non vengono verificati con Google: sono ammessi anche valori errati per i test.\n")

    existing_id = read_existing(app_dir / CLIENT_ID_NAME)
    id_prompt = (
        "Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): "
        if existing_id else "Client ID: "
    )
    client_id = validate_credential("Il Client ID", input_fn(id_prompt) or existing_id)

    existing_secret = read_existing(app_dir / CLIENT_SECRET_NAME)
    secret_prompt = (
        "Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): "
        if existing_secret else "Client Secret: "
    )
    client_secret = validate_credential("Il Client Secret", secret_fn(secret_prompt) or existing_secret)

    id_path, secret_path = save_credentials(app_dir, client_id, client_secret)
    print("\nConfigurazione Desktop salvata correttamente.")
    print(f"File creati/aggiornati:\n  {id_path}\n  {secret_path}")
    print("Permessi: cartella 700, file 600.")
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
    except (OSError, UnicodeError) as error:
        print(f"ERRORE: impossibile salvare la configurazione locale: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
