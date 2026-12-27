from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    Draft202012Validator = None
    FormatChecker = None


ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = ROOT / "schemas" / "project.schema.json"
DEFAULT_CONFIG_PATH = ROOT / "project.json"

ENTITY_COLLECTIONS = {
    "product": "products",
    "component": "components",
    "repository": "repositories",
    "technology": "technologies",
    "platform": "platforms",
    "host": "hosts",
    "target": "targets",
    "artifact": "artifacts",
}

RELATION_ENDPOINTS = {
    "product_component": (("product",), "component"),
    "repository_component": (("repository",), "component"),
    "component_technology": (("component",), "technology"),
    "component_dependency": (("component",), "component"),
    "component_communication": (("component",), "component"),
    "product_target": (("product",), "target"),
    "component_target": (("component",), "target"),
    "target_platform": (("target",), "platform"),
    "host_platform": (("host",), "platform"),
    "artifact_producer": (("product", "component"), "artifact"),
    "artifact_target": (("artifact",), "target"),
}


def _register_entity(
    entity: Any,
    entity_type: str,
    id_to_type: dict[str, str],
    errors: list[str],
    location: str,
) -> None:
    if not isinstance(entity, dict):
        errors.append(f"{location}: atteso un oggetto.")
        return

    entity_id = entity.get("id")
    if not isinstance(entity_id, str) or not entity_id:
        errors.append(f"{location}.id: identificatore mancante o non valido.")
        return

    previous_type = id_to_type.get(entity_id)
    if previous_type is not None:
        errors.append(
            f"{location}.id: ID duplicato {entity_id!r} "
            f"(già usato da {previous_type})."
        )
        return

    id_to_type[entity_id] = entity_type


def validate_semantics(document: dict[str, Any]) -> list[str]:
    """Verifica i vincoli che JSON Schema non può esprimere globalmente."""
    errors: list[str] = []
    id_to_type: dict[str, str] = {}

    _register_entity(document.get("project"), "project", id_to_type, errors, "project")

    for entity_type, collection_name in ENTITY_COLLECTIONS.items():
        collection = document.get(collection_name, [])
        if not isinstance(collection, list):
            continue
        for index, entity in enumerate(collection):
            _register_entity(
                entity,
                entity_type,
                id_to_type,
                errors,
                f"{collection_name}[{index}]",
            )

    relation_keys: set[tuple[str, str, str]] = set()
    host_platform_counts: dict[str, int] = {}
    target_platform_counts: dict[str, int] = {}
    artifact_producer_counts: dict[str, int] = {}

    relations = document.get("relations", [])
    if not isinstance(relations, list):
        return errors

    for index, relation in enumerate(relations):
        if not isinstance(relation, dict):
            continue

        relation_type = relation.get("type")
        if not isinstance(relation_type, str):
            continue
        endpoint_rule = RELATION_ENDPOINTS.get(relation_type)
        if endpoint_rule is None:
            continue

        allowed_from_types, expected_to_type = endpoint_rule
        from_id = relation.get("from")
        to_id = relation.get("to")
        location = f"relations[{index}]"
        if not isinstance(from_id, str) or not isinstance(to_id, str):
            continue

        key = (relation_type, from_id, to_id)
        if key in relation_keys:
            errors.append(
                f"{location}: relazione duplicata "
                f"({relation_type}, {from_id}, {to_id})."
            )
        else:
            relation_keys.add(key)

        actual_from_type = id_to_type.get(from_id)
        actual_to_type = id_to_type.get(to_id)

        if actual_from_type is None:
            errors.append(f"{location}.from: ID inesistente {from_id!r}.")
        elif actual_from_type not in allowed_from_types:
            expected = " o ".join(allowed_from_types)
            errors.append(
                f"{location}.from: {from_id!r} è {actual_from_type}, "
                f"atteso {expected}."
            )

        if actual_to_type is None:
            errors.append(f"{location}.to: ID inesistente {to_id!r}.")
        elif actual_to_type != expected_to_type:
            errors.append(
                f"{location}.to: {to_id!r} è {actual_to_type}, "
                f"atteso {expected_to_type}."
            )

        if relation_type in {"component_dependency", "component_communication"}:
            if from_id == to_id:
                errors.append(
                    f"{location}: un componente non può essere collegato a sé stesso."
                )

        if relation_type == "host_platform":
            host_platform_counts[from_id] = host_platform_counts.get(from_id, 0) + 1

        if relation_type == "target_platform":
            target_platform_counts[from_id] = target_platform_counts.get(from_id, 0) + 1

        if relation_type == "artifact_producer":
            artifact_producer_counts[to_id] = artifact_producer_counts.get(to_id, 0) + 1

        if relation_type in {"product_target", "component_target"}:
            if relation.get("support") == "verified":
                evidence = relation.get("evidence_refs")
                if not isinstance(evidence, list) or not evidence:
                    errors.append(
                        f"{location}: support=verified richiede evidence_refs."
                    )

    targets = document.get("targets", [])
    if isinstance(targets, list):
        for target in targets:
            if isinstance(target, dict):
                target_id = target.get("id")
                if isinstance(target_id, str) and target_platform_counts.get(target_id, 0) < 1:
                    errors.append(
                        f"target {target_id!r}: deve essere associato ad almeno una Platform."
                    )

    hosts = document.get("hosts", [])
    if isinstance(hosts, list):
        for host in hosts:
            if isinstance(host, dict):
                host_id = host.get("id")
                if isinstance(host_id, str):
                    count = host_platform_counts.get(host_id, 0)
                    if count != 1:
                        errors.append(
                            f"host {host_id!r}: deve avere esattamente una relazione host_platform "
                            f"(trovate {count})."
                        )

    artifacts = document.get("artifacts", [])
    if isinstance(artifacts, list):
        for artifact in artifacts:
            if isinstance(artifact, dict):
                artifact_id = artifact.get("id")
                if isinstance(artifact_id, str) and artifact_producer_counts.get(artifact_id, 0) < 1:
                    errors.append(
                        f"artifact {artifact_id!r}: deve avere almeno un produttore."
                    )

    return errors



