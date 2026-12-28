#!/usr/bin/env python3
"""Validazione statica dei file task e workspace di Visual Studio Code."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".bat", ".cmd"}
PLATFORM_OVERRIDES = ("windows", "linux", "osx")
TASK_TYPES = {"process", "shell"}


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


def _task_sections(
    task: dict[str, Any], source: str, index: int, errors: list[str]
) -> list[tuple[str, dict[str, Any]]]:
    sections = [("", task)]
    for platform in PLATFORM_OVERRIDES:
        if platform not in task:
            continue
        section = task[platform]
        if not isinstance(section, dict):
            errors.append(f"{source}: tasks[{index}].{platform} deve essere un oggetto.")
            continue
        sections.append((f".{platform}", section))
    return sections


def _script_references(task: dict[str, Any]) -> list[str]:
    references: list[str] = []
    for platform in ("", *PLATFORM_OVERRIDES):
        section = task if not platform else task.get(platform, {})
        if not isinstance(section, dict):
            continue
        values = [section.get("command")]
        args = section.get("args", [])
        if isinstance(args, list):
            values.extend(args)
        for value in values:
            if not isinstance(value, str):
                continue
            normalized = value.replace("\\", "/")
            normalized = normalized.removeprefix("${workspaceFolder}/")
            normalized = normalized.removeprefix("./")
            if "${" in normalized:
                continue
            path = Path(normalized)
            if (
                normalized.startswith(("scripts/", "tools/"))
                and path.suffix.lower() in SCRIPT_SUFFIXES
            ):
                references.append(normalized)
    return references


def _document_tasks(document: Any) -> list[dict[str, Any]]:
    if not isinstance(document, dict) or not isinstance(document.get("tasks"), list):
        return []
    return [task for task in document["tasks"] if isinstance(task, dict)]


def validate_task_document(
    document: Any,
    source: str,
    root: Path,
    *,
    known_labels: set[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(document, dict):
        return [f"{source}: la radice deve essere un oggetto JSON."]
    if document.get("version") != "2.0.0":
        errors.append(f"{source}: version deve essere '2.0.0'.")
    tasks = document.get("tasks")
    if not isinstance(tasks, list):
        return errors + [f"{source}: tasks deve essere un array."]

    local_labels: set[str] = set()
    normalized: list[tuple[int, dict[str, Any]]] = []
    for index, task in enumerate(tasks):
        prefix = f"{source}: tasks[{index}]"
        if not isinstance(task, dict):
            errors.append(f"{prefix} deve essere un oggetto.")
            continue
        label = task.get("label")
        if not isinstance(label, str) or not label.strip():
            errors.append(f"{prefix}: label mancante o vuota.")
            continue
        if label in local_labels:
            errors.append(f"{prefix}: label duplicata {label!r}.")
        local_labels.add(label)
        normalized.append((index, task))

        task_type = task.get("type")
        if task_type is not None and (not isinstance(task_type, str) or task_type not in TASK_TYPES):
            errors.append(f"{prefix}: type deve essere 'process' oppure 'shell'.")
        command = task.get("command")
        dependencies = task.get("dependsOn")
        if command is not None and (not isinstance(command, str) or not command.strip()):
            errors.append(f"{prefix}: command deve essere una stringa non vuota.")

        sections = _task_sections(task, source, index, errors)
        has_platform_command = any(
            isinstance(section.get("command"), str) and section["command"].strip()
            for suffix, section in sections
            if suffix
        )
        has_command = (
            isinstance(command, str) and bool(command.strip())
        ) or has_platform_command
        if has_command and task_type is None:
            errors.append(f"{prefix}: type è obbligatorio per una task con command.")
        if not has_command and dependencies is None:
            errors.append(f"{prefix}: specificare command oppure dependsOn non vuoto.")
        depends_order = task.get("dependsOrder")
        if depends_order is not None and (
            not isinstance(depends_order, str)
            or depends_order not in ("parallel", "sequence")
        ):
            errors.append(f"{prefix}: dependsOrder deve essere 'parallel' oppure 'sequence'.")
        if depends_order is not None and dependencies is None:
            errors.append(f"{prefix}: dependsOrder richiede dependsOn.")

        for suffix, section in sections:
            section_command = section.get("command")
            if section_command is not None and (
                not isinstance(section_command, str) or not section_command.strip()
            ):
                errors.append(
                    f"{prefix}{suffix}: command deve essere una stringa non vuota."
                )
            if "args" in section and (
                not isinstance(section["args"], list)
                or not all(isinstance(arg, str) for arg in section["args"])
            ):
                errors.append(f"{prefix}{suffix}: args deve essere un array di stringhe.")
            if "options" in section and not isinstance(section["options"], dict):
                errors.append(f"{prefix}{suffix}: options deve essere un oggetto.")

        for reference in _script_references(task):
            candidate = (root / reference).resolve()
            try:
                candidate.relative_to(root.resolve())
            except ValueError:
                errors.append(
                    f"{prefix}: script referenziato esterno alla repository: {reference}."
                )
                continue
            if not candidate.is_file():
                errors.append(f"{prefix}: script referenziato inesistente: {reference}.")

    available_labels = known_labels if known_labels is not None else local_labels
    for index, task in normalized:
        dependencies = task.get("dependsOn")
        if dependencies is None:
            continue
        if isinstance(dependencies, str):
            dependencies = [dependencies]
        if not isinstance(dependencies, list) or not dependencies or not all(
            isinstance(item, str) and item.strip() for item in dependencies
        ):
            errors.append(
                f"{source}: tasks[{index}]: dependsOn deve essere una stringa "
                "o un array di stringhe non vuote."
            )
            continue
        for dependency in dependencies:
            if dependency not in available_labels:
                errors.append(
                    f"{source}: tasks[{index}]: dipendenza {dependency!r} "
                    "non presente nella configurazione VS Code."
                )
    return errors


def validate_workspace_document(
    document: Any,
    source: str,
    root: Path,
    *,
    workspace_path: Path | None = None,
    known_labels: set[str] | None = None,
) -> list[str]:
    if not isinstance(document, dict):
        return [f"{source}: la radice del workspace deve essere un oggetto JSON."]
    folders = document.get("folders")
    if not isinstance(folders, list) or not folders:
        return [f"{source}: folders deve essere un array non vuoto."]

    errors: list[str] = []
    for index, folder in enumerate(folders):
        prefix = f"{source}: folders[{index}]"
        if not isinstance(folder, dict):
            errors.append(f"{prefix} deve essere un oggetto.")
            continue
        path_value = folder.get("path")
        uri_value = folder.get("uri")
        has_path = isinstance(path_value, str) and bool(path_value.strip())
        has_uri = isinstance(uri_value, str) and bool(uri_value.strip())
        if has_path == has_uri:
            errors.append(f"{prefix} deve specificare esattamente uno tra path e uri.")
            continue
        if has_path:
            base = workspace_path.parent if workspace_path else root
            folder_path = Path(path_value)
            if not folder_path.is_absolute():
                folder_path = base / folder_path
            if not folder_path.resolve().is_dir():
                errors.append(f"{prefix}: directory workspace non trovata: {path_value!r}.")

    if "tasks" in document:
        errors.extend(
            validate_task_document(
                document["tasks"],
                f"{source} (tasks)",
                root,
                known_labels=known_labels,
            )
        )
    return errors


def validate_repository(root: Path) -> list[str]:
    root = root.resolve()
    task_file = root / ".vscode" / "tasks.json"
    if not task_file.is_file():
        return [f"{task_file}: file non trovato."]

    files = [task_file, *sorted(root.glob("*.code-workspace"))]
    loaded: list[tuple[Path, Any, str]] = []
    errors: list[str] = []
    for path in files:
        try:
            document = load_json(path)
        except ValueError as error:
            errors.append(str(error))
            continue
        kind = "tasks" if path == task_file else "workspace"
        loaded.append((path, document, kind))

    if not any(kind == "workspace" for _, _, kind in loaded):
        errors.append("Nessun file .code-workspace valido trovato nella root del repository.")

    labels_by_source: dict[str, set[str]] = {}
    for path, document, kind in loaded:
        task_document = document if kind == "tasks" else (
            document.get("tasks") if isinstance(document, dict) else None
        )
        labels = {
            task["label"]
            for task in _document_tasks(task_document)
            if isinstance(task.get("label"), str) and task["label"].strip()
        }
        labels_by_source[path.relative_to(root).as_posix()] = labels

    all_labels: set[str] = set()
    sources_by_label: dict[str, set[str]] = {}
    for source, labels in labels_by_source.items():
        all_labels.update(labels)
        for label in labels:
            sources_by_label.setdefault(label, set()).add(source)
    for label, sources in sorted(sources_by_label.items()):
        if len(sources) > 1:
            errors.append(
                f"label task duplicata tra file VS Code {sorted(sources)}: {label!r}."
            )

    for path, document, kind in loaded:
        relative = path.relative_to(root).as_posix()
        if kind == "tasks":
            errors.extend(
                validate_task_document(
                    document, relative, root, known_labels=all_labels
                )
            )
        else:
            errors.extend(
                validate_workspace_document(
                    document,
                    relative,
                    root,
                    workspace_path=path,
                    known_labels=all_labels,
                )
            )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Valida staticamente task.json e workspace VS Code."
    )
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
