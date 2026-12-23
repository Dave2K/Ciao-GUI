#!/usr/bin/env python3
"""Configure local Google Drive Web OAuth credentials on Linux."""
from __future__ import annotations

import os
import platform
import re
import sys
import tempfile
from pathlib import Path
from getpass import getpass

APP_NAME = "ciao-gui"
CLIENT_ID_NAME = "google-drive-web-client-id"
CLIENT_SECRET_NAME = "google-drive-web-client-secret"
CLIENT_ID_SUFFIX = ".apps.googleusercontent.com"


def config_home(home: Path, xdg_config_home: str | None) -> Path:
    if xdg_config_home and Path(xdg_config_home).is_absolute():
        return Path(xdg_config_home)
    return home / ".config"


def read_existing(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").replace("\r", "").replace("\n", "")
    except FileNotFoundError:
        return ""


def validate_value(value: str, label: str) -> None:
    if not value:
        raise ValueError(f"{label} è obbligatorio. Nessun file è stato modificato.")
    if re.search(r"\s", value):
        raise ValueError(f"{label} contiene spazi o caratteri di a-capo.")


def validate_client_id(value: str) -> None:
    validate_value(value, "Il Client ID")
    if not value.endswith(CLIENT_ID_SUFFIX):
        raise ValueError("Il valore non ha il suffisso previsto per un Client ID Google.")


def write_private(path: Path, value: str) -> None:
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(value + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def configure(home: Path, xdg_config_home: str | None, input_fn=input, secret_fn=getpass, output=print) -> tuple[Path, Path]:
    app_dir = config_home(home, xdg_config_home) / APP_NAME
    app_dir.mkdir(parents=True, exist_ok=True)
    os.chmod(app_dir, 0o700)
    id_file = app_dir / CLIENT_ID_NAME
    secret_file = app_dir / CLIENT_SECRET_NAME
    old_id, old_secret = read_existing(id_file), read_existing(secret_file)

    output("\nConfigurazione Google Drive Web per Ciao-GUI (Linux)")
    output(f"Cartella privata: {app_dir}\n")
    output("Inserisci il Client ID e il Client Secret del client OAuth di tipo Applicazione web.")
    output("Il Client Secret viene richiesto senza mostrarlo e resta soltanto su Kubuntu.")
    output("Invio senza digitare un valore mantiene il dato già salvato.\n")

    id_prompt = ("Client ID già presente. Nuovo Client ID (Invio per mantenere quello attuale): "
                 if old_id else "Client ID OAuth Web: ")
    client_id = input_fn(id_prompt) or old_id
    validate_client_id(client_id)

    secret_prompt = ("Client Secret già presente. Nuovo Client Secret (Invio per mantenere quello attuale): "
                     if old_secret else "Client Secret OAuth Web: ")
    client_secret = secret_fn(secret_prompt) or old_secret
    validate_value(client_secret, "Il Client Secret")

    write_private(id_file, client_id)
    write_private(secret_file, client_secret)
    os.chmod(id_file, 0o600)
    os.chmod(secret_file, 0o600)

    output("\nCredenziali OAuth Web salvate correttamente.")
    output(f"Client ID:     {id_file}")
    output(f"Client Secret: {secret_file}")
    output("Permessi: cartella 700, entrambi i file 600.")
    output("Il Client Secret non è stato mostrato né aggiunto al repository.")
    output("Riavvia scripts/run/run-webOS.sh per avviare anche il backend Google Drive locale.\n")
    return id_file, secret_file


def main() -> int:
    if platform.system() != "Linux":
        print("ERRORE: questo script va eseguito su Linux.", file=sys.stderr)
        return 1
    if not os.environ.get("HOME"):
        print("ERRORE: la variabile HOME non è disponibile.", file=sys.stderr)
        return 1
    try:
        configure(Path(os.environ["HOME"]), os.environ.get("XDG_CONFIG_HOME"))
    except (OSError, ValueError) as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