def validate_execution(document: dict[str, Any]) -> list[str]:
    """Valida riferimenti e vincoli della configurazione operativa v2."""
    errors: list[str] = []
    execution = document.get("execution")
    if not isinstance(execution, dict):
        return errors
    def entity_ids(collection_name: str) -> set[str]:
        collection = document.get(collection_name, [])
        if not isinstance(collection, list):
            return set()
        return {
            item.get("id")
            for item in collection
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }

    host_ids = entity_ids("hosts")
    target_ids = entity_ids("targets")
    component_ids = entity_ids("components")

    def check_hosts(values: Any, location: str) -> None:
        if isinstance(values, list):
            for index, host_id in enumerate(values):
                if not isinstance(host_id, str) or host_id not in host_ids:
                    errors.append(f"{location}[{index}]: host inesistente {host_id!r}.")

    build_layout = execution.get("build_layout", [])
    if not isinstance(build_layout, list):
        build_layout = []
    layout_pairs: set[tuple[Any, Any]] = set()
    layout_directories: set[str] = set()
    for index, item in enumerate(build_layout):
        if not isinstance(item, dict):
            continue
        host_id, target_id = item.get("host"), item.get("target")
        location = f"execution.build_layout[{index}]"
        if isinstance(host_id, str) and host_id not in host_ids:
            errors.append(f"{location}.host: host inesistente {host_id!r}.")
        if isinstance(target_id, str) and target_id not in target_ids:
            errors.append(f"{location}.target: target inesistente {target_id!r}.")
        if not isinstance(host_id, str) or not isinstance(target_id, str):
            continue
        pair = (host_id, target_id)
        if pair in layout_pairs:
            errors.append(f"{location}: configurazione build duplicata per {pair}.")
        layout_pairs.add(pair)
        directories = item.get("directories", [])
        if not isinstance(directories, list):
            directories = []
        for directory_index, directory in enumerate(directories):
            if isinstance(directory, str) and directory.strip():
                posix_path = PurePosixPath(directory)
                windows_path = PureWindowsPath(directory)
                parts = directory.split("/")
                unsafe = (
                    posix_path.is_absolute()
                    or windows_path.is_absolute()
                    or bool(windows_path.drive)
                    or bool(windows_path.root)
                    or "\\" in directory
                    or any(part in {"", ".", ".."} for part in parts)
                    or re.fullmatch(r"[A-Za-z0-9._/-]+", directory) is None
                )
                if unsafe:
                    errors.append(f"{location}.directories[{directory_index}]: percorso non relativo o non sicuro {directory!r}.")
                if directory in layout_directories:
                    errors.append(f"{location}.directories[{directory_index}]: directory build duplicata {directory!r}.")
                layout_directories.add(directory)

    host_targets = execution.get("host_targets", [])
    if not isinstance(host_targets, list):
        host_targets = []
    host_target_pairs: set[tuple[Any, Any]] = set()
    for index, item in enumerate(host_targets):
        if not isinstance(item, dict):
            continue
        host_id, target_id = item.get("host"), item.get("target")
        location = f"execution.host_targets[{index}]"
        if isinstance(host_id, str) and host_id not in host_ids:
            errors.append(f"{location}.host: host inesistente {host_id!r}.")
        if isinstance(target_id, str) and target_id not in target_ids:
            errors.append(f"{location}.target: target inesistente {target_id!r}.")
        if not isinstance(host_id, str) or not isinstance(target_id, str):
            continue
        pair = (host_id, target_id)
        if pair in host_target_pairs:
            errors.append(f"{location}: associazione Host-Target duplicata {pair}.")
        host_target_pairs.add(pair)

    for pair in layout_pairs - host_target_pairs:
        errors.append(f"execution.build_layout: associazione host-target non dichiarata in execution.host_targets: {pair}.")

    feature_ids: set[Any] = set()
    features = execution.get("features", [])
    if not isinstance(features, list):
        features = []
    for index, item in enumerate(features):
        if not isinstance(item, dict):
            continue
        feature_id = item.get("id")
        location = f"execution.features[{index}]"
        if not isinstance(feature_id, str):
            continue
        if feature_id in feature_ids:
            errors.append(f"{location}.id: feature duplicata {feature_id!r}.")
        feature_ids.add(feature_id)
        components = item.get("components", [])
        if isinstance(components, list):
            for component_index, component_id in enumerate(components):
                if isinstance(component_id, str) and component_id not in component_ids:
                    errors.append(f"{location}.components[{component_index}]: componente inesistente {component_id!r}.")

    for collection in ("operations", "toolchains"):
        ids: set[str] = set()
        entries = execution.get(collection, [])
        if not isinstance(entries, list):
            entries = []
        for index, item in enumerate(entries):
            if not isinstance(item, dict):
                continue
            item_id = item.get("id")
            location = f"execution.{collection}[{index}]"
            if not isinstance(item_id, str):
                continue
            if item_id in ids:
                errors.append(f"{location}.id: identificatore duplicato {item_id!r}.")
            ids.add(item_id)
            check_hosts(item.get("hosts"), f"{location}.hosts")

    environment = execution.get("environment")
    if isinstance(environment, dict):
        platform_config = environment.get("platform")
        if not isinstance(platform_config, dict):
            errors.append("execution.environment.platform: deve essere un oggetto.")
        else:
            def check_enabled(value: Any, location: str) -> None:
                if isinstance(value, dict):
                    if "enabled" in value and not isinstance(value["enabled"], bool):
                        errors.append(f"{location}.enabled: deve essere booleano.")
                    for key, child in value.items():
                        if key != "enabled":
                            check_enabled(child, f"{location}.{key}")
                elif isinstance(value, list):
                    for child_index, child in enumerate(value):
                        check_enabled(child, f"{location}[{child_index}]")
            check_enabled(platform_config, "execution.environment.platform")
    return errors


