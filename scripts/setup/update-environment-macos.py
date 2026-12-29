#!/usr/bin/env python3
"""Verifica e aggiorna i componenti dell'ambiente host macOS di Ciao-GUI.

Gli aggiornamenti sono limitati agli strumenti gestiti dal progetto. Lo script
non esegue aggiornamenti generali di macOS, Xcode o di tutti i pacchetti
Homebrew; prepara anche il virtualenv Playwright Web E2E e non gestisce toolchain Linux/Android.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Sequence
from urllib.request import Request, urlopen

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from tools.common.project_config import ProjectConfigError, add_config_argument, load_project_config

MARKETPLACE_URL = "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery"


class UpdateEnvironmentError(RuntimeError):
    """Errore controllato nella verifica o nell'aggiornamento dell'ambiente."""


class Reporter:
    """Riepilogo essenziale; --verbose aggiunge l'output completo dei comandi."""

    def __init__(self, *, output: Callable[[str], object] = print, verbose: bool = False):
        self.output = output
        self.verbose = verbose
        self.passed = 0
        self.warnings = 0
        self.errors = 0

    def section(self, title: str) -> None:
        self.output(f"\n==== {title} ====")

    def ok(self, message: str) -> None:
        self.passed += 1
        self.output(f"[OK] {message}")

    def warn(self, message: str) -> None:
        self.warnings += 1
        self.output(f"[AVVISO] {message}")

    def fail(self, message: str) -> None:
        self.errors += 1
        self.output(f"[ERRORE] {message}")

    def command_output(self, result: subprocess.CompletedProcess[str]) -> None:
        if not self.verbose:
            return
        output = "\n".join(
            part.strip("\n")
            for part in (result.stdout or "", result.stderr or "")
            if part.strip()
        )
        if output:
            self.output(output)

    def summary(self) -> None:
        self.output(
            f"OK: {self.passed} | Avvisi: {self.warnings} | Errori: {self.errors}"
        )


def _output(result: subprocess.CompletedProcess[str]) -> str:
    return "\n".join(
        part.strip()
        for part in (result.stdout or "", result.stderr or "")
        if part and part.strip()
    )


