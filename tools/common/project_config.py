"""Lettura condivisa della configurazione canonica project.json v2."""

from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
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


def load_vscode_extensions(root: Path) -> tuple[str, ...]:
    """Carica gli ID raccomandati dalla configurazione VS Code canonica."""
    path = Path(root).resolve() / ".vscode" / "extensions.json"
    if not path.is_file():
        raise ProjectConfigError(f"Configurazione estensioni VS Code non trovata: {path}")
    try:
        document = json.loads(
            path.read_text(encoding="utf-8-sig"),
            object_pairs_hook=_unique_object,
        )
    except ProjectConfigError:
        raise
    except (json.JSONDecodeError, OSError, UnicodeError) as error:
        raise ProjectConfigError(f"Impossibile leggere {path}: {error}") from error

    if not isinstance(document, dict):
        raise ProjectConfigError("La radice di .vscode/extensions.json deve essere un oggetto.")
    recommendations = document.get("recommendations")
    if not isinstance(recommendations, list) or not all(
        isinstance(item, str) and item.strip() for item in recommendations
    ):
        raise ProjectConfigError(".vscode/extensions.json recommendations deve essere un elenco di ID non vuoti.")
    if len(recommendations) != len(set(recommendations)):
        raise ProjectConfigError(".vscode/extensions.json contiene ID raccomandati duplicati.")
    return tuple(recommendations)


def add_config_argument(parser: argparse.ArgumentParser) -> None:
    """Aggiunge l'opzione CLI comune -c FILE."""
    parser.add_argument(
        "-c",
        dest="config_path",
        metavar="FILE",
        help="project.json alternativo (default: file canonico nella root del repository)",
    )



def resolve_build_layout_path(
    root: Path,
    document: dict[str, Any],
    host_id: str,
    target_id: str,
    relative_path: str,
) -> Path:
    """Risolve un percorso dichiarato nel build_layout per una coppia host-target.

    relative_path è un suffisso semantico (per esempio "native/cargo" o
    "web/artifacts/dist"); la parte specifica dell'host resta definita in
    project.json. Sono ammessi anche i percorsi antenati delle directory
    dichiarate, così i consumer possono ottenere la root Cargo comune a
    debug/release senza duplicare il prefisso host.
    """
    if not isinstance(host_id, str) or not host_id.strip():
        raise ProjectConfigError("host_id deve essere una stringa non vuota.")
    if not isinstance(target_id, str) or not target_id.strip():
        raise ProjectConfigError("target_id deve essere una stringa non vuota.")
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise ProjectConfigError("Il percorso build richiesto deve essere una stringa non vuota.")

    requested = PurePosixPath(relative_path)
    if requested.is_absolute() or any(part in ("", ".", "..") for part in requested.parts):
        raise ProjectConfigError(f"Percorso build non relativo o non sicuro: {relative_path!r}.")

    execution = document.get("execution")
    layout = execution.get("build_layout") if isinstance(execution, dict) else None
    if not isinstance(layout, list):
        raise ProjectConfigError("execution.build_layout mancante o non valido.")

    entries = [
        item for item in layout
        if isinstance(item, dict)
        and item.get("host") == host_id
        and item.get("target") == target_id
    ]
    if len(entries) != 1:
        raise ProjectConfigError(
            f"Attesa una sola voce build_layout per {host_id}/{target_id}; trovate {len(entries)}."
        )

    directories = entries[0].get("directories")
    if not isinstance(directories, list) or not directories:
        raise ProjectConfigError(f"build_layout {host_id}/{target_id} non contiene directory valide.")

    requested_parts = requested.parts
    candidates: set[str] = set()
    for configured in directories:
        if not isinstance(configured, str) or not configured.strip():
            raise ProjectConfigError(f"Directory build_layout non valida per {host_id}/{target_id}.")
        configured_path = PurePosixPath(configured)
        if configured_path.is_absolute() or any(part in ("", ".", "..") for part in configured_path.parts):
            raise ProjectConfigError(f"Directory build_layout non sicura: {configured!r}.")
        configured_parts = configured_path.parts
        width = len(requested_parts)
        for start in range(len(configured_parts) - width + 1):
            if configured_parts[start:start + width] == requested_parts:
                candidates.add(PurePosixPath(*configured_parts[:start + width]).as_posix())

    if len(candidates) != 1:
        detail = "nessuna corrispondenza" if not candidates else "più corrispondenze"
        raise ProjectConfigError(
            f"Percorso {relative_path!r} non risolto in modo univoco per "
            f"{host_id}/{target_id}: {detail}."
        )

    project_root = Path(root).resolve()
    build_root = project_root / "build"
    resolved = (build_root / Path(*PurePosixPath(next(iter(candidates))).parts)).resolve()
    try:
        resolved.relative_to(build_root.resolve())
        resolved.relative_to(project_root)
    except ValueError as error:
        raise ProjectConfigError("Il percorso build risolto esce dalla directory build del progetto.") from error
    return resolved
