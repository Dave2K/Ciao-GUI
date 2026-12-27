"""Esporta la configurazione ambiente Windows tramite il lettore comune.

Il bridge permette agli script PowerShell legacy di consumare project.json
senza duplicare parsing, risoluzione di -c o gestione delle chiavi JSON.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError,
    add_config_argument,
    load_project_config,
)


class EnvironmentConfigError(ValueError):
    """Configurazione ambiente Windows assente o incompatibile."""


def _object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise EnvironmentConfigError(f"{label} deve essere un oggetto.")
    return value


def _required(mapping: dict[str, Any], key: str, label: str) -> Any:
    if key not in mapping:
        raise EnvironmentConfigError(f"{label}.{key} mancante.")
    return mapping[key]


def _string(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise EnvironmentConfigError(f"{label} deve essere una stringa non vuota.")
    return value


def _boolean(value: Any, label: str) -> bool:
    if not isinstance(value, bool):
        raise EnvironmentConfigError(f"{label} deve essere booleano.")
    return value


def _version(value: Any, label: str) -> str:
    version = _string(value, label)
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise EnvironmentConfigError(f"{label} deve avere formato MAJOR.MINOR.PATCH.")
    return version


def _string_list(value: Any, label: str) -> list[str]:
    if not isinstance(value, list) or not value or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise EnvironmentConfigError(f"{label} deve essere un elenco non vuoto di stringhe.")
    return value


def select_windows_environment(document: dict[str, Any]) -> dict[str, Any]:
    execution = _object(document.get("execution"), "execution")
    environment = _object(_required(execution, "environment", "execution"), "execution.environment")
    platforms = _object(_required(environment, "platform", "execution.environment"), "execution.environment.platform")
    windows = _object(_required(platforms, "windows", "execution.environment.platform"), "execution.environment.platform.windows")
    _boolean(_required(windows, "enabled", "platform.windows"), "platform.windows.enabled")
    shared = _object(_required(environment, "shared", "execution.environment"), "execution.environment.shared")
    targets = _object(_required(windows, "targets", "platform.windows"), "platform.windows.targets")

    common = _object(_required(targets, "common", "platform.windows.targets"), "platform.windows.targets.common")
    _boolean(_required(common, "enabled", "platform.windows.targets.common"), "platform.windows.targets.common.enabled")
    common_modules = _object(_required(common, "modules", "platform.windows.targets.common"), "platform.windows.targets.common.modules")
    rust = _object(_required(common_modules, "rust", "windows.common.modules"), "windows.common.modules.rust")
    rust_update = _object(_required(rust, "update", "windows.common.modules.rust"), "windows.common.modules.rust.update")
    _version(_required(rust, "minimum_version", "windows.common.modules.rust"), "windows.common.modules.rust.minimum_version")
    _string(_required(rust, "toolchain", "windows.common.modules.rust"), "windows.common.modules.rust.toolchain")
    _string_list(_required(rust_update, "commands", "windows.common.modules.rust.update"), "windows.common.modules.rust.update.commands")
    _string_list(_required(rust_update, "components", "windows.common.modules.rust.update"), "windows.common.modules.rust.update.components")
    _string_list(_required(rust_update, "targets", "windows.common.modules.rust.update"), "windows.common.modules.rust.update.targets")

    python = _object(_required(common_modules, "python", "windows.common.modules"), "windows.common.modules.python")
    _version(_required(python, "minimum_version", "windows.common.modules.python"), "windows.common.modules.python.minimum_version")
    for key in ("package_manager", "package_id", "install_scope"):
        _string(_required(python, key, "windows.common.modules.python"), f"windows.common.modules.python.{key}")
    if python["package_manager"] != "winget":
        raise EnvironmentConfigError("windows.common.modules.python.package_manager deve essere winget.")
    if not isinstance(_required(python, "update", "windows.common.modules.python"), bool):
        raise EnvironmentConfigError("windows.common.modules.python.update deve essere booleano.")

    git = _object(_required(common_modules, "git", "windows.common.modules"), "windows.common.modules.git")
    for key in ("package_manager", "package_id"):
        _string(_required(git, key, "windows.common.modules.git"), f"windows.common.modules.git.{key}")
    if git["package_manager"] != "winget":
        raise EnvironmentConfigError("windows.common.modules.git.package_manager deve essere winget.")
    requirements = _object(
        _required(common_modules, "requirements", "windows.common.modules"),
        "windows.common.modules.requirements",
    )
    _string(_required(requirements, "powershell_minimum_version", "windows.common.modules.requirements"), "windows.common.modules.requirements.powershell_minimum_version")
    _string(_required(requirements, "cargo_validation_command", "windows.common.modules.requirements"), "windows.common.modules.requirements.cargo_validation_command")
    _string_list(_required(requirements, "required_files", "windows.common.modules.requirements"), "windows.common.modules.requirements.required_files")
    if not isinstance(_required(requirements, "repository_root_required", "windows.common.modules.requirements"), bool):
        raise EnvironmentConfigError("windows.common.modules.requirements.repository_root_required deve essere booleano.")
    for key in ("install_if_missing", "update"):
        if not isinstance(_required(git, key, "windows.common.modules.git"), bool):
            raise EnvironmentConfigError(f"windows.common.modules.git.{key} deve essere booleano.")

    vscode = _object(_required(common_modules, "vscode", "windows.common.modules"), "windows.common.modules.vscode")
    for key in ("compare_marketplace_versions", "install_missing", "update_outdated"):
        if not isinstance(_required(vscode, key, "windows.common.modules.vscode"), bool):
            raise EnvironmentConfigError(f"windows.common.modules.vscode.{key} deve essere booleano.")
    _string_list(_required(shared, "vscode_extensions", "execution.environment.shared"), "execution.environment.shared.vscode_extensions")

    desktop = _object(_required(targets, "desktop", "platform.windows.targets"), "platform.windows.targets.desktop")
    _boolean(_required(desktop, "enabled", "platform.windows.targets.desktop"), "platform.windows.targets.desktop.enabled")
    desktop_modules = _object(_required(desktop, "modules", "windows.desktop"), "windows.desktop.modules")
    visual_studio = _object(_required(desktop_modules, "visual_studio", "windows.desktop.modules"), "windows.desktop.modules.visual_studio")
    for key in ("product_id", "installer"):
        _string(_required(visual_studio, key, "windows.desktop.visual_studio"), f"windows.desktop.visual_studio.{key}")
    _boolean(_required(visual_studio, "update_existing_instances", "windows.desktop.visual_studio"), "windows.desktop.visual_studio.update_existing_instances")
    windows_sdk = _object(_required(visual_studio, "windows_sdk", "windows.desktop.visual_studio"), "windows.desktop.visual_studio.windows_sdk")
    _boolean(_required(windows_sdk, "required", "windows.desktop.visual_studio.windows_sdk"), "windows.desktop.visual_studio.windows_sdk.required")
    for key in ("verification_path", "installation_managed_by"):
        _string(_required(windows_sdk, key, "windows.desktop.visual_studio.windows_sdk"), f"windows.desktop.visual_studio.windows_sdk.{key}")
    _string_list(_required(visual_studio, "required_components", "windows.desktop.visual_studio"), "windows.desktop.visual_studio.required_components")
    _string_list(_required(visual_studio, "update_arguments", "windows.desktop.visual_studio"), "windows.desktop.visual_studio.update_arguments")

    web = _object(_required(targets, "web", "platform.windows.targets"), "platform.windows.targets.web")
    _boolean(_required(web, "enabled", "platform.windows.targets.web"), "platform.windows.targets.web.enabled")
    web_modules = _object(_required(web, "modules", "windows.web"), "windows.web.modules")
    trunk = _object(_required(web_modules, "trunk", "windows.web.modules"), "windows.web.modules.trunk")
    _string(_required(trunk, "version", "windows.web.trunk"), "windows.web.trunk.version")
    _version(_required(trunk, "minimum_version", "windows.web.trunk"), "windows.web.trunk.minimum_version")
    trunk_install = _object(_required(trunk, "install", "windows.web.trunk"), "windows.web.trunk.install")
    _string(_required(trunk_install, "command", "windows.web.trunk.install"), "windows.web.trunk.install.command")

    playwright = _object(_required(web_modules, "playwright", "windows.web.modules"), "windows.web.modules.playwright")
    _version(_required(playwright, "python_minimum_version", "windows.web.playwright"), "windows.web.playwright.python_minimum_version")
    for key in ("package", "package_manager", "browser_path", "install_command"):
        _string(_required(playwright, key, "windows.web.playwright"), f"windows.web.playwright.{key}")
    if playwright["package_manager"] != "python -m pip":
        raise EnvironmentConfigError("windows.web.playwright.package_manager deve essere 'python -m pip'.")
    if playwright["python_minimum_version"] != python["minimum_version"]:
        raise EnvironmentConfigError("Il requisito Python di Playwright deve coincidere con quello del modulo Python Windows.")
    for key in ("update_commands", "browsers", "browser_components", "verify_commands"):
        _string_list(_required(playwright, key, "windows.web.playwright"), f"windows.web.playwright.{key}")
    _boolean(_required(playwright, "enabled", "windows.web.playwright"), "windows.web.playwright.enabled")
    _boolean(_required(playwright, "verify_installed_revisions", "windows.web.playwright"), "windows.web.playwright.verify_installed_revisions")
    if any(f"python -m pip" not in command for command in playwright["update_commands"]):
        raise EnvironmentConfigError("windows.web.playwright.update_commands deve usare il package manager configurato.")
    if not any(playwright["package"] in command for command in playwright["update_commands"]):
        raise EnvironmentConfigError("windows.web.playwright.update_commands deve aggiornare il package configurato.")
    if any(browser not in playwright["install_command"] for browser in playwright["browsers"]):
        raise EnvironmentConfigError("windows.web.playwright.install_command deve includere tutti i browser configurati.")
    if any(not isinstance(component, str) or not component.strip() for component in playwright["browser_components"]):
        raise EnvironmentConfigError("windows.web.playwright.browser_components contiene valori non validi.")

    return {"platform": windows, "shared": shared}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Esporta la configurazione ambiente Windows.")
    add_config_argument(parser)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        document = load_project_config(ROOT, args.config_path)
        selected = select_windows_environment(document)
    except (ProjectConfigError, EnvironmentConfigError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 2
    print(json.dumps(selected, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
