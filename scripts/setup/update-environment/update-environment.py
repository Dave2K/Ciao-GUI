"""Prima fase di update-environment: caricamento e validazione della configurazione."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from tools.common.config import (
    ConfigError,
    load_params,
    parse_params_path,
    resolve_params_path,
    validate_boolean,
    validate_choice,
)

PLATFORMS = ("linux", "macos", "windows")
TARGETS = ("desktop", "web", "android")
VERSION_POLICIES = ("exact", "latest", "range")


def _validate_version(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{label} deve essere una stringa versione non vuota.")
    return value


def validate_config(config: dict[str, Any]) -> None:
    """Valida la struttura comune e le politiche di versione."""
    platform = validate_choice(config, "platform", PLATFORMS)
    if platform != "linux":
        raise ConfigError(
            f"La piattaforma {platform!r} è dichiarata ma non è ancora implementata; "
            "questa prima versione supporta soltanto linux."
        )

    targets = config.get("targets")
    if not isinstance(targets, dict):
        raise ConfigError("'targets' deve essere un oggetto JSON.")
    missing = sorted(set(TARGETS) - set(targets))
    unknown = sorted(set(targets) - set(TARGETS))
    if missing or unknown:
        details = []
        if missing:
            details.append(f"target mancanti: {', '.join(missing)}")
        if unknown:
            details.append(f"target sconosciuti: {', '.join(unknown)}")
        raise ConfigError("; ".join(details))

    executables = config.get("executables", {})
    if not isinstance(executables, dict):
        raise ConfigError("'executables' deve essere un oggetto JSON.")
    unknown_executables = sorted(set(executables) - {"rustup"})
    if unknown_executables:
        raise ConfigError("Eseguibili non riconosciuti: " + ", ".join(unknown_executables) + ".")
    for executable_name, executable in executables.items():
        label = f"executables.{executable_name}"
        if not isinstance(executable, dict):
            raise ConfigError(f"{label} deve essere un oggetto.")
        validate_boolean(executable, "enabled")
        update = executable.get("update")
        if update is not None:
            if not isinstance(update, dict):
                raise ConfigError(f"{label}.update deve essere un oggetto.")
            command = update.get("command")
            if not isinstance(command, str) or not command.strip():
                raise ConfigError(f"{label}.update.command deve essere una stringa non vuota.")
    for target_name in TARGETS:
        target = targets[target_name]
        if not isinstance(target, dict):
            raise ConfigError(f"Il target {target_name!r} deve essere un oggetto.")
        validate_boolean(target, "enabled")
        modules = target.get("modules")
        if not isinstance(modules, dict):
            raise ConfigError(f"Il target {target_name!r}: 'modules' deve essere un oggetto.")
        for module_name, module in modules.items():
            label = f"{target_name}.{module_name}"
            if not isinstance(module, dict):
                raise ConfigError(f"Il modulo {label!r} deve essere un oggetto.")
            validate_boolean(module, "enabled")
            policy = module.get("version_policy", "latest")
            if policy not in VERSION_POLICIES:
                raise ConfigError(
                    f"Politica versione non valida per {label}: {policy!r}. "
                    f"Valori ammessi: {', '.join(VERSION_POLICIES)}."
                )
            if policy == "exact":
                _validate_version(module.get("required_version"), f"{label}.required_version")
            elif policy == "range":
                has_min = module.get("min_version") is not None
                has_max = module.get("max_version") is not None
                if not has_min or not has_max:
                    raise ConfigError(
                        f"{label}: 'range' richiede entrambi min_version e max_version."
                    )
                _validate_version(module["min_version"], f"{label}.min_version")
                _validate_version(module["max_version"], f"{label}.max_version")

    checks = config.get("checks")
    if not isinstance(checks, dict):
        raise ConfigError("'checks' deve essere un oggetto JSON.")
    validate_boolean(checks, "enabled")
    for group_name, group in checks.items():
        if group_name == "enabled":
            continue
        if not isinstance(group, dict):
            raise ConfigError(f"Il gruppo diagnostico {group_name!r} deve essere un oggetto.")
        validate_boolean(group, "enabled")
        if "checks" in group and (
            not isinstance(group["checks"], list)
            or any(not isinstance(item, str) or not item for item in group["checks"])
        ):
            raise ConfigError(f"{group_name}.checks deve essere un elenco di stringhe non vuote.")


def main(argv: list[str] | None = None) -> int:
    try:
        script_dir = Path(__file__).resolve().parent
        params_path = resolve_params_path(script_dir, parse_params_path(argv))
        config = load_params(
            script_dir,
            params_path,
            allowed_keys=("platform", "targets", "checks", "executables"),
            required_keys=("platform", "targets", "checks"),
        )
        validate_config(config)
    except ConfigError as error:
        print(f"ERRORE configurazione: {error}", file=sys.stderr)
        return 2

    enabled_targets = [name for name, item in config["targets"].items() if item["enabled"]]
    print("Configurazione update-environment valida.")
    print(f"File JSON: {params_path}")
    print(f"Piattaforma: {config['platform']}")
    print(f"Target abilitati: {', '.join(enabled_targets) if enabled_targets else 'nessuno'}")
    print("La gestione delle toolchain sarà integrata nelle fasi successive.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