def run_optional_command(
    command: Sequence[str],
    *,
    cwd: Path,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
) -> subprocess.CompletedProcess[str]:
    """Esegue un comando senza sollevare eccezioni per exit code o comando assente."""
    execute = runner or subprocess.run
    args = list(command)
    try:
        return execute(
            args,
            cwd=cwd,
            text=True,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        return subprocess.CompletedProcess(args, 127, "", str(error))


def run_required_command(
    command: Sequence[str],
    *,
    cwd: Path,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    label: str,
) -> subprocess.CompletedProcess[str]:
    """Esegue un comando obbligatorio e restituisce un errore diagnostico controllato."""
    result = run_optional_command(command, cwd=cwd, runner=runner)
    if result.returncode != 0:
        details = _output(result) or "nessun dettaglio restituito"
        raise UpdateEnvironmentError(
            f"{label} non riuscito (exit {result.returncode}): {details}"
        )
    return result


def repository_root(
    script_file: str | Path,
    *,
    which: Callable[[str], str | None] | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
) -> Path:
    """Risoluzione rigorosa della root, senza affidarsi alla directory corrente."""
    script_path = Path(script_file).resolve()
    try:
        root = script_path.parents[2]
    except IndexError as error:
        raise UpdateEnvironmentError(
            "Impossibile determinare la root del repository dallo script."
        ) from error
    if root.name != "Ciao-GUI":
        raise UpdateEnvironmentError(f"Root repository inattesa: {root}")
    if not (root / "Cargo.toml").is_file() or not (root / "Cargo.lock").is_file():
        raise UpdateEnvironmentError("Cargo.toml o Cargo.lock non trovato nella root.")
    find = which or shutil.which
    git = find("git")
    if not git:
        raise UpdateEnvironmentError("Git non è installato o non è nel PATH.")
    result = run_optional_command(
        [git, "-C", str(root), "rev-parse", "--show-toplevel"],
        cwd=root,
        runner=runner,
    )
    if result.returncode != 0:
        raise UpdateEnvironmentError(
            f"La directory non appartiene a un repository Git: {root}"
        )
    try:
        git_root = Path((result.stdout or "").strip()).resolve()
    except OSError as error:
        raise UpdateEnvironmentError(
            f"Impossibile risolvere la root Git: {error}"
        ) from error
    if git_root != root:
        raise UpdateEnvironmentError(
            f"La directory dello script non coincide con la root Git: {git_root}"
        )
    return root


def parse_version(value: str | None) -> tuple[int, int, int] | None:
    """Estrae una versione numerica major.minor.patch da output di strumenti."""
    if not value:
        return None
    match = re.search(r"(?<![0-9])(\d+)\.(\d+)\.(\d+)(?![0-9])", value)
    if not match:
        return None
    return tuple(int(part) for part in match.groups())


def version_at_least(installed: str | None, required: str | None) -> bool:
    current = parse_version(installed)
    minimum = parse_version(required)
    return current is not None and minimum is not None and current >= minimum



def ios_rust_targets(architecture: str, configured: Any) -> tuple[str, str]:
    """Seleziona device e simulatore dalle mappe target dichiarate in project.json."""
    if not isinstance(configured, dict):
        raise UpdateEnvironmentError("macOS ios.rust.targets non valido.")
    device = configured.get("device")
    simulators = configured.get("simulator")
    architecture_key = "aarch64" if architecture in ("arm64", "aarch64") else architecture
    simulator = simulators.get(architecture_key) if isinstance(simulators, dict) else None
    if not all(isinstance(value, str) and value.strip() for value in (device, simulator)):
        raise UpdateEnvironmentError(
            f"Target Rust iOS non dichiarati per l'architettura macOS {architecture}."
        )
    return simulator, device


def macos_environment_settings(
    project_document: dict[str, Any], architecture: str
) -> dict[str, Any]:
    """Deriva inventario e policy macOS dai soli moduli abilitati in project.json."""
    execution = project_document.get("execution")
    environment = execution.get("environment") if isinstance(execution, dict) else None
    if not isinstance(environment, dict):
        raise UpdateEnvironmentError("execution.environment mancante o non valido in project.json.")
    shared = environment.get("shared")
    extensions = shared.get("vscode_extensions") if isinstance(shared, dict) else None
    if not isinstance(extensions, list) or not extensions or not all(
        isinstance(item, str) and item.strip() for item in extensions
    ):
        raise UpdateEnvironmentError("execution.environment.shared.vscode_extensions non valido.")

    platforms = environment.get("platform")
    platform_config = platforms.get("macos") if isinstance(platforms, dict) else None
    targets = platform_config.get("targets") if isinstance(platform_config, dict) else None
    if not isinstance(targets, dict) or platform_config.get("enabled", True) is False:
        raise UpdateEnvironmentError("Configurazione macOS disabilitata o non valida in project.json.")
    target_order = targets.get("orders")
    if not isinstance(target_order, list) or not target_order or not all(
        isinstance(item, str) and item.strip() for item in target_order
    ):
        raise UpdateEnvironmentError("macOS.targets.orders non valido.")

    formulas: dict[str, dict[str, Any]] = {}
    homebrew_update_command = None
    rust_commands: list[str] = []
    rust_components: list[str] = []
    rust_targets: list[str] = []
    trunk_config = None
    playwright_config = None

    for target_name in target_order:
        target = targets.get(target_name)
        if not isinstance(target, dict) or target.get("enabled", True) is False:
            continue
        modules = target.get("modules")
        if not isinstance(modules, dict):
            raise UpdateEnvironmentError(f"macOS target {target_name}.modules non valido.")
        module_order = modules.get("orders", [])
        if not isinstance(module_order, list):
            raise UpdateEnvironmentError(f"macOS target {target_name}.modules.orders non valido.")

        for module_name in module_order:
            module = modules.get(module_name)
            if not isinstance(module, dict) or module.get("enabled", True) is False:
                continue
            if module_name == "homebrew":
                declared = module.get("formulas")
                if not isinstance(declared, list):
                    raise UpdateEnvironmentError(f"macOS {target_name}.homebrew.formulas non valido.")
                for formula in declared:
                    if not isinstance(formula, str) or not formula.strip():
                        raise UpdateEnvironmentError("Formula Homebrew non valida in project.json.")
                    policy = module.get(formula, {})
                    if not isinstance(policy, dict):
                        raise UpdateEnvironmentError(f"Policy Homebrew non valida per {formula}.")
                    formulas[formula] = policy
                if target_name == "common":
                    homebrew_update_command = module.get("update_command")
            elif module_name == "rust" and target_name == "common":
                update = module.get("update")
                if not isinstance(update, dict):
                    raise UpdateEnvironmentError("macOS common.rust.update mancante o non valido.")
                commands = update.get("commands")
                components = update.get("components")
                if not isinstance(commands, list) or not commands or not all(
                    isinstance(item, str) and item.strip() for item in commands
                ):
                    raise UpdateEnvironmentError("macOS common.rust.update.commands non valido.")
                if not isinstance(components, list) or not all(
                    isinstance(item, str) and item.strip() for item in components
                ):
                    raise UpdateEnvironmentError("macOS common.rust.update.components non valido.")
                rust_commands.extend(commands)
                rust_components.extend(components)
            elif module_name == "rust" and target_name == "web":
                declared = module.get("targets")
                if not isinstance(declared, list) or not all(
                    isinstance(item, str) and item.strip() for item in declared
                ):
                    raise UpdateEnvironmentError("macOS web.rust.targets non valido.")
                rust_targets.extend(declared)
            elif module_name == "rust" and target_name == "ios":
                rust_targets.extend(ios_rust_targets(architecture, module.get("targets")))
            elif module_name == "cargo" and target_name == "web":
                trunk_config = module.get("trunk")

        if target_name == "web":
            playwright = modules.get("playwright")
            if isinstance(playwright, dict) and playwright.get("enabled", True):
                playwright_config = playwright
                formula = playwright.get("python_formula")
                if not isinstance(formula, str) or not formula.strip():
                    raise UpdateEnvironmentError("macOS web.playwright.python_formula non valido.")
                formulas.setdefault(formula, {})

    if not formulas:
        raise UpdateEnvironmentError("Nessuna formula Homebrew abilitata dichiarata per macOS.")
    if not isinstance(homebrew_update_command, str) or not homebrew_update_command.strip():
        raise UpdateEnvironmentError("macOS common.homebrew.update_command mancante.")
    if not rust_commands or not rust_components:
        raise UpdateEnvironmentError("Le dichiarazioni comuni Rust macOS sono incomplete.")
    if not isinstance(trunk_config, dict):
        raise UpdateEnvironmentError("macOS web.cargo.trunk mancante o non valido.")
    trunk_install = trunk_config.get("install")
    trunk_command = trunk_install.get("command") if isinstance(trunk_install, dict) else None
    if not isinstance(trunk_command, str) or not trunk_command.strip():
        raise UpdateEnvironmentError("macOS web.cargo.trunk.install.command mancante.")

    return {
        "formulas": formulas,
        "homebrew_update_command": homebrew_update_command,
        "rust_commands": tuple(dict.fromkeys(rust_commands)),
        "rust_components": tuple(dict.fromkeys(rust_components)),
        "rust_targets": tuple(dict.fromkeys(rust_targets)),
        "trunk": trunk_config,
        "trunk_install_command": trunk_command,
        "playwright": playwright_config,
        "extensions": tuple(dict.fromkeys(extensions)),
    }


def workspace_rust_minimum(root: Path) -> str:
    """Legge la MSRV dalla sezione workspace.package di Cargo.toml."""
    manifest = root / "Cargo.toml"
    try:
        content = manifest.read_text(encoding="utf-8")
    except OSError as error:
        raise UpdateEnvironmentError(f"Impossibile leggere {manifest}: {error}") from error
    section = re.search(r"(?ms)^\[workspace\.package\]\s*(.*?)(?=^\[|\Z)", content)
    version = re.search(
        r'(?m)^rust-version\s*=\s*"([^"]+)"\s*$',
        section.group(1),
    ) if section else None
    if version and parse_version(version.group(1)) is None:
        short_version = re.fullmatch(r"(\d+\.\d+)", version.group(1))
        if short_version:
            return short_version.group(1) + ".0"
    if not version or parse_version(version.group(1)) is None:
        raise UpdateEnvironmentError("rust-version non dichiarata in [workspace.package] di Cargo.toml.")
    return version.group(1)


def brew_formula_command(
    formula: str,
    *,
    installed: bool,
    architecture: str,
    formula_policy: dict[str, Any] | None = None,
    brew: str = "brew",
) -> list[str]:
    """Costruisce install/upgrade applicando solo le policy della formula dichiarate."""
    command = [brew, "upgrade" if installed else "install"]
    policy = formula_policy or {}
    source_architectures = policy.get("build_from_source_on", [])
    if isinstance(source_architectures, str):
        source_architectures = [source_architectures]
    if not isinstance(source_architectures, list) or not all(
        isinstance(item, str) and item.strip() for item in source_architectures
    ):
        raise UpdateEnvironmentError(f"build_from_source_on non valido per {formula}.")
    if architecture in source_architectures:
        command.append("--build-from-source")
    command.extend(["--formula", formula])
    return command


def extension_install_command(
    extension: str,
    installed_version: str | None,
    marketplace_version: str | None,
) -> list[str] | None:
    """Installa un'estensione mancante o aggiorna solo una versione superata."""
    if installed_version is None:
        suffix = f"@{marketplace_version}" if marketplace_version else ""
        return ["code", "--install-extension", f"{extension}{suffix}"]
    if marketplace_version is None:
        return None
    current = parse_version(installed_version)
    latest = parse_version(marketplace_version)
    if current is None or latest is None or current >= latest:
        return None
    return ["code", "--install-extension", f"{extension}@{marketplace_version}"]



def marketplace_versions(extensions: Sequence[str]) -> dict[str, str]:
    """Legge dal Marketplace soltanto gli ID e le versioni delle estensioni richieste."""
    payload = {
        "filters": [
            {
                "criteria": [{"filterType": 7, "value": extension}],
                "pageNumber": 1,
                "pageSize": 1,
                "sortBy": 0,
                "sortOrder": 0,
            }
            for extension in extensions
        ],
        "assetTypes": [],
        "flags": 1,
    }
    request = Request(
        MARKETPLACE_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json;api-version=7.2-preview.1",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    versions: dict[str, str] = {}
    for item in result.get("results", []):
        for extension in item.get("extensions", []):
            extension_id = (
                extension.get("publisher", {}).get("publisherName", "")
                + "."
                + extension.get("extensionName", "")
            ).casefold()
            available = extension.get("versions", [])
            if extension_id and available:
                version = available[0].get("version")
                if isinstance(version, str) and version:
                    versions[extension_id] = version
    return versions

def _installed_extensions(output: str) -> dict[str, str]:
    installed: dict[str, str] = {}
    for line in output.splitlines():
        name, separator, version = line.strip().partition("@")
        if name:
            installed[name.casefold()] = version if separator and version else ""
    return installed


def _version_text(result: subprocess.CompletedProcess[str]) -> str:
    return _output(result).splitlines()[0] if _output(result) else "versione non disponibile"


def _has(which: Callable[[str], str | None], name: str) -> bool:
    return bool(which(name))


def _command_check(
    reporter: Reporter,
    *,
    command: Sequence[str],
    label: str,
    cwd: Path,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    unavailable: str | None = None,
) -> subprocess.CompletedProcess[str] | None:
    if not _has(which, command[0]):
        reporter.warn(unavailable or f"{label}: comando non disponibile")
        return None
    result = run_optional_command(command, cwd=cwd, runner=runner)
    if result.returncode == 0:
        reporter.ok(f"{label}: {_version_text(result)}")
    else:
        reporter.warn(f"{label}: {_output(result) or 'controllo non riuscito'}")
    reporter.command_output(result)
    return result


def _mount_type_for_path(mount_output: str, path: Path) -> str | None:
    """Restituisce il tipo del mount più specifico che contiene il repository."""
    candidates: list[tuple[int, str]] = []
    for line in mount_output.splitlines():
        match = re.match(r"^.+ on (.+) \(([^)]*)\)$", line)
        if not match:
            continue
        mountpoint = Path(match.group(1))
        try:
            path.resolve().relative_to(mountpoint.resolve())
        except (OSError, ValueError):
            continue
        filesystem = match.group(2).split(",", 1)[0].strip()
        candidates.append((len(str(mountpoint)), filesystem))
    return max(candidates, default=(0, None))[1]



def macos_playwright_settings(
    root: Path, project_document: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Legge Playwright dal loader di configurazione condiviso."""
    if project_document is None:
        try:
            project_document = load_project_config(root)
        except ProjectConfigError as error:
            raise UpdateEnvironmentError(str(error)) from error
    try:
        config = project_document["execution"]["environment"]["platform"]["macos"]["targets"]["web"]["modules"]["playwright"]
    except (KeyError, TypeError) as error:
        raise UpdateEnvironmentError(f"Configurazione Playwright macOS incompleta: {error}") from error
    if not isinstance(config, dict):
        raise UpdateEnvironmentError("Configurazione Playwright macOS deve essere un oggetto.")
    if config.get("enabled", True) is False:
        return None

    minimum = config.get("python_minimum")
    formula = config.get("python_formula")
    executable = config.get("python_executable")
    virtualenv = config.get("virtualenv")
    packages = config.get("packages")
    browsers = config.get("browsers")
    if not isinstance(minimum, str) or parse_version(minimum) is None:
        raise UpdateEnvironmentError("playwright.python_minimum deve essere una versione major.minor.patch.")
    if not isinstance(formula, str) or not formula.strip():
        raise UpdateEnvironmentError("playwright.python_formula deve essere una stringa non vuota.")
    if not isinstance(executable, str) or not executable.strip() or Path(executable).name != executable:
        raise UpdateEnvironmentError("playwright.python_executable deve essere un nome eseguibile semplice.")
    if not isinstance(virtualenv, str) or not virtualenv.strip() or Path(virtualenv).is_absolute():
        raise UpdateEnvironmentError("playwright.virtualenv deve essere un percorso relativo non vuoto.")
    if not isinstance(packages, list) or not packages or not all(
        isinstance(item, str) and item.strip() for item in packages
    ):
        raise UpdateEnvironmentError("playwright.packages deve essere un elenco non vuoto di stringhe.")
    if not isinstance(browsers, list) or not browsers or not all(
        isinstance(item, str) and item.strip() for item in browsers
    ):
        raise UpdateEnvironmentError("playwright.browsers deve essere un elenco non vuoto di stringhe.")

    candidate = (root / virtualenv).expanduser().resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise UpdateEnvironmentError("playwright.virtualenv deve rimanere nella repository.") from error
    return {
        "python_minimum": minimum,
        "python_formula": formula,
        "python_executable": executable,
        "virtualenv": candidate,
        "packages": packages,
        "browsers": browsers,
    }

def _python_version_at_least(
    executable: Path,
    minimum: str,
    *,
    root: Path,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> bool:
    version = run_optional_command(
        [str(executable), "--version"], cwd=root, runner=runner
    )
    current = parse_version(_output(version))
    required = parse_version(minimum)
    return version.returncode == 0 and current is not None and required is not None and current >= required




def _virtualenv_matches_base(
    python: Path,
    base_python: Path,
    *,
    root: Path,
    minimum: str,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> bool:
    """Conserva il virtualenv soltanto se usa il Python base configurato e soddisfa il minimo."""
    if not python.is_file() or not _python_version_at_least(
        python, minimum, root=root, runner=runner,
    ):
        return False
    base = run_required_command(
        [str(base_python), "-c", "import sys; print(sys.prefix)"],
        cwd=root, runner=runner, label="Verifica interprete Python base Playwright",
    )
    if not (base.stdout or "").strip():
        raise UpdateEnvironmentError("Python base Playwright non ha restituito sys.prefix.")
    environment = run_optional_command(
        [str(python), "-c", "import sys; print(sys.base_prefix)"],
        cwd=root, runner=runner,
    )
    if environment.returncode != 0 or not (environment.stdout or "").strip():
        return False
    try:
        base_prefix = Path(base.stdout.strip()).resolve()
        environment_base = Path(environment.stdout.strip()).resolve()
    except OSError:
        return False
    return base_prefix == environment_base


def _playwright_packages_to_update(
    python: Path,
    packages: Sequence[str],
    *,
    root: Path,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> tuple[str, ...]:
    """Restituisce soltanto i pacchetti configurati mancanti/obsoleti e pip se obsoleto."""
    installed_result = run_required_command(
        [str(python), "-m", "pip", "list", "--format=json"],
        cwd=root, runner=runner, label="Inventario pacchetti Playwright",
    )
    outdated_result = run_required_command(
        [str(python), "-m", "pip", "list", "--outdated", "--format=json"],
        cwd=root, runner=runner, label="Verifica aggiornamenti pacchetti Playwright",
    )
    try:
        installed_data = json.loads(installed_result.stdout or "[]")
        outdated_data = json.loads(outdated_result.stdout or "[]")
    except json.JSONDecodeError as error:
        raise UpdateEnvironmentError(f"Inventario pip Playwright non valido: {error}") from error
    if not isinstance(installed_data, list) or not isinstance(outdated_data, list):
        raise UpdateEnvironmentError("Gli inventari pip Playwright devono essere array JSON.")

    installed = {
        str(item.get("name", "")).casefold()
        for item in installed_data if isinstance(item, dict)
    }
    outdated = {
        str(item.get("name", "")).casefold()
        for item in outdated_data if isinstance(item, dict)
    }
    selected = [
        package for package in packages
        if package.casefold() not in installed or package.casefold() in outdated
    ]
    if "pip" in outdated:
        selected.insert(0, "pip")
    return tuple(dict.fromkeys(selected))


def check_playwright(
    root: Path,
    reporter: Reporter,
    *,
    brew: str | None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    project_document: dict[str, Any] | None = None,
) -> bool:
    """Verifica Python dedicato, virtualenv, pacchetto Playwright e revisioni browser."""
    config = macos_playwright_settings(root, project_document)
    if config is None:
        return True
    if not brew:
        reporter.warn("Playwright: Homebrew non disponibile per risolvere Python dedicato")
        return False

    prefix = run_optional_command([brew, "--prefix", config["python_formula"]], cwd=root, runner=runner)
    if prefix.returncode != 0 or not (prefix.stdout or "").strip():
        reporter.warn(f"Playwright: formula {config['python_formula']} non disponibile")
        return False
    base_python = Path(prefix.stdout.strip()) / "bin" / config["python_executable"]
    if not base_python.is_file() or not _python_version_at_least(
        base_python, config["python_minimum"], root=root, runner=runner,
    ):
        reporter.warn(f"Playwright: {base_python} assente o inferiore a Python {config['python_minimum']}")
        return False
    reporter.ok(f"Python Playwright: {base_python}")

    python = config["virtualenv"] / "bin" / "python"
    if not python.is_file() or not _python_version_at_least(
        python, config["python_minimum"], root=root, runner=runner,
    ):
        reporter.warn(f"Virtualenv Playwright non predisposto: {python}")
        return False
    installed = run_optional_command(
        [str(python), "-m", "pip", "show", *config["packages"]],
        cwd=root, runner=runner,
    )
    if installed.returncode != 0:
        reporter.warn("Pacchetti Playwright mancanti nel virtualenv macOS")
        return False

    dry = run_optional_command(
        [str(python), "-m", "playwright", "install", "--dry-run", *config["browsers"]],
        cwd=root, runner=runner,
    )
    listing = run_optional_command(
        [str(python), "-m", "playwright", "install", "--list"],
        cwd=root, runner=runner,
    )
    expected = re.findall(r"^\s*Install location:\s*(.+?)\s*$", dry.stdout or "", re.M)
    listed_output = listing.stdout or ""
    missing = [
        os.path.normpath(item) for item in expected
        if os.path.normpath(item) not in listed_output or not Path(item).is_dir()
    ]
    if dry.returncode == 0 and listing.returncode == 0 and expected and not missing:
        reporter.ok(f"Playwright e {len(expected)} revisioni/componenti browser presenti")
        return True
    reporter.warn("Revisioni Chromium/componenti ausiliari Playwright mancanti o non coerenti")
    return False

def update_playwright(
    root: Path,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
    project_document: dict[str, Any] | None = None,
) -> None:
    """Mantiene il virtualenv Playwright e aggiorna soltanto pacchetti/browser non conformi."""
    config = macos_playwright_settings(root, project_document)
    if config is None:
        return
    brew = which("brew")
    if not brew:
        raise UpdateEnvironmentError("Homebrew necessario per installare Python Playwright.")
    prefix = run_required_command(
        [brew, "--prefix", config["python_formula"]],
        cwd=root, runner=runner, label="Risoluzione Python Playwright Homebrew",
    )
    base_python = Path(prefix.stdout.strip()) / "bin" / config["python_executable"]
    if not base_python.is_file() or not _python_version_at_least(
        base_python, config["python_minimum"], root=root, runner=runner,
    ):
        raise UpdateEnvironmentError(
            f"Python Playwright {config['python_minimum']} non disponibile: {base_python}"
        )

    virtualenv = config["virtualenv"]
    python = virtualenv / "bin" / "python"
    if _virtualenv_matches_base(
        python, base_python, root=root, minimum=config["python_minimum"], runner=runner,
    ):
        reporter.ok("Virtualenv Playwright esistente e compatibile: riutilizzato")
    else:
        virtualenv.parent.mkdir(parents=True, exist_ok=True)
        run_required_command(
            [str(base_python), "-m", "venv", "--clear", str(virtualenv)],
            cwd=root, runner=runner, label="Creazione virtualenv Playwright macOS",
        )
        if not python.is_file():
            raise UpdateEnvironmentError(
                f"Creazione virtualenv terminata senza interprete Python: {python}"
            )
        reporter.ok("Virtualenv Playwright creato con il Python configurato")

    packages_to_update = _playwright_packages_to_update(
        python, config["packages"], root=root, runner=runner,
    )
    if packages_to_update:
        run_required_command(
            [str(python), "-m", "pip", "install", "--upgrade", *packages_to_update],
            cwd=root, runner=runner,
            label="Aggiornamento pacchetti Playwright alla release stabile",
        )
        reporter.ok("Pacchetti Playwright aggiornati: " + ", ".join(packages_to_update))
    else:
        reporter.ok("Pacchetti Playwright già aggiornati; nessuna installazione pip")

    if not check_playwright(
        root, reporter, brew=brew, runner=runner, project_document=project_document,
    ):
        run_required_command(
            [str(python), "-m", "playwright", "install", *config["browsers"]],
            cwd=root, runner=runner, label="Installazione revisioni browser Playwright mancanti",
        )
    if not check_playwright(
        root, reporter, brew=brew, runner=runner, project_document=project_document,
    ):
        raise UpdateEnvironmentError("Installazione Playwright/Chromium macOS incompleta.")


def check_macos(
    root: Path,
    architecture: str,
    reporter: Reporter,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> None:
    reporter.section("Integrità macOS")
    settings = macos_environment_settings(project_document, architecture)
    formulas = settings["formulas"]

    if _has(which, "diskutil"):
        result = run_optional_command(["diskutil", "verifyVolume", "/"], cwd=root, runner=runner)
        if result.returncode == 0:
            reporter.ok("Filesystem del volume verificato")
        else:
            reporter.fail(f"diskutil verifyVolume /: {_output(result) or 'verifica non riuscita'}")
        reporter.command_output(result)
    else:
        reporter.warn("diskutil non disponibile")

    if _has(which, "xcode-select"):
        selected = run_optional_command(["xcode-select", "-p"], cwd=root, runner=runner)
        developer_dir = (selected.stdout or "").strip()
        if (
            selected.returncode == 0
            and developer_dir.endswith(".app/Contents/Developer")
            and (Path(developer_dir) / "usr" / "bin" / "xcodebuild").is_file()
        ):
            reporter.ok(f"Xcode completo selezionato: {developer_dir}")
        else:
            reporter.fail(
                f"Xcode completo non selezionato o incompleto: "
                f"{developer_dir or _output(selected) or 'percorso non disponibile'}"
            )
        reporter.command_output(selected)
    else:
        reporter.fail("xcode-select non disponibile: Xcode completo richiesto")

    brew = which("brew")
    if "bash" in formulas:
        if brew:
            prefix = run_optional_command([brew, "--prefix", "bash"], cwd=root, runner=runner)
            bash_path = Path((prefix.stdout or "").strip()) / "bin" / "bash"
            if prefix.returncode == 0 and bash_path.is_file() and os.access(bash_path, os.X_OK):
                version = run_optional_command([str(bash_path), "--version"], cwd=root, runner=runner)
                parsed = parse_version(_output(version))
                minimum_major = formulas["bash"].get("minimum_major_version")
                if (
                    isinstance(minimum_major, int)
                    and version.returncode == 0
                    and parsed
                    and parsed[0] >= minimum_major
                ):
                    reporter.ok(f"Bash Homebrew {_version_text(version)} (richiesto >= {minimum_major})")
                else:
                    reporter.fail(
                        f"Bash Homebrew non valido o inferiore al requisito: "
                        f"{_output(version) or bash_path}"
                    )
                reporter.command_output(version)
            else:
                reporter.fail("Bash Homebrew non installato; eseguire la task 30 UPDATE")
        else:
            reporter.fail("Homebrew mancante: necessario per gli strumenti macOS del progetto")

    if "xcodegen" in formulas:
        _command_check(
            reporter, command=["xcodegen", "--version"], label="XcodeGen",
            cwd=root, which=which, runner=runner, unavailable="XcodeGen mancante",
        )
    if "python" in formulas:
        _command_check(
            reporter, command=["python3", "--version"], label="Python",
            cwd=root, which=which, runner=runner, unavailable="Python 3 mancante",
        )
    if settings["playwright"] is not None:
        check_playwright(root, reporter, brew=brew, runner=runner, project_document=project_document)
    if "openssl@3" in formulas:
        _command_check(
            reporter, command=["openssl", "version"], label="OpenSSL",
            cwd=root, which=which, runner=runner, unavailable="OpenSSL mancante",
        )
    if "ios-deploy" in formulas:
        if _has(which, "ios-deploy"):
            reporter.ok("ios-deploy presente")
        else:
            reporter.warn("ios-deploy assente (necessario per le operazioni Release iOS configurate)")

    rustup = which("rustup")
    if rustup:
        targets = run_optional_command([rustup, "target", "list", "--installed"], cwd=root, runner=runner)
        installed = set((targets.stdout or "").split())
        for target in settings["rust_targets"]:
            if targets.returncode == 0 and target in installed:
                reporter.ok(f"Target Rust {target} presente")
            else:
                reporter.warn(f"Target Rust {target} mancante o non verificabile")
        reporter.command_output(targets)
    else:
        reporter.warn("rustup non disponibile: target Rust non verificati")

    if brew and formulas:
        outdated = run_optional_command(
            [brew, "outdated", "--formula", *formulas.keys()],
            cwd=root,
            runner=runner,
        )
        outdated_items = [line.strip() for line in (outdated.stdout or "").splitlines() if line.strip()]
        if outdated.returncode == 0 and not outdated_items:
            reporter.ok("Formule Homebrew gestite aggiornate")
        elif outdated.returncode == 0:
            reporter.warn("Formule Homebrew aggiornabili: " + ", ".join(outdated_items))
        else:
            reporter.warn(f"brew outdated non riuscito: {_output(outdated) or 'errore'}")
        reporter.command_output(outdated)

    if _has(which, "softwareupdate"):
        updates = run_optional_command(["softwareupdate", "--list"], cwd=root, runner=runner)
        if updates.returncode == 0:
            details = _output(updates)
            reporter.ok("Elenco aggiornamenti Apple consultato" + (f": {details.splitlines()[0]}" if details else ""))
        else:
            reporter.warn(f"softwareupdate --list: {_output(updates) or 'controllo non riuscito'}")
        reporter.command_output(updates)


def check_rust_and_workspace(
    root: Path,
    reporter: Reporter,
    *,
    project_document: dict[str, Any],
    architecture: str,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> None:
    reporter.section("Git, Rust e workspace")
    settings = macos_environment_settings(project_document, architecture)
    _command_check(
        reporter, command=["git", "--version"], label="Git",
        cwd=root, which=which, runner=runner, unavailable="Git non trovato nel PATH",
    )
    if _has(which, "git"):
        prefix = run_optional_command(
            ["git", "-C", str(root), "rev-parse", "--show-prefix"],
            cwd=root, runner=runner,
        )
        if prefix.returncode == 0 and not (prefix.stdout or "").strip():
            reporter.ok("Root Git corretta")
        else:
            reporter.fail(f"La directory attesa non coincide con la root Git: {_output(prefix) or root}")
    if (root / "Cargo.toml").is_file() and (root / "Cargo.lock").is_file():
        reporter.ok("Cargo.toml e Cargo.lock presenti nella root")
    else:
        reporter.fail("Cargo.toml o Cargo.lock non trovato nella root del repository")

    try:
        minimum_text = workspace_rust_minimum(root)
    except UpdateEnvironmentError as error:
        reporter.fail(str(error))
        minimum = None
    else:
        minimum = parse_version(minimum_text)

    rustc = which("rustc")
    if rustc:
        result = run_optional_command([rustc, "--version"], cwd=root, runner=runner)
        version = parse_version(_output(result))
        if result.returncode == 0 and version and minimum and version >= minimum:
            reporter.ok(f"rustc {_version_text(result)} (MSRV {minimum_text})")
        elif result.returncode == 0 and version and minimum:
            reporter.fail(f"rustc {_version_text(result)} inferiore alla MSRV {minimum_text}")
        else:
            reporter.fail(f"Impossibile determinare la versione rustc: {_output(result)}")
        reporter.command_output(result)
    else:
        reporter.fail("rustc non trovato nel PATH")

    _command_check(
        reporter, command=["cargo", "--version"], label="Cargo",
        cwd=root, which=which, runner=runner, unavailable="Cargo non trovato nel PATH",
    )
    rustup = which("rustup")
    if rustup:
        active = run_optional_command([rustup, "show", "active-toolchain"], cwd=root, runner=runner)
        active_text = (active.stdout or "").strip()
        if active.returncode == 0 and "stable" in active_text:
            reporter.ok(f"Toolchain attiva: {active_text}")
        else:
            reporter.warn(f"Toolchain attiva non stable o non verificabile: {active_text or _output(active)}")
        reporter.command_output(active)

        update_check = run_optional_command([rustup, "check"], cwd=root, runner=runner)
        if update_check.returncode == 0:
            reporter.ok("Controllo aggiornamenti rustup completato")
        else:
            reporter.warn(f"rustup check: {_output(update_check) or 'controllo non riuscito'}")
        reporter.command_output(update_check)

        components = run_optional_command([rustup, "component", "list", "--installed"], cwd=root, runner=runner)
        component_names = {
            line.split("-", 1)[0] for line in (components.stdout or "").splitlines() if line.strip()
        }
        for component in settings["rust_components"]:
            if components.returncode == 0 and component in component_names:
                reporter.ok(f"{component} installato")
            else:
                reporter.warn(f"{component} mancante o non verificabile")
        reporter.command_output(components)

        targets = run_optional_command([rustup, "target", "list", "--installed"], cwd=root, runner=runner)
        installed_targets = set((targets.stdout or "").split())
        for target in settings["rust_targets"]:
            if targets.returncode == 0 and target in installed_targets:
                reporter.ok(f"Target Rust {target} presente")
            else:
                reporter.warn(f"Target Rust {target} mancante o non verificabile")
        reporter.command_output(targets)
    else:
        reporter.warn("rustup non disponibile: componenti e target Rust non verificati")

    cargo = which("cargo")
    if cargo:
        metadata = run_optional_command(
            [cargo, "metadata", "--locked", "--no-deps", "--format-version", "1"],
            cwd=root, runner=runner,
        )
        if metadata.returncode == 0:
            reporter.ok("Workspace Cargo/Cargo.lock coerenti")
        else:
            reporter.fail(f"cargo metadata --locked: {_output(metadata) or 'controllo fallito'}")
        reporter.command_output(metadata)

    trunk = settings["trunk"]
    minimum_trunk = trunk.get("minimum_version")
    result = run_optional_command(["trunk", "--version"], cwd=root, runner=runner)
    installed_trunk = parse_version(_output(result))
    required_trunk = parse_version(minimum_trunk) if isinstance(minimum_trunk, str) else None
    if result.returncode == 0 and installed_trunk and required_trunk and installed_trunk >= required_trunk:
        reporter.ok(f"Trunk {_version_text(result)} (minimo {minimum_trunk})")
    elif result.returncode == 0 and installed_trunk and required_trunk:
        reporter.fail(f"Trunk {_version_text(result)} inferiore al minimo {minimum_trunk}")
    else:
        reporter.warn(f"Trunk non installato o versione non verificabile: {_output(result) or 'comando assente'}")
    reporter.command_output(result)

    code = which("code")
    if not code:
        reporter.warn("CLI code assente: estensioni VS Code non controllate")
    else:
        extensions = run_optional_command([code, "--list-extensions"], cwd=root, runner=runner)
        if extensions.returncode != 0:
            reporter.warn(f"Impossibile leggere le estensioni VS Code: {_output(extensions)}")
        else:
            installed = {line.strip().casefold() for line in (extensions.stdout or "").splitlines()}
            for extension in settings["extensions"]:
                if extension.casefold() in installed:
                    reporter.ok(f"Estensione {extension}")
                else:
                    reporter.warn(f"Estensione VS Code mancante: {extension}")
        reporter.command_output(extensions)


def check_environment(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    output: Callable[[str], object],
    verbose: bool,
) -> Reporter:
    reporter = Reporter(output=output, verbose=verbose)
    reporter.section("Integrità macOS")
    check_macos(
        root, architecture, reporter, project_document=project_document,
        which=which, runner=runner,
    )
    check_rust_and_workspace(
        root, reporter, project_document=project_document, architecture=architecture,
        which=which, runner=runner,
    )
    reporter.section("Riepilogo controllo ambiente")
    reporter.summary()
    return reporter


def update_homebrew(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
) -> None:
    brew = which("brew")
    if not brew:
        raise UpdateEnvironmentError(
            "Homebrew non trovato. Installarlo dalla procedura ufficiale https://brew.sh/."
        )
    settings = macos_environment_settings(project_document, architecture)
    reporter.section("Aggiornamento Homebrew")
    update_arguments = shlex.split(settings["homebrew_update_command"])
    if not update_arguments:
        raise UpdateEnvironmentError("homebrew.update_command non contiene un comando.")
    if update_arguments[0] == "brew":
        update_arguments[0] = brew
    run_required_command(
        update_arguments, cwd=root, runner=runner, label="Aggiornamento indice Homebrew",
    )
    reporter.ok("Indice Homebrew aggiornato")

    for formula, policy in settings["formulas"].items():
        installed = run_optional_command(
            [brew, "list", "--formula", "--versions", formula],
            cwd=root, runner=runner,
        ).returncode == 0
        command = brew_formula_command(
            formula, installed=installed, architecture=architecture,
            formula_policy=policy, brew=brew,
        )
        action = "Aggiornamento" if installed else "Installazione"
        run_required_command(
            command, cwd=root, runner=runner,
            label=f"{action} formula Homebrew {formula}",
        )
        reporter.ok(f"{action} formula Homebrew {formula}")

    if "bash" in settings["formulas"]:
        minimum_major = settings["formulas"]["bash"].get("minimum_major_version")
        prefix = run_required_command(
            [brew, "--prefix", "bash"], cwd=root, runner=runner,
            label="Risoluzione Bash Homebrew",
        )
        bash = Path((prefix.stdout or "").strip()) / "bin" / "bash"
        if not bash.is_file() or not os.access(bash, os.X_OK):
            raise UpdateEnvironmentError(f"Bash Homebrew non trovato dopo l'installazione: {bash}")
        version = run_required_command(
            [str(bash), "--version"], cwd=root, runner=runner,
            label="Verifica Bash Homebrew",
        )
        parsed = parse_version(_output(version))
        if not isinstance(minimum_major, int) or not parsed or parsed[0] < minimum_major:
            raise UpdateEnvironmentError(
                f"Bash Homebrew non soddisfa minimum_major_version={minimum_major}: "
                f"{_output(version) or 'versione sconosciuta'}"
            )
        reporter.ok(f"Bash Homebrew {_version_text(version)} verificato")


def update_rust_toolchain(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
) -> None:
    rustup = which("rustup")
    cargo = which("cargo")
    if not rustup:
        raise UpdateEnvironmentError("rustup non trovato: installare prima Rust da https://rustup.rs/.")
    if not cargo:
        raise UpdateEnvironmentError("Cargo non trovato nel PATH.")
    settings = macos_environment_settings(project_document, architecture)

    reporter.section("Aggiornamento rustup e componenti Rust")
    for raw_command in settings["rust_commands"]:
        arguments = shlex.split(raw_command)
        if not arguments:
            raise UpdateEnvironmentError("Comando Rust vuoto in project.json.")
        if arguments[0] == "rustup":
            arguments[0] = rustup
        if arguments[0] == rustup and "self" in arguments and "update" in arguments:
            result = run_optional_command(arguments, cwd=root, runner=runner)
            if result.returncode == 0:
                reporter.ok("rustup aggiornato")
            else:
                reporter.warn(
                    "rustup self update non riuscito; può essere gestito da un package manager esterno: "
                    + (_output(result) or "nessun dettaglio")
                )
            reporter.command_output(result)
        else:
            run_required_command(
                arguments, cwd=root, runner=runner,
                label=f"Esecuzione comando Rust configurato: {raw_command}",
            )
            reporter.ok(f"Comando Rust eseguito: {raw_command}")

    components = run_required_command(
        [rustup, "component", "list", "--toolchain", "stable", "--installed"],
        cwd=root, runner=runner, label="Inventario componenti Rust stable",
    )
    installed_components = {
        line.split("-", 1)[0] for line in (components.stdout or "").splitlines() if line.strip()
    }
    for component in settings["rust_components"]:
        if component in installed_components:
            reporter.ok(f"{component} già installato")
            continue
        run_required_command(
            [rustup, "component", "add", "--toolchain", "stable", component],
            cwd=root, runner=runner, label=f"Installazione componente Rust {component}",
        )
        reporter.ok(f"{component} installato")

    targets = run_required_command(
        [rustup, "target", "list", "--toolchain", "stable", "--installed"],
        cwd=root, runner=runner, label="Inventario target Rust stable",
    )
    installed_targets = set((targets.stdout or "").split())
    for target in settings["rust_targets"]:
        if target in installed_targets:
            reporter.ok(f"Target Rust {target} già installato")
            continue
        run_required_command(
            [rustup, "target", "add", "--toolchain", "stable", target],
            cwd=root, runner=runner, label=f"Installazione target Rust {target}",
        )
        reporter.ok(f"Target Rust {target} installato")

    trunk_arguments = shlex.split(settings["trunk_install_command"])
    if not trunk_arguments:
        raise UpdateEnvironmentError("trunk.install.command non contiene un comando.")
    if trunk_arguments[0] == "cargo":
        trunk_arguments[0] = cargo
    run_required_command(
        trunk_arguments, cwd=root, runner=runner,
        label="Installazione/aggiornamento Trunk secondo project.json",
    )
    reporter.ok("Trunk installato/aggiornato secondo project.json")


def update_vscode_extensions(
    root: Path,
    extensions: Sequence[str],
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
    lookup: Callable[[Sequence[str]], dict[str, str]] | None = None,
) -> None:
    code = which("code")
    if not code:
        reporter.warn("CLI code assente: aggiornamento estensioni VS Code saltato")
        return
    listing = run_optional_command(
        [code, "--list-extensions", "--show-versions"], cwd=root, runner=runner,
    )
    if listing.returncode != 0:
        reporter.warn(
            "Impossibile leggere le estensioni VS Code; aggiornamento saltato: "
            + (_output(listing) or "nessun dettaglio")
        )
        reporter.command_output(listing)
        return
    installed = _installed_extensions(listing.stdout or "")
    try:
        latest = {
            key.casefold(): value
            for key, value in (lookup or marketplace_versions)(extensions).items()
        }
        marketplace_available = True
    except Exception as error:
        latest = {}
        marketplace_available = False
        reporter.warn(f"Marketplace VS Code non consultabile: {error}")

    for extension in extensions:
        key = extension.casefold()
        command = extension_install_command(
            extension,
            installed.get(key) if key in installed else None,
            latest.get(key) if marketplace_available else None,
        )
        if command is None:
            current = installed.get(key)
            reporter.ok(
                f"{extension} {current} già aggiornata"
                if current
                else f"{extension}: versione Marketplace non verificabile, aggiornamento saltato"
            )
            continue
        command[0] = code
        result = run_optional_command(command, cwd=root, runner=runner)
        if result.returncode == 0:
            reporter.ok(f"Estensione VS Code installata/aggiornata: {extension}")
        else:
            reporter.warn(
                f"Aggiornamento estensione {extension} non riuscito: "
                f"{_output(result) or 'nessun dettaglio'}"
            )
        reporter.command_output(result)


def update_environment(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    output: Callable[[str], object],
    verbose: bool,
    marketplace_lookup: Callable[[Sequence[str]], dict[str, str]] | None = None,
) -> int:
    settings = macos_environment_settings(project_document, architecture)
    reporter = Reporter(output=output, verbose=verbose)
    reporter.section("Verifica iniziale ambiente (diagnostica)")
    check_environment(
        root, architecture, project_document=project_document,
        which=which, runner=runner, output=output, verbose=verbose,
    )
    output(
        "Verifica iniziale terminata; le anomalie correggibili saranno gestite "
        "dai passaggi di aggiornamento."
    )
    output("\nCiao-GUI | aggiornamento componenti | macOS")
    output(
        "Verranno gestite le formule, le toolchain, i target, i componenti e le estensioni "
        "dichiarati nelle sezioni attive di project.json."
    )
    output(
        "Non verranno eseguiti aggiornamenti generali di macOS, Xcode o di tutti i "
        "pacchetti Homebrew."
    )

    update_homebrew(
        root, architecture, project_document=project_document,
        which=which, runner=runner, reporter=reporter,
    )
    update_rust_toolchain(
        root, architecture, project_document=project_document,
        which=which, runner=runner, reporter=reporter,
    )
    update_playwright(
        root, project_document=project_document,
        which=which, runner=runner, reporter=reporter,
    )
    update_vscode_extensions(
        root, settings["extensions"], which=which, runner=runner,
        reporter=reporter, lookup=marketplace_lookup,
    )

    output("\nAggiornamento dei componenti gestiti da Ciao-GUI completato.")
    output("\n==== Verifica finale ambiente ====")
    final = check_environment(
        root, architecture, project_document=project_document,
        which=which, runner=runner, output=output, verbose=verbose,
    )
    if final.errors:
        output(
            f"ERRORE: la verifica finale ha rilevato {final.errors} errori "
            f"(avvisi: {final.warnings})."
        )
        return 1
    output("Verifica finale superata.")
    return 0


def parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verifica e aggiorna i componenti gestiti dell'ambiente macOS Ciao-GUI."
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="mostra l'output completo dei comandi e la diagnostica dettagliata",
    )
    add_config_argument(parser)
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None,
    *,
    script_file: str | Path = __file__,
    system: str | None = None,
    architecture: str | None = None,
    which: Callable[[str], str | None] | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    output: Callable[[str], object] = print,
) -> int:
    args = parse_arguments(argv)
    current_system = system or platform.system()
    if current_system != "Darwin":
        print(
            "Questo script è riservato a macOS; su Linux usare "
            "scripts/setup/update-environment/update-environment.py.",
            file=sys.stderr,
        )
        return 1

    current_architecture = architecture or platform.machine()
    find = which or shutil.which
    if not find("rustup"):
        print(
            "rustup non trovato: installare prima Rust dal sito ufficiale https://rustup.rs/.",
            file=sys.stderr,
        )
        return 1
    if not find("cargo"):
        print("Cargo non trovato nel PATH.", file=sys.stderr)
        return 1
    try:
        root = repository_root(script_file, which=find, runner=runner)
        project_document = load_project_config(root, args.config_path)
        macos_environment_settings(project_document, current_architecture)
        return update_environment(
            root, current_architecture, project_document=project_document,
            which=find, runner=runner, output=output, verbose=args.verbose,
        )
    except (UpdateEnvironmentError, ProjectConfigError, OSError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
,
        section.group(1),
    ) if section else None
    if not version or parse_version(version.group(1)) is None:
        raise UpdateEnvironmentError("rust-version non dichiarata in [workspace.package] di Cargo.toml.")
    return version.group(1)

if __name__ == "__main__":
    raise SystemExit(main())

        section.group(1),
    ) if section else None
    if not version or parse_version(version.group(1)) is None:
        raise UpdateEnvironmentError("rust-version non dichiarata in [workspace.package] di Cargo.toml.")
    return version.group(1)


def brew_formula_command(
    formula: str,
    *,
    installed: bool,
    architecture: str,
    formula_policy: dict[str, Any] | None = None,
    brew: str = "brew",
) -> list[str]:
    """Costruisce install/upgrade applicando solo le policy della formula dichiarate."""
    command = [brew, "upgrade" if installed else "install"]
    policy = formula_policy or {}
    source_architectures = policy.get("build_from_source_on", [])
    if isinstance(source_architectures, str):
        source_architectures = [source_architectures]
    if not isinstance(source_architectures, list) or not all(
        isinstance(item, str) and item.strip() for item in source_architectures
    ):
        raise UpdateEnvironmentError(f"build_from_source_on non valido per {formula}.")
    if architecture in source_architectures:
        command.append("--build-from-source")
    command.extend(["--formula", formula])
    return command


def extension_install_command(
    extension: str,
    installed_version: str | None,
    marketplace_version: str | None,
) -> list[str] | None:
    """Installa un'estensione mancante o aggiorna solo una versione superata."""
    if installed_version is None:
        suffix = f"@{marketplace_version}" if marketplace_version else ""
        return ["code", "--install-extension", f"{extension}{suffix}"]
    if marketplace_version is None:
        return None
    current = parse_version(installed_version)
    latest = parse_version(marketplace_version)
    if current is None or latest is None or current >= latest:
        return None
    return ["code", "--install-extension", f"{extension}@{marketplace_version}"]



def marketplace_versions(extensions: Sequence[str]) -> dict[str, str]:
    """Legge dal Marketplace soltanto gli ID e le versioni delle estensioni richieste."""
    payload = {
        "filters": [
            {
                "criteria": [{"filterType": 7, "value": extension}],
                "pageNumber": 1,
                "pageSize": 1,
                "sortBy": 0,
                "sortOrder": 0,
            }
            for extension in extensions
        ],
        "assetTypes": [],
        "flags": 1,
    }
    request = Request(
        MARKETPLACE_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Accept": "application/json;api-version=7.2-preview.1",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    versions: dict[str, str] = {}
    for item in result.get("results", []):
        for extension in item.get("extensions", []):
            extension_id = (
                extension.get("publisher", {}).get("publisherName", "")
                + "."
                + extension.get("extensionName", "")
            ).casefold()
            available = extension.get("versions", [])
            if extension_id and available:
                version = available[0].get("version")
                if isinstance(version, str) and version:
                    versions[extension_id] = version
    return versions

def _installed_extensions(output: str) -> dict[str, str]:
    installed: dict[str, str] = {}
    for line in output.splitlines():
        name, separator, version = line.strip().partition("@")
        if name:
            installed[name.casefold()] = version if separator and version else ""
    return installed


def _version_text(result: subprocess.CompletedProcess[str]) -> str:
    return _output(result).splitlines()[0] if _output(result) else "versione non disponibile"


def _has(which: Callable[[str], str | None], name: str) -> bool:
    return bool(which(name))


def _command_check(
    reporter: Reporter,
    *,
    command: Sequence[str],
    label: str,
    cwd: Path,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    unavailable: str | None = None,
) -> subprocess.CompletedProcess[str] | None:
    if not _has(which, command[0]):
        reporter.warn(unavailable or f"{label}: comando non disponibile")
        return None
    result = run_optional_command(command, cwd=cwd, runner=runner)
    if result.returncode == 0:
        reporter.ok(f"{label}: {_version_text(result)}")
    else:
        reporter.warn(f"{label}: {_output(result) or 'controllo non riuscito'}")
    reporter.command_output(result)
    return result


def _mount_type_for_path(mount_output: str, path: Path) -> str | None:
    """Restituisce il tipo del mount più specifico che contiene il repository."""
    candidates: list[tuple[int, str]] = []
    for line in mount_output.splitlines():
        match = re.match(r"^.+ on (.+) \(([^)]*)\)$", line)
        if not match:
            continue
        mountpoint = Path(match.group(1))
        try:
            path.resolve().relative_to(mountpoint.resolve())
        except (OSError, ValueError):
            continue
        filesystem = match.group(2).split(",", 1)[0].strip()
        candidates.append((len(str(mountpoint)), filesystem))
    return max(candidates, default=(0, None))[1]



def macos_playwright_settings(
    root: Path, project_document: dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Legge Playwright dal loader di configurazione condiviso."""
    if project_document is None:
        try:
            project_document = load_project_config(root)
        except ProjectConfigError as error:
            raise UpdateEnvironmentError(str(error)) from error
    try:
        config = project_document["execution"]["environment"]["platform"]["macos"]["targets"]["web"]["modules"]["playwright"]
    except (KeyError, TypeError) as error:
        raise UpdateEnvironmentError(f"Configurazione Playwright macOS incompleta: {error}") from error
    if not isinstance(config, dict):
        raise UpdateEnvironmentError("Configurazione Playwright macOS deve essere un oggetto.")
    if config.get("enabled", True) is False:
        return None

    minimum = config.get("python_minimum")
    formula = config.get("python_formula")
    executable = config.get("python_executable")
    virtualenv = config.get("virtualenv")
    packages = config.get("packages")
    browsers = config.get("browsers")
    if not isinstance(minimum, str) or parse_version(minimum) is None:
        raise UpdateEnvironmentError("playwright.python_minimum deve essere una versione major.minor.patch.")
    if not isinstance(formula, str) or not formula.strip():
        raise UpdateEnvironmentError("playwright.python_formula deve essere una stringa non vuota.")
    if not isinstance(executable, str) or not executable.strip() or Path(executable).name != executable:
        raise UpdateEnvironmentError("playwright.python_executable deve essere un nome eseguibile semplice.")
    if not isinstance(virtualenv, str) or not virtualenv.strip() or Path(virtualenv).is_absolute():
        raise UpdateEnvironmentError("playwright.virtualenv deve essere un percorso relativo non vuoto.")
    if not isinstance(packages, list) or not packages or not all(
        isinstance(item, str) and item.strip() for item in packages
    ):
        raise UpdateEnvironmentError("playwright.packages deve essere un elenco non vuoto di stringhe.")
    if not isinstance(browsers, list) or not browsers or not all(
        isinstance(item, str) and item.strip() for item in browsers
    ):
        raise UpdateEnvironmentError("playwright.browsers deve essere un elenco non vuoto di stringhe.")

    candidate = (root / virtualenv).expanduser().resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError as error:
        raise UpdateEnvironmentError("playwright.virtualenv deve rimanere nella repository.") from error
    return {
        "python_minimum": minimum,
        "python_formula": formula,
        "python_executable": executable,
        "virtualenv": candidate,
        "packages": packages,
        "browsers": browsers,
    }

def _python_version_at_least(
    executable: Path,
    minimum: str,
    *,
    root: Path,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> bool:
    version = run_optional_command(
        [str(executable), "--version"], cwd=root, runner=runner
    )
    current = parse_version(_output(version))
    required = parse_version(minimum)
    return version.returncode == 0 and current is not None and required is not None and current >= required



def check_playwright(
    root: Path,
    reporter: Reporter,
    *,
    brew: str | None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    project_document: dict[str, Any] | None = None,
) -> bool:
    """Verifica Python dedicato, virtualenv, pacchetto Playwright e revisioni browser."""
    config = macos_playwright_settings(root, project_document)
    if config is None:
        return True
    if not brew:
        reporter.warn("Playwright: Homebrew non disponibile per risolvere Python dedicato")
        return False

    prefix = run_optional_command([brew, "--prefix", config["python_formula"]], cwd=root, runner=runner)
    if prefix.returncode != 0 or not (prefix.stdout or "").strip():
        reporter.warn(f"Playwright: formula {config['python_formula']} non disponibile")
        return False
    base_python = Path(prefix.stdout.strip()) / "bin" / config["python_executable"]
    if not base_python.is_file() or not _python_version_at_least(
        base_python, config["python_minimum"], root=root, runner=runner,
    ):
        reporter.warn(f"Playwright: {base_python} assente o inferiore a Python {config['python_minimum']}")
        return False
    reporter.ok(f"Python Playwright: {base_python}")

    python = config["virtualenv"] / "bin" / "python"
    if not python.is_file() or not _python_version_at_least(
        python, config["python_minimum"], root=root, runner=runner,
    ):
        reporter.warn(f"Virtualenv Playwright non predisposto: {python}")
        return False
    installed = run_optional_command(
        [str(python), "-m", "pip", "show", *config["packages"]],
        cwd=root, runner=runner,
    )
    if installed.returncode != 0:
        reporter.warn("Pacchetti Playwright mancanti nel virtualenv macOS")
        return False

    dry = run_optional_command(
        [str(python), "-m", "playwright", "install", "--dry-run", *config["browsers"]],
        cwd=root, runner=runner,
    )
    listing = run_optional_command(
        [str(python), "-m", "playwright", "install", "--list"],
        cwd=root, runner=runner,
    )
    expected = re.findall(r"^\s*Install location:\s*(.+?)\s*$", dry.stdout or "", re.M)
    listed_output = listing.stdout or ""
    missing = [
        os.path.normpath(item) for item in expected
        if os.path.normpath(item) not in listed_output or not Path(item).is_dir()
    ]
    if dry.returncode == 0 and listing.returncode == 0 and expected and not missing:
        reporter.ok(f"Playwright e {len(expected)} revisioni/componenti browser presenti")
        return True
    reporter.warn("Revisioni Chromium/componenti ausiliari Playwright mancanti o non coerenti")
    return False

def update_playwright(
    root: Path,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
    project_document: dict[str, Any] | None = None,
) -> None:
    """Crea il virtualenv Mac con la versione Python esplicita e installa Chromium."""
    config = macos_playwright_settings(root, project_document)
    if config is None:
        return
    brew = which("brew")
    if not brew:
        raise UpdateEnvironmentError("Homebrew necessario per installare Python Playwright.")
    prefix = run_required_command(
        [brew, "--prefix", config["python_formula"]],
        cwd=root, runner=runner, label="Risoluzione Python Playwright Homebrew",
    )
    base_python = Path(prefix.stdout.strip()) / "bin" / config["python_executable"]
    if not base_python.is_file() or not _python_version_at_least(
        base_python, config["python_minimum"], root=root, runner=runner,
    ):
        raise UpdateEnvironmentError(
            f"Python Playwright {config['python_minimum']} non disponibile: {base_python}"
        )

    virtualenv = config["virtualenv"]
    virtualenv.parent.mkdir(parents=True, exist_ok=True)
    run_required_command(
        [str(base_python), "-m", "venv", "--clear", str(virtualenv)],
        cwd=root, runner=runner, label="Creazione virtualenv Playwright macOS",
    )
    python = virtualenv / "bin" / "python"
    run_required_command(
        [str(python), "-m", "pip", "install", "--upgrade", "pip"],
        cwd=root, runner=runner, label="Aggiornamento pip virtualenv Playwright",
    )
    run_required_command(
        [str(python), "-m", "pip", "install", "--upgrade", *config["packages"]],
        cwd=root, runner=runner, label="Installazione Playwright macOS",
    )
    run_required_command(
        [str(python), "-m", "playwright", "install", *config["browsers"]],
        cwd=root, runner=runner, label="Installazione browser Playwright macOS",
    )
    if not check_playwright(root, reporter, brew=brew, runner=runner, project_document=project_document):
        raise UpdateEnvironmentError("Installazione Playwright/Chromium macOS incompleta.")



def check_macos(
    root: Path,
    architecture: str,
    reporter: Reporter,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> None:
    reporter.section("Integrità macOS")
    settings = macos_environment_settings(project_document, architecture)
    formulas = settings["formulas"]

    if _has(which, "diskutil"):
        result = run_optional_command(["diskutil", "verifyVolume", "/"], cwd=root, runner=runner)
        if result.returncode == 0:
            reporter.ok("Filesystem del volume verificato")
        else:
            reporter.fail(f"diskutil verifyVolume /: {_output(result) or 'verifica non riuscita'}")
        reporter.command_output(result)
    else:
        reporter.warn("diskutil non disponibile")

    if _has(which, "xcode-select"):
        selected = run_optional_command(["xcode-select", "-p"], cwd=root, runner=runner)
        developer_dir = (selected.stdout or "").strip()
        if (
            selected.returncode == 0
            and developer_dir.endswith(".app/Contents/Developer")
            and (Path(developer_dir) / "usr" / "bin" / "xcodebuild").is_file()
        ):
            reporter.ok(f"Xcode completo selezionato: {developer_dir}")
        else:
            reporter.fail(
                f"Xcode completo non selezionato o incompleto: "
                f"{developer_dir or _output(selected) or 'percorso non disponibile'}"
            )
        reporter.command_output(selected)
    else:
        reporter.fail("xcode-select non disponibile: Xcode completo richiesto")

    brew = which("brew")
    if "bash" in formulas:
        if brew:
            prefix = run_optional_command([brew, "--prefix", "bash"], cwd=root, runner=runner)
            bash_path = Path((prefix.stdout or "").strip()) / "bin" / "bash"
            if prefix.returncode == 0 and bash_path.is_file() and os.access(bash_path, os.X_OK):
                version = run_optional_command([str(bash_path), "--version"], cwd=root, runner=runner)
                parsed = parse_version(_output(version))
                minimum_major = formulas["bash"].get("minimum_major_version")
                if (
                    isinstance(minimum_major, int)
                    and version.returncode == 0
                    and parsed
                    and parsed[0] >= minimum_major
                ):
                    reporter.ok(f"Bash Homebrew {_version_text(version)} (richiesto >= {minimum_major})")
                else:
                    reporter.fail(
                        f"Bash Homebrew non valido o inferiore al requisito: "
                        f"{_output(version) or bash_path}"
                    )
                reporter.command_output(version)
            else:
                reporter.fail("Bash Homebrew non installato; eseguire la task 30 UPDATE")
        else:
            reporter.fail("Homebrew mancante: necessario per gli strumenti macOS del progetto")

    if "xcodegen" in formulas:
        _command_check(
            reporter, command=["xcodegen", "--version"], label="XcodeGen",
            cwd=root, which=which, runner=runner, unavailable="XcodeGen mancante",
        )
    if "python" in formulas:
        _command_check(
            reporter, command=["python3", "--version"], label="Python",
            cwd=root, which=which, runner=runner, unavailable="Python 3 mancante",
        )
    if settings["playwright"] is not None:
        check_playwright(root, reporter, brew=brew, runner=runner, project_document=project_document)
    if "openssl@3" in formulas:
        _command_check(
            reporter, command=["openssl", "version"], label="OpenSSL",
            cwd=root, which=which, runner=runner, unavailable="OpenSSL mancante",
        )
    if "ios-deploy" in formulas:
        if _has(which, "ios-deploy"):
            reporter.ok("ios-deploy presente")
        else:
            reporter.warn("ios-deploy assente (necessario per le operazioni Release iOS configurate)")

    rustup = which("rustup")
    if rustup:
        targets = run_optional_command([rustup, "target", "list", "--installed"], cwd=root, runner=runner)
        installed = set((targets.stdout or "").split())
        for target in settings["rust_targets"]:
            if targets.returncode == 0 and target in installed:
                reporter.ok(f"Target Rust {target} presente")
            else:
                reporter.warn(f"Target Rust {target} mancante o non verificabile")
        reporter.command_output(targets)
    else:
        reporter.warn("rustup non disponibile: target Rust non verificati")

    if brew and formulas:
        outdated = run_optional_command(
            [brew, "outdated", "--formula", *formulas.keys()],
            cwd=root,
            runner=runner,
        )
        outdated_items = [line.strip() for line in (outdated.stdout or "").splitlines() if line.strip()]
        if outdated.returncode == 0 and not outdated_items:
            reporter.ok("Formule Homebrew gestite aggiornate")
        elif outdated.returncode == 0:
            reporter.warn("Formule Homebrew aggiornabili: " + ", ".join(outdated_items))
        else:
            reporter.warn(f"brew outdated non riuscito: {_output(outdated) or 'errore'}")
        reporter.command_output(outdated)

    if _has(which, "softwareupdate"):
        updates = run_optional_command(["softwareupdate", "--list"], cwd=root, runner=runner)
        if updates.returncode == 0:
            details = _output(updates)
            reporter.ok("Elenco aggiornamenti Apple consultato" + (f": {details.splitlines()[0]}" if details else ""))
        else:
            reporter.warn(f"softwareupdate --list: {_output(updates) or 'controllo non riuscito'}")
        reporter.command_output(updates)


def check_rust_and_workspace(
    root: Path,
    reporter: Reporter,
    *,
    project_document: dict[str, Any],
    architecture: str,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> None:
    reporter.section("Git, Rust e workspace")
    settings = macos_environment_settings(project_document, architecture)
    _command_check(
        reporter, command=["git", "--version"], label="Git",
        cwd=root, which=which, runner=runner, unavailable="Git non trovato nel PATH",
    )
    if _has(which, "git"):
        prefix = run_optional_command(
            ["git", "-C", str(root), "rev-parse", "--show-prefix"],
            cwd=root, runner=runner,
        )
        if prefix.returncode == 0 and not (prefix.stdout or "").strip():
            reporter.ok("Root Git corretta")
        else:
            reporter.fail(f"La directory attesa non coincide con la root Git: {_output(prefix) or root}")
    if (root / "Cargo.toml").is_file() and (root / "Cargo.lock").is_file():
        reporter.ok("Cargo.toml e Cargo.lock presenti nella root")
    else:
        reporter.fail("Cargo.toml o Cargo.lock non trovato nella root del repository")

    try:
        minimum_text = workspace_rust_minimum(root)
    except UpdateEnvironmentError as error:
        reporter.fail(str(error))
        minimum = None
    else:
        minimum = parse_version(minimum_text)

    rustc = which("rustc")
    if rustc:
        result = run_optional_command([rustc, "--version"], cwd=root, runner=runner)
        version = parse_version(_output(result))
        if result.returncode == 0 and version and minimum and version >= minimum:
            reporter.ok(f"rustc {_version_text(result)} (MSRV {minimum_text})")
        elif result.returncode == 0 and version and minimum:
            reporter.fail(f"rustc {_version_text(result)} inferiore alla MSRV {minimum_text}")
        else:
            reporter.fail(f"Impossibile determinare la versione rustc: {_output(result)}")
        reporter.command_output(result)
    else:
        reporter.fail("rustc non trovato nel PATH")

    _command_check(
        reporter, command=["cargo", "--version"], label="Cargo",
        cwd=root, which=which, runner=runner, unavailable="Cargo non trovato nel PATH",
    )
    rustup = which("rustup")
    if rustup:
        active = run_optional_command([rustup, "show", "active-toolchain"], cwd=root, runner=runner)
        active_text = (active.stdout or "").strip()
        if active.returncode == 0 and "stable" in active_text:
            reporter.ok(f"Toolchain attiva: {active_text}")
        else:
            reporter.warn(f"Toolchain attiva non stable o non verificabile: {active_text or _output(active)}")
        reporter.command_output(active)

        update_check = run_optional_command([rustup, "check"], cwd=root, runner=runner)
        if update_check.returncode == 0:
            reporter.ok("Controllo aggiornamenti rustup completato")
        else:
            reporter.warn(f"rustup check: {_output(update_check) or 'controllo non riuscito'}")
        reporter.command_output(update_check)

        components = run_optional_command([rustup, "component", "list", "--installed"], cwd=root, runner=runner)
        component_names = {
            line.split("-", 1)[0] for line in (components.stdout or "").splitlines() if line.strip()
        }
        for component in settings["rust_components"]:
            if components.returncode == 0 and component in component_names:
                reporter.ok(f"{component} installato")
            else:
                reporter.warn(f"{component} mancante o non verificabile")
        reporter.command_output(components)

        targets = run_optional_command([rustup, "target", "list", "--installed"], cwd=root, runner=runner)
        installed_targets = set((targets.stdout or "").split())
        for target in settings["rust_targets"]:
            if targets.returncode == 0 and target in installed_targets:
                reporter.ok(f"Target Rust {target} presente")
            else:
                reporter.warn(f"Target Rust {target} mancante o non verificabile")
        reporter.command_output(targets)
    else:
        reporter.warn("rustup non disponibile: componenti e target Rust non verificati")

    cargo = which("cargo")
    if cargo:
        metadata = run_optional_command(
            [cargo, "metadata", "--locked", "--no-deps", "--format-version", "1"],
            cwd=root, runner=runner,
        )
        if metadata.returncode == 0:
            reporter.ok("Workspace Cargo/Cargo.lock coerenti")
        else:
            reporter.fail(f"cargo metadata --locked: {_output(metadata) or 'controllo fallito'}")
        reporter.command_output(metadata)

    trunk = settings["trunk"]
    minimum_trunk = trunk.get("minimum_version")
    result = run_optional_command(["trunk", "--version"], cwd=root, runner=runner)
    installed_trunk = parse_version(_output(result))
    required_trunk = parse_version(minimum_trunk) if isinstance(minimum_trunk, str) else None
    if result.returncode == 0 and installed_trunk and required_trunk and installed_trunk >= required_trunk:
        reporter.ok(f"Trunk {_version_text(result)} (minimo {minimum_trunk})")
    elif result.returncode == 0 and installed_trunk and required_trunk:
        reporter.fail(f"Trunk {_version_text(result)} inferiore al minimo {minimum_trunk}")
    else:
        reporter.warn(f"Trunk non installato o versione non verificabile: {_output(result) or 'comando assente'}")
    reporter.command_output(result)

    code = which("code")
    if not code:
        reporter.warn("CLI code assente: estensioni VS Code non controllate")
    else:
        extensions = run_optional_command([code, "--list-extensions"], cwd=root, runner=runner)
        if extensions.returncode != 0:
            reporter.warn(f"Impossibile leggere le estensioni VS Code: {_output(extensions)}")
        else:
            installed = {line.strip().casefold() for line in (extensions.stdout or "").splitlines()}
            for extension in settings["extensions"]:
                if extension.casefold() in installed:
                    reporter.ok(f"Estensione {extension}")
                else:
                    reporter.warn(f"Estensione VS Code mancante: {extension}")
        reporter.command_output(extensions)


def check_environment(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    output: Callable[[str], object],
    verbose: bool,
) -> Reporter:
    reporter = Reporter(output=output, verbose=verbose)
    reporter.section("Integrità macOS")
    check_macos(
        root, architecture, reporter, project_document=project_document,
        which=which, runner=runner,
    )
    check_rust_and_workspace(
        root, reporter, project_document=project_document, architecture=architecture,
        which=which, runner=runner,
    )
    reporter.section("Riepilogo controllo ambiente")
    reporter.summary()
    return reporter


def update_homebrew(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
) -> None:
    brew = which("brew")
    if not brew:
        raise UpdateEnvironmentError(
            "Homebrew non trovato. Installarlo dalla procedura ufficiale https://brew.sh/."
        )
    settings = macos_environment_settings(project_document, architecture)
    reporter.section("Aggiornamento Homebrew")
    update_arguments = shlex.split(settings["homebrew_update_command"])
    if not update_arguments:
        raise UpdateEnvironmentError("homebrew.update_command non contiene un comando.")
    if update_arguments[0] == "brew":
        update_arguments[0] = brew
    run_required_command(
        update_arguments, cwd=root, runner=runner, label="Aggiornamento indice Homebrew",
    )
    reporter.ok("Indice Homebrew aggiornato")

    for formula, policy in settings["formulas"].items():
        installed = run_optional_command(
            [brew, "list", "--formula", "--versions", formula],
            cwd=root, runner=runner,
        ).returncode == 0
        command = brew_formula_command(
            formula, installed=installed, architecture=architecture,
            formula_policy=policy, brew=brew,
        )
        action = "Aggiornamento" if installed else "Installazione"
        run_required_command(
            command, cwd=root, runner=runner,
            label=f"{action} formula Homebrew {formula}",
        )
        reporter.ok(f"{action} formula Homebrew {formula}")

    if "bash" in settings["formulas"]:
        minimum_major = settings["formulas"]["bash"].get("minimum_major_version")
        prefix = run_required_command(
            [brew, "--prefix", "bash"], cwd=root, runner=runner,
            label="Risoluzione Bash Homebrew",
        )
        bash = Path((prefix.stdout or "").strip()) / "bin" / "bash"
        if not bash.is_file() or not os.access(bash, os.X_OK):
            raise UpdateEnvironmentError(f"Bash Homebrew non trovato dopo l'installazione: {bash}")
        version = run_required_command(
            [str(bash), "--version"], cwd=root, runner=runner,
            label="Verifica Bash Homebrew",
        )
        parsed = parse_version(_output(version))
        if not isinstance(minimum_major, int) or not parsed or parsed[0] < minimum_major:
            raise UpdateEnvironmentError(
                f"Bash Homebrew non soddisfa minimum_major_version={minimum_major}: "
                f"{_output(version) or 'versione sconosciuta'}"
            )
        reporter.ok(f"Bash Homebrew {_version_text(version)} verificato")


def update_rust_toolchain(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
) -> None:
    rustup = which("rustup")
    cargo = which("cargo")
    if not rustup:
        raise UpdateEnvironmentError("rustup non trovato: installare prima Rust da https://rustup.rs/.")
    if not cargo:
        raise UpdateEnvironmentError("Cargo non trovato nel PATH.")
    settings = macos_environment_settings(project_document, architecture)

    reporter.section("Aggiornamento rustup e componenti Rust")
    for raw_command in settings["rust_commands"]:
        arguments = shlex.split(raw_command)
        if not arguments:
            raise UpdateEnvironmentError("Comando Rust vuoto in project.json.")
        if arguments[0] == "rustup":
            arguments[0] = rustup
        if arguments[0] == rustup and "self" in arguments and "update" in arguments:
            result = run_optional_command(arguments, cwd=root, runner=runner)
            if result.returncode == 0:
                reporter.ok("rustup aggiornato")
            else:
                reporter.warn(
                    "rustup self update non riuscito; può essere gestito da un package manager esterno: "
                    + (_output(result) or "nessun dettaglio")
                )
            reporter.command_output(result)
        else:
            run_required_command(
                arguments, cwd=root, runner=runner,
                label=f"Esecuzione comando Rust configurato: {raw_command}",
            )
            reporter.ok(f"Comando Rust eseguito: {raw_command}")

    components = run_required_command(
        [rustup, "component", "list", "--toolchain", "stable", "--installed"],
        cwd=root, runner=runner, label="Inventario componenti Rust stable",
    )
    installed_components = {
        line.split("-", 1)[0] for line in (components.stdout or "").splitlines() if line.strip()
    }
    for component in settings["rust_components"]:
        if component in installed_components:
            reporter.ok(f"{component} già installato")
            continue
        run_required_command(
            [rustup, "component", "add", "--toolchain", "stable", component],
            cwd=root, runner=runner, label=f"Installazione componente Rust {component}",
        )
        reporter.ok(f"{component} installato")

    targets = run_required_command(
        [rustup, "target", "list", "--toolchain", "stable", "--installed"],
        cwd=root, runner=runner, label="Inventario target Rust stable",
    )
    installed_targets = set((targets.stdout or "").split())
    for target in settings["rust_targets"]:
        if target in installed_targets:
            reporter.ok(f"Target Rust {target} già installato")
            continue
        run_required_command(
            [rustup, "target", "add", "--toolchain", "stable", target],
            cwd=root, runner=runner, label=f"Installazione target Rust {target}",
        )
        reporter.ok(f"Target Rust {target} installato")

    trunk_arguments = shlex.split(settings["trunk_install_command"])
    if not trunk_arguments:
        raise UpdateEnvironmentError("trunk.install.command non contiene un comando.")
    if trunk_arguments[0] == "cargo":
        trunk_arguments[0] = cargo
    run_required_command(
        trunk_arguments, cwd=root, runner=runner,
        label="Installazione/aggiornamento Trunk secondo project.json",
    )
    reporter.ok("Trunk installato/aggiornato secondo project.json")


def update_vscode_extensions(
    root: Path,
    extensions: Sequence[str],
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
    lookup: Callable[[Sequence[str]], dict[str, str]] | None = None,
) -> None:
    code = which("code")
    if not code:
        reporter.warn("CLI code assente: aggiornamento estensioni VS Code saltato")
        return
    listing = run_optional_command(
        [code, "--list-extensions", "--show-versions"], cwd=root, runner=runner,
    )
    if listing.returncode != 0:
        reporter.warn(
            "Impossibile leggere le estensioni VS Code; aggiornamento saltato: "
            + (_output(listing) or "nessun dettaglio")
        )
        reporter.command_output(listing)
        return
    installed = _installed_extensions(listing.stdout or "")
    try:
        latest = {
            key.casefold(): value
            for key, value in (lookup or marketplace_versions)(extensions).items()
        }
        marketplace_available = True
    except Exception as error:
        latest = {}
        marketplace_available = False
        reporter.warn(f"Marketplace VS Code non consultabile: {error}")

    for extension in extensions:
        key = extension.casefold()
        command = extension_install_command(
            extension,
            installed.get(key) if key in installed else None,
            latest.get(key) if marketplace_available else None,
        )
        if command is None:
            current = installed.get(key)
            reporter.ok(
                f"{extension} {current} già aggiornata"
                if current
                else f"{extension}: versione Marketplace non verificabile, aggiornamento saltato"
            )
            continue
        command[0] = code
        result = run_optional_command(command, cwd=root, runner=runner)
        if result.returncode == 0:
            reporter.ok(f"Estensione VS Code installata/aggiornata: {extension}")
        else:
            reporter.warn(
                f"Aggiornamento estensione {extension} non riuscito: "
                f"{_output(result) or 'nessun dettaglio'}"
            )
        reporter.command_output(result)


def update_environment(
    root: Path,
    architecture: str,
    *,
    project_document: dict[str, Any],
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    output: Callable[[str], object],
    verbose: bool,
    marketplace_lookup: Callable[[Sequence[str]], dict[str, str]] | None = None,
) -> int:
    settings = macos_environment_settings(project_document, architecture)
    reporter = Reporter(output=output, verbose=verbose)
    reporter.section("Verifica iniziale ambiente (diagnostica)")
    check_environment(
        root, architecture, project_document=project_document,
        which=which, runner=runner, output=output, verbose=verbose,
    )
    output(
        "Verifica iniziale terminata; le anomalie correggibili saranno gestite "
        "dai passaggi di aggiornamento."
    )
    output("\nCiao-GUI | aggiornamento componenti | macOS")
    output(
        "Verranno gestite le formule, le toolchain, i target, i componenti e le estensioni "
        "dichiarati nelle sezioni attive di project.json."
    )
    output(
        "Non verranno eseguiti aggiornamenti generali di macOS, Xcode o di tutti i "
        "pacchetti Homebrew."
    )

    update_homebrew(
        root, architecture, project_document=project_document,
        which=which, runner=runner, reporter=reporter,
    )
    update_rust_toolchain(
        root, architecture, project_document=project_document,
        which=which, runner=runner, reporter=reporter,
    )
    update_playwright(
        root, project_document=project_document,
        which=which, runner=runner, reporter=reporter,
    )
    update_vscode_extensions(
        root, settings["extensions"], which=which, runner=runner,
        reporter=reporter, lookup=marketplace_lookup,
    )

    output("\nAggiornamento dei componenti gestiti da Ciao-GUI completato.")
    output("\n==== Verifica finale ambiente ====")
    final = check_environment(
        root, architecture, project_document=project_document,
        which=which, runner=runner, output=output, verbose=verbose,
    )
    if final.errors:
        output(
            f"ERRORE: la verifica finale ha rilevato {final.errors} errori "
            f"(avvisi: {final.warnings})."
        )
        return 1
    output("Verifica finale superata.")
    return 0


def parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verifica e aggiorna i componenti gestiti dell'ambiente macOS Ciao-GUI."
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="mostra l'output completo dei comandi e la diagnostica dettagliata",
    )
    add_config_argument(parser)
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None,
    *,
    script_file: str | Path = __file__,
    system: str | None = None,
    architecture: str | None = None,
    which: Callable[[str], str | None] | None = None,
    runner: Callable[..., subprocess.CompletedProcess[str]] | None = None,
    output: Callable[[str], object] = print,
) -> int:
    args = parse_arguments(argv)
    current_system = system or platform.system()
    if current_system != "Darwin":
        print(
            "Questo script è riservato a macOS; su Linux usare "
            "scripts/setup/update-environment/update-environment.py.",
            file=sys.stderr,
        )
        return 1

    current_architecture = architecture or platform.machine()
    find = which or shutil.which
    if not find("rustup"):
        print(
            "rustup non trovato: installare prima Rust dal sito ufficiale https://rustup.rs/.",
            file=sys.stderr,
        )
        return 1
    if not find("cargo"):
        print("Cargo non trovato nel PATH.", file=sys.stderr)
        return 1
    try:
        root = repository_root(script_file, which=find, runner=runner)
        project_document = load_project_config(root, args.config_path)
        macos_environment_settings(project_document, current_architecture)
        return update_environment(
            root, current_architecture, project_document=project_document,
            which=find, runner=runner, output=output, verbose=args.verbose,
        )
    except (UpdateEnvironmentError, ProjectConfigError, OSError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
,
        section.group(1),
    ) if section else None
    if not version or parse_version(version.group(1)) is None:
        raise UpdateEnvironmentError("rust-version non dichiarata in [workspace.package] di Cargo.toml.")
    return version.group(1)

if __name__ == "__main__":
    raise SystemExit(main())
