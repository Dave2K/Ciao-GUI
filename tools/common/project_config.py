"""Lettura condivisa della configurazione canonica project.json v2."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


class ProjectConfigError(ValueError):
    """Configurazione di progetto assente, malformata o incompatibile."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProjectConfigError(f"Chiave JSON duplicata: {key!r}.")
        result[key] = value
    return result


def resolve_project_config_path(root: Path, path: str | Path | None = None) -> Path:
    """Risoluzione indipendente dal cwd; i percorsi relativi partono dalla root."""
    root = root.resolve()
    candidate = Path(path).expanduser() if path is not None else root / "project.json"
    if not candidate.is_absolute():
        candidate = root / candidate
    return candidate.resolve()


def load_project_config(root: Path, path: str | Path | None = None) -> dict[str, Any]:
    """Carica project.json v2 e controlla il contratto minimo condiviso."""
    config_path = resolve_project_config_path(root, path)
    if not config_path.is_file():
        raise ProjectConfigError(f"Configurazione progetto non trovata: {config_path}")
    try:
        document = json.loads(
            config_path.read_text(encoding="utf-8-sig"),
            object_pairs_hook=_unique_object,
        )
    except ProjectConfigError:
        raise
    except json.JSONDecodeError as error:
        raise ProjectConfigError(
            f"JSON non valido in {config_path}, riga {error.lineno}, "
            f"colonna {error.colno}: {error.msg}."
        ) from error
    except (OSError, UnicodeError) as error:
        raise ProjectConfigError(f"Impossibile leggere {config_path}: {error}") from error

    if not isinstance(document, dict):
        raise ProjectConfigError("La radice di project.json deve essere un oggetto.")
    if document.get("schema_version") != 2:
        raise ProjectConfigError(
            f"Versione configurazione non supportata: {document.get('schema_version')!r}; richiesta 2."
        )
    execution = document.get("execution")
    if not isinstance(execution, dict):
        raise ProjectConfigError("Sezione execution mancante o non valida in project.json.")
    return document


def add_config_argument(parser: argparse.ArgumentParser) -> None:
    """Aggiunge l'opzione CLI comune -c FILE."""
    parser.add_argument(
        "-c",
        dest="config_path",
        metavar="FILE",
        help="project.json alternativo (default: file canonico nella root del repository)",
    )
