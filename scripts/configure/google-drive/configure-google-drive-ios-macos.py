#!/usr/bin/env python3
"""Configura il Client ID OAuth Google Drive iOS su macOS.

Il Client ID è pubblico: non viene richiesto né salvato alcun Client Secret.
"""
from __future__ import annotations

import os
import platform
import sys
import tempfile
from pathlib import Path
from typing import Callable

CLIENT_ID_NAME = "google-drive-ios-client-id"
CLIENT_ID_SUFFIX = ".apps.googleusercontent.com"


class ConfigurationError(RuntimeError):
    """Errore controllato nella configurazione locale del Client ID."""


def config_directory(home: str | Path | None = None) -> Path:
    if home is None:
        home_value = os.environ.get("HOME")
        if not home_value:
            raise ConfigurationError("La variabile HOME non è disponibile.")
        actual_home = Path(home_value)
    else:
        actual_home = Path(home)
    return actual_home / "Library" / "Application Support" / "com.Dave2K.Ciao-GUI"


def read_existing(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").replace("\r", "").replace("\n", "")
    except FileNotFoundError:
        return ""


def validate_client_id(value: str) -> str:
    if not value:
        raise ConfigurationError(
            "Il Client ID è obbligatorio. Il file esistente non è stato modificato."
        )
    if any(character.isspace() for character in value):
        raise ConfigurationError("Il Client ID contiene spazi o caratteri di a-capo.")
    if not value.endswith(CLIENT_ID_SUFFIX):
        raise ConfigurationError(
            "Il valore non ha il suffisso previsto per un Client ID Google."
        )
    return value


def stage_client_id(directory: Path, value: str) -> Path:
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{CLIENT_ID_NAME}.", dir=directory
    )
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


def save_client_id(app_dir: Path, client_id: str) -> Path:
    app_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(app_dir, 0o700)
    destination = app_dir / CLIENT_ID_NAME
    temporary: Path | None = None
    try:
        temporary = stage_client_id(app_dir, client_id)
        os.replace(temporary, destination)
        temporary = None
        os.chmod(destination, 0o600)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination


def configure(
    *,
    home: str | Path | None = None,
    input_fn: Callable[[str], str] = input,
    system: str | None = None,
) -> Path:
    if (system or platform.system()) != "Darwin":
        raise ConfigurationError("Questo strumento va eseguito su macOS.")

    app_dir = config_directory(home)
    app_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(app_dir, 0o700)
    client_id_path = app_dir / CLIENT_ID_NAME
    existing_id = read_existing(client_id_path)

    print("\nConfigurazione Google Drive per iOS — Ciao-GUI")
    print(f"File: {client_id_path}\n")
    print("Inserisci il Client ID del client OAuth di tipo iOS creato in Google Cloud.")
    print("Non usare il Client ID Desktop. Il Client Secret non è richiesto.\n")

    prompt = (
        "Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): "
        if existing_id else "Client ID OAuth iOS: "
    )
    client_id = validate_client_id(input_fn(prompt) or existing_id)
    saved_path = save_client_id(app_dir, client_id)

    print("\nClient ID OAuth iOS salvato correttamente.")
    print(f"Percorso: {saved_path}")
    print("Permessi: cartella 700, file 600.")
    print("Il Client ID resta sul Mac come input di build; non viene aggiunto al repository.")
    print("Per compilare e installare l'app, esegui: bash scripts/run/run-iOS.sh\n")
    return saved_path


def main() -> int:
    try:
        configure()
        return 0
    except ConfigurationError as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1
    except EOFError:
        print(
            "ERRORE: input interrotto. Il file esistente non è stato modificato.",
            file=sys.stderr,
        )
        return 1
    except (OSError, UnicodeError) as error:
        print(f"ERRORE: impossibile salvare il Client ID: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
