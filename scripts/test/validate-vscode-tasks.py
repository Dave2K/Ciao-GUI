#!/usr/bin/env python3
"""Validazione statica dei file task e workspace di Visual Studio Code."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".bat", ".cmd"}


class DuplicateJsonKeyError(ValueError):
    """JSON contiene una chiave ripetuta nello stesso oggetto."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJsonKeyError(f"chiave JSON duplicata: {key!r}")
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError, DuplicateJsonKeyError) as error:
        raise ValueError(f"{path}: {error}") from error


def _script_references(task: dict[str, Any]) -> list[str]:
    references: list[str] = []
    for platform_key in ("", "windows", "linux", "osx"):
        section = task if not platform_key else task.get(platform_key, {})
        if not isinstance(section, dict):
            continue
        values = [section.get("command")]
        args = section.get("args", [])
        if isinstance(args, list):
            values.extend(args)
        for value in values:
            if not isinstance(value, str) or "${" in value:
                continue
            path = Path(value)
            if (
                value.startswith(("scripts/", "tools/"))
                and path.suffix.lower() in SCRIPT_SUFFIXES
            ):
                references.append(value)
    return references


def validate_task_document(document: Any, source: str, root: Path) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return [f"{source}: la radice deve essere un oggetto JSON."]
    if document.get("version") != "2.0.0":
        errors.append(f"{source}: version deve essere '2.0.0'.")
    tasks = document.get("tasks")
    if not isinstance(tasks, list):
        return errors + [f"{source}: tasks deve essere un array."]

    labels: set[str] = set()
    normalized: list[tuple[int, dict[str, Any], str]] = []
    for index, task in enumerate(tasks):
        prefix = f"{source}: tasks[{index}]"
        if not isinstance(task, dict):
            errors.append(f"{prefix} deve essere un oggetto.")
            continue
        label = task.get("label")
        if not isinstance(label, str) or not label.strip():
            errors.append(f"{prefix}: label mancante o vuota.")
            continue
        if label in labels:
            errors.append(f"{prefix}: label duplicata {label!r}.")
        labels.add(label)
        normalized.append((index, task, label))

        command = task.get("command")
        dependencies = task.get("dependsOn")
        if command is not None and (not isinstance(command, str) or not command.strip()):
            errors.append(f"{prefix}: command deve essere una stringa non vuota.")
        if command is None and dependencies is None:
            errors.append(f"{prefix}: specificare command oppure dependsOn.")
        args = task.get("args", [])
        if not isinstance(args, list) or not all(isinstance(arg, str) for arg in args):
            errors.append(f"{prefix}: args deve essere un array di stringhe.")

        for reference in _script_references(task):
            if not (root / reference).is_file():
                errors.append(f"{prefix}: script referenziato inesistente: {reference}.")

    for index, task, _ in normalized:
        dependencies = task.get("dependsOn")
        if dependencies is None:
            continue
        if isinstance(dependencies, str):
            dependencies = [dependencies]
        if not isinstance(dependencies, list) or not all(
            isinstance(item, str) and item.strip() for item in dependencies
        ):
            errors.append(f"{source}: tasks[{index}]: dependsOn deve essere una stringa o un array di stringhe.")
            continue
        for dependency in dependencies:
            if dependency not in labels:
                errors.append(
                    f"{source}: tasks[{index}]: dipendenza {dependency!r} non presente nello stesso documento."
                )
    return errors


def validate_workspace_document(document: Any, source: str, root: Path) -> list[str]:
    if not isinstance(document, dict):
        return [f"{source}: la radice del workspace deve essere un oggetto JSON."]
    folders = document.get("folders")
    if not isinstance(folders, list) or not folders:
        return [f"{source}: folders deve essere un array non vuoto."]
    errors: list[str] = []
    for index, folder in enumerate(folders):
        if not isinstance(folder, dict) or not any(
            isinstance(folder.get(key), str) and folder[key].strip()
            for key in ("path", "uri")
        ):
            errors.append(f"{source}: folders[{index}] deve specificare path o uri.")
    if "tasks" in document:
        errors.extend(validate_task_document(document["tasks"], f"{source} (tasks)", root))
    return errors


def validate_repository(root: Path) -> list[str]:
    root = root.resolve()
    task_file = root / ".vscode" / "tasks.json"
    if not task_file.is_file():
        return [f"{task_file}: file non trovato."]
    files = [task_file, *sorted(root.glob("*.code-workspace"))]
    errors: list[str] = []
    for path in files:
        try:
            document = load_json(path)
        except ValueError as error:
            errors.append(str(error))
            continue
        relative = path.relative_to(root).as_posix()
        if path == task_file:
            errors.extend(validate_task_document(document, relative, root))
        else:
            errors.extend(validate_workspace_document(document, relative, root))
    if not any(path.suffix == ".code-workspace" for path in files):
        errors.append("Nessun file .code-workspace trovato nella root del repository.")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Valida staticamente task.json e workspace VS Code.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    errors = validate_repository(args.root)
    if errors:
        for error in errors:
            print(f"[FAIL] {error}")
        return 1
    print("[PASS] Configurazione task e workspace VS Code valida.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
