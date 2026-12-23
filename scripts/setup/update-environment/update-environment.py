"""Selezione e visualizzazione della configurazione update-environment."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from typing import Any
REPOSITORY_ROOT = Path(__file__).resolve().parents[3]
if str(REPOSITORY_ROOT) not in sys.path: sys.path.insert(0, str(REPOSITORY_ROOT))
from tools.common.config import ConfigError, load_params, resolve_params_path, validate_boolean  # noqa: E402
PLATFORMS = ("linux", "macos", "windows")

def resolve_target_order(targets: dict[str, Any]) -> tuple[str, ...]:
    if not isinstance(targets, dict): raise ConfigError("'targets' deve essere un oggetto JSON.")
    groups = [name for name in targets if name != "orders"]
    if not groups: raise ConfigError("'targets' deve contenere almeno un gruppo oltre a 'orders'.")
    if "common" in groups: groups.remove("common"); groups.insert(0, "common")
    orders = targets.get("orders")
    if not isinstance(orders, list): raise ConfigError("'targets.orders' deve essere un elenco; usare [] per l'ordine automatico.")
    if any(not isinstance(n, str) or not n.strip() for n in orders): raise ConfigError("'targets.orders' può contenere soltanto nomi di gruppi non vuoti.")
    if not orders: return tuple(groups)
    if len(orders) != len(set(orders)): raise ConfigError("'targets.orders' contiene gruppi duplicati.")
    unknown = [n for n in orders if n not in groups]
    if unknown: raise ConfigError("Gruppi non riconosciuti in 'targets.orders': " + ", ".join(unknown) + ".")
    missing = [n for n in groups if n not in orders]
    if missing: raise ConfigError("Gruppi non inclusi in 'targets.orders': " + ", ".join(missing) + ".")
    if "common" in groups and orders[0] != "common": raise ConfigError("'common' deve essere il primo gruppo in 'targets.orders'.")
    return tuple(orders)

def validate_enabled_flags(value: Any, label: str) -> None:
    if isinstance(value, dict):
        if "enabled" in value: validate_boolean(value, "enabled")
        for key, child in value.items():
            if key != "enabled": validate_enabled_flags(child, f"{label}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value): validate_enabled_flags(child, f"{label}[{index}]")

def resolve_module_order(modules: dict[str, Any], label: str) -> tuple[str, ...]:
    available = [name for name in modules if name != "orders"]
    names = modules["orders"]
    if not isinstance(names, list) or any(not isinstance(name, str) or not name.strip() for name in names):
        raise ConfigError(f"{label}.orders deve essere un elenco di nomi non vuoti.")
    if not names:
        return tuple(available)
    if len(names) != len(set(names)):
        raise ConfigError(f"{label}.orders contiene moduli duplicati.")
    unknown = [name for name in names if name not in available]
    if unknown:
        raise ConfigError(f"Moduli non riconosciuti in {label}.orders: " + ", ".join(unknown) + ".")
    return tuple(names)

def validate_config(config: dict[str, Any]) -> dict[str, dict[str, tuple[str, ...]]]:
    platforms = config.get("platform")
    if not isinstance(platforms, dict): raise ConfigError("'platform' deve essere un oggetto JSON.")
    unknown = sorted(set(platforms) - set(PLATFORMS))
    if unknown: raise ConfigError("Piattaforme non riconosciute: " + ", ".join(unknown) + ".")
    if not platforms: raise ConfigError("'platform' deve contenere almeno una piattaforma.")
    resolved: dict[str, dict[str, tuple[str, ...]]] = {}
    for platform_name, platform in platforms.items():
        label = f"platform.{platform_name}"
        if not isinstance(platform, dict): raise ConfigError(f"{label} deve essere un oggetto JSON.")
        validate_boolean(platform, "enabled")
        targets = platform.get("targets")
        target_order = resolve_target_order(targets)
        resolved[platform_name] = {}
        for target_name in target_order:
            target = targets[target_name]; target_label = f"{label}.targets.{target_name}"
            if not isinstance(target, dict): raise ConfigError(f"{target_label} deve essere un oggetto JSON.")
            if "enabled" in target: validate_boolean(target, "enabled")
            modules = target.get("modules")
            if not isinstance(modules, dict): raise ConfigError(f"{target_label}.modules deve essere un oggetto JSON.")
            if "orders" not in modules: raise ConfigError(f"{target_label}.modules.orders è obbligatorio.")
            names = resolve_module_order(modules, f"{target_label}.modules")
            resolved[platform_name][target_name] = names
            for name in names:
                module = modules[name]
                if not isinstance(module, dict): raise ConfigError(f"{target_label}.modules.{name} deve essere un oggetto JSON.")
                validate_enabled_flags(module, f"{target_label}.modules.{name}")
    return resolved

def filter_disabled(value: Any) -> Any:
    if isinstance(value, dict):
        if value.get("enabled") is False: return None
        return {key: filtered for key, child in value.items() if key != "enabled" if (filtered := filter_disabled(child)) is not None}
    if isinstance(value, list): return [filtered for child in value if (filtered := filter_disabled(child)) is not None]
    return value

def select_modules(config: dict[str, Any], orders: dict[str, dict[str, tuple[str, ...]]], platform_name: str, target_names: list[str]):
    platform = config["platform"].get(platform_name)
    if platform is None: raise ConfigError(f"Piattaforma non riconosciuta: {platform_name}.")
    if not target_names: raise ConfigError("Specificare almeno un target.")
    if len(target_names) != len(set(target_names)):
        raise ConfigError("--target contiene target duplicati.")
    unknown = [name for name in target_names if name not in orders[platform_name]]
    if unknown:
        label = "Target non riconosciuto" if len(target_names) == 1 else "Target non riconosciuti"
        raise ConfigError(f"{label} per {platform_name}: " + ", ".join(unknown) + ".")
    if not platform["enabled"]: return f"Piattaforma {platform_name} disabilitata; nessun aggiornamento selezionato.", []
    targets = platform["targets"]
    active_targets = [
        name for name in target_names
        if targets[name].get("enabled", True)
    ]
    groups = ["common"] if any(name != "common" for name in active_targets) and "common" in orders[platform_name] else []
    groups.extend(name for name in target_names if name != "common" and targets[name].get("enabled", True))
    if "common" in active_targets and not groups:
        groups.append("common")
    selected = []
    skipped = [
        f"Target {name} disabilitato"
        for name in target_names
        if not targets[name].get("enabled", True)
    ]
    for group_name in groups:
        group = targets[group_name]
        modules = group["modules"]
        for name in orders[platform_name][group_name]:
            module = modules[name]
            if module.get("enabled", True): selected.append((group_name, name, module))
    return ("; ".join(skipped) + "; " if skipped else None), selected

def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Seleziona e visualizza gli aggiornamenti Ciao-GUI.")
    parser.add_argument("--platform", required=True, choices=PLATFORMS)
    parser.add_argument("--target", required=True, nargs="+", metavar="TARGET")
    parser.add_argument("-path", dest="params_path", metavar="FILE")
    parser.add_argument("--silent", action="store_true")
    return parser.parse_args(argv)

def main(argv: list[str] | None = None) -> int:
    args = parse_arguments(argv)
    try:
        script_dir = Path(__file__).resolve().parent
        params_path = resolve_params_path(script_dir, args.params_path)
        config = load_params(script_dir, params_path, allowed_keys=("platform",), required_keys=("platform",))
        orders = validate_config(config)
        message, selected = select_modules(config, orders, args.platform, args.target)
    except ConfigError as error:
        print(f"ERRORE configurazione: {error}", file=sys.stderr); return 2
    if args.silent: return 0
    if message and not selected: print(message + "nessun aggiornamento selezionato."); return 0
    print(f"Piattaforma: {args.platform}"); print("Target: " + ", ".join(args.target))
    if message: print("Target saltati: " + message.rstrip("; "))
    if not selected: print("Nessun modulo abilitato da visualizzare."); return 0
    print("Moduli abilitati selezionati:")
    for group_name, module_name, module in selected:
        print(f"- {group_name}/{module_name}")
        details = filter_disabled(module)
        if details:
            for line in json.dumps(details, ensure_ascii=False, indent=2).splitlines(): print(f"  {line}")
    print("Modalità di sola visualizzazione: nessuna installazione o modifica è stata eseguita.")
    return 0

if __name__ == "__main__": raise SystemExit(main())