def validate_document(
    document: Any,
    schema: dict[str, Any],
) -> list[str]:
    if Draft202012Validator is None:
        raise RuntimeError(
            "Dipendenza mancante: installare jsonschema (vedere "
            "scripts/project-config/requirements.txt)."
        )

    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors: list[str] = []

    for error in sorted(
        validator.iter_errors(document),
        key=lambda item: tuple(str(part) for part in item.absolute_path),
    ):
        location = "$"
        for part in error.absolute_path:
            location += f"[{part}]" if isinstance(part, int) else f".{part}"
        errors.append(f"{location}: {error.message}")

    if isinstance(document, dict):
        errors.extend(validate_semantics(document))
        errors.extend(validate_execution(document))

    return errors


def resolve_config_path(path: str | Path | None = None) -> Path:
    """Risolve -c rispetto alla root del repository, senza dipendere dal cwd."""
    if path is None:
        return DEFAULT_CONFIG_PATH
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    return candidate.resolve()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Valida una configurazione di progetto Ciao-GUI."
    )
    parser.add_argument(
        "-c",
        dest="config_path",
        default=None,
        metavar="FILE",
        help="file di configurazione da validare (default: project.json nella root).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config_path = resolve_config_path(args.config_path)

    if Draft202012Validator is None:
        print(
            "FAIL: dipendenza jsonschema non installata. "
            "Installare scripts/project-config/requirements.txt.",
            file=sys.stderr,
        )
        return 2

    if not SCHEMA_PATH.is_file():
        print(f"FAIL: schema non trovato: {SCHEMA_PATH}", file=sys.stderr)
        return 2

    if not config_path.is_file():
        print(f"FAIL: configurazione non trovata: {config_path}", file=sys.stderr)
        return 2

    try:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        document = json.loads(config_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(
            f"FAIL: JSON non valido in {exc.lineno}:{exc.colno}: {exc.msg}",
            file=sys.stderr,
        )
        return 1
    except OSError as exc:
        print(f"FAIL: impossibile leggere un file: {exc}", file=sys.stderr)
        return 2

    try:
        errors = validate_document(document, schema)
    except Exception as exc:
        print(f"FAIL: errore durante la validazione: {exc}", file=sys.stderr)
        return 2

    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        print(f"Configurazione non valida: {len(errors)} errore/i.")
        return 1

    print(f"PASS: configurazione valida ({config_path}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
