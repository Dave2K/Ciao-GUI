"""Caricamento e validazione del modello multipiattaforma update-environment."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from tools.common.config import (  # noqa: E402
    ConfigError,
    load_params,
    parse_params_path,
    resolve_params_path,
    validate_boolean,
)

PLATFORMS = ("linux", "macos", "windows")


def resolve_target_order(targets: dict[str, Any]) -> tuple[str, ...]:
    """Restituisce l'ordine esplicito o quello automatico dei gruppi target."""
    if not isinstance(targets, dict):
        raise ConfigError("'targets' deve essere un oggetto JSON.")

    groups = [name for name in targets if name != "orders"]
    if not groups:
        raise ConfigError("'targets' deve contenere almeno un gruppo oltre a 'orders'.")
    if "common" in groups:
        groups.remove("common")
        groups.insert(0, "common")

    orders = targets.get("orders")
    if not isinstance(orders, list):
        raise ConfigError("'targets.orders' deve essere un elenco; usare [] per l'ordine automatico.")
    if any(not isinstance(name, str) or not name.strip() for name in orders):
        raise ConfigError("'targets.orders' può contenere soltanto nomi di gruppi non vuoti.")

    if not orders:
        return tuple(groups)

    if len(orders) != len(set(orders)):
        raise ConfigError("'targets.orders' contiene gruppi duplicati.")

    unknown = [name for name in orders if name not in groups]
    if unknown:
        raise ConfigError(
            "Gruppi non riconosciuti in 'targets.orders': " + ", ".join(unknown) + "."
        )

    missing = [name for name in groups if name not in orders]
    if missing:
        raise ConfigError(
            "Gruppi non inclusi in 'targets.orders': " + ", ".join(missing) + "."
        )

    if "common" in groups and orders[0] != "common":
        raise ConfigError("'common' deve essere il primo gruppo in 'targets.orders'.")

    return tuple(orders)


def validate_config(config: dict[str, Any]) -> dict[str, tuple[str, ...]]:
    """Valida la struttura multipiattaforma e restituisce gli ordini risolti."""
    platform_config = config.get("platform")
    if not isinstance(platform_config, dict):
        raise ConfigError("'platform' deve essere un oggetto JSON.")

    unknown_platforms = sorted(set(platform_config) - set(PLATFORMS))
    if unknown_platforms:
        raise ConfigError("Piattaforme non riconosciute: " + ", ".join(unknown_platforms) + ".")

    if not platform_config:
        raise ConfigError("'platform' deve contenere almeno una piattaforma.")

    resolved: dict[str, tuple[str, ...]] = {}
    for platform_name, platform in platform_config.items():
        label = f"platform.{platform_name}"
        if not isinstance(platform, dict):
            raise ConfigError(f"{label} deve essere un oggetto JSON.")
        validate_boolean(platform, "enabled")

        targets = platform.get("targets")
        order = resolve_target_order(targets)
        resolved[platform_name] = order

        for target_name in order:
            target = targets[target_name]
            if not isinstance(target, dict):
                raise ConfigError(f"{label}.targets.{target_name} deve essere un oggetto JSON.")
            if "enabled" in target:
                validate_boolean(target, "enabled")
            modules = target.get("modules")
            if modules is not None and not isinstance(modules, dict):
                raise ConfigError(
                    f"{label}.targets.{target_name}.modules deve essere un oggetto JSON."
                )
            if isinstance(modules, dict) and "orders" in modules:
                module_orders = modules["orders"]
                if not isinstance(module_orders, list) or any(
                    not isinstance(name, str) or not name.strip() for name in module_orders
                ):
                    raise ConfigError(
                        f"{label}.targets.{target_name}.modules.orders "
                        "deve essere un elenco di nomi non vuoti."
                    )
                unknown_modules = [name for name in module_orders if name not in modules]
                if unknown_modules:
                    raise ConfigError(
                        f"Moduli non riconosciuti in {label}.targets.{target_name}.modules.orders: "
                        + ", ".join(unknown_modules) + "."
                    )
                if len(module_orders) != len(set(module_orders)):
                    raise ConfigError(
                        f"{label}.targets.{target_name}.modules.orders contiene duplicati."
                    )

    return resolved


def main(argv: list[str] | None = None) -> int:
    try:
        script_dir = Path(__file__).resolve().parent
        params_path = resolve_params_path(script_dir, parse_params_path(argv))
        config = load_params(
            script_dir,
            params_path,
            allowed_keys=("platform",),
            required_keys=("platform",),
        )
        resolved_orders = validate_config(config)
    except ConfigError as error:
        print(f"ERRORE configurazione: {error}", file=sys.stderr)
        return 2

    print("Configurazione update-environment valida.")
    print(f"File JSON: {params_path}")
    for platform_name, order in resolved_orders.items():
        print(f"Ordine {platform_name}: {', '.join(order)}")
    print("La gestione delle toolchain sarà integrata nelle fasi successive.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
