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
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Sequence
from urllib.request import Request, urlopen


REQUIRED_FORMULAS = ("bash", "xcodegen", "ios-deploy", "python", "python@3.14", "openssl@3")
RECOMMENDED_EXTENSIONS = (
    "openai.chatgpt",
    "rust-lang.rust-analyzer",
    "Slint.slint",
    "vadimcn.vscode-lldb",
    "ms-vscode.wasm-dwarf-debugging",
)
MINIMUM_RUST_VERSION = (1, 95, 0)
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


def ios_rust_targets(architecture: str) -> tuple[str, str]:
    """Target iOS per dispositivo e simulatore sull'architettura host corrente."""
    if architecture == "x86_64":
        return ("x86_64-apple-ios", "aarch64-apple-ios")
    if architecture in ("arm64", "aarch64"):
        return ("aarch64-apple-ios-sim", "aarch64-apple-ios")
    raise UpdateEnvironmentError(
        f"Architettura macOS non supportata per i target iOS: {architecture}"
    )


def brew_formula_command(
    formula: str,
    *,
    installed: bool,
    architecture: str,
    brew: str = "brew",
) -> list[str]:
    """Costruisce il singolo upgrade/install, compilando Bash su host Intel."""
    command = [brew, "upgrade" if installed else "install"]
    if formula in ("bash", "python@3.14") and architecture == "x86_64":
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


def marketplace_versions() -> dict[str, str]:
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
            for extension in RECOMMENDED_EXTENSIONS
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


def macos_playwright_settings(root: Path) -> dict[str, Any] | None:
    """Legge la configurazione Playwright macOS dalla fonte canonica project.json."""
    project_path = root / "project.json"
    try:
        project = json.loads(project_path.read_text(encoding="utf-8"))
        config = project["execution"]["environment"]["platform"]["macos"]["targets"]["web"]["modules"]["playwright"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as error:
        raise UpdateEnvironmentError(
            f"Configurazione Playwright macOS non valida in {project_path}: {error}"
        ) from error
    if not isinstance(config, dict):
        raise UpdateEnvironmentError("Configurazione Playwright macOS deve essere un oggetto.")
    if config.get("enabled") is not True:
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
    if not isinstance(virtualenv, str) or not virtualenv.strip():
        raise UpdateEnvironmentError("playwright.virtualenv deve essere una stringa non vuota.")
    if Path(virtualenv).is_absolute():
        raise UpdateEnvironmentError("playwright.virtualenv deve rimanere nella repository.")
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
) -> bool:
    """Verifica Python dedicato, virtualenv, pacchetto Playwright e Chromium."""
    config = macos_playwright_settings(root)
    if config is None:
        return True
    if not brew:
        reporter.warn("Playwright: Homebrew non disponibile per risolvere Python dedicato")
        return False

    prefix = run_optional_command(
        [brew, "--prefix", config["python_formula"]], cwd=root, runner=runner
    )
    if prefix.returncode != 0 or not (prefix.stdout or "").strip():
        reporter.warn(f"Playwright: formula {config['python_formula']} non disponibile")
        return False
    base_python = Path(prefix.stdout.strip()) / "bin" / config["python_executable"]
    if not base_python.is_file() or not _python_version_at_least(
        base_python, config["python_minimum"], root=root, runner=runner,
    ):
        reporter.warn(
            f"Playwright: {base_python} assente o inferiore a Python {config['python_minimum']}"
        )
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
    expected = re.findall(r"^\\s*Install location:\\s*(.+?)\\s*$", dry.stdout or "", re.M)
    listed = set(re.findall(r"(/[\\w./-]+)", listing.stdout or ""))
    missing = [
        os.path.normpath(item) for item in expected
        if os.path.normpath(item) not in listed or not Path(item).is_dir()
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
) -> None:
    """Crea il virtualenv Mac con la versione Python esplicita e installa Chromium."""
    config = macos_playwright_settings(root)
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
    if not check_playwright(root, reporter, brew=brew, runner=runner):
        raise UpdateEnvironmentError("Installazione Playwright/Chromium macOS incompleta.")


def check_macos(
    root: Path,
    architecture: str,
    reporter: Reporter,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> None:
    reporter.section("Integrità macOS")
    if _has(which, "diskutil"):
        result = run_optional_command(
            ["diskutil", "verifyVolume", "/"], cwd=root, runner=runner
        )
        if result.returncode == 0:
            reporter.ok("Filesystem del volume verificato")
        else:
            reporter.fail(
                f"diskutil verifyVolume /: {_output(result) or 'verifica non riuscita'}"
            )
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
    if brew:
        prefix = run_optional_command([brew, "--prefix", "bash"], cwd=root, runner=runner)
        bash_path = Path((prefix.stdout or "").strip()) / "bin" / "bash"
        if prefix.returncode == 0 and bash_path.is_file() and os.access(bash_path, os.X_OK):
            version = run_optional_command(
                [str(bash_path), "--version"], cwd=root, runner=runner
            )
            parsed = parse_version(_output(version))
            if version.returncode == 0 and parsed and parsed[0] >= 4:
                reporter.ok(f"Bash Homebrew {_version_text(version)} (richiesto >= 4)")
            else:
                reporter.fail(
                    f"Bash Homebrew non valido o obsoleto: "
                    f"{_output(version) or bash_path}"
                )
            reporter.command_output(version)
        else:
            reporter.fail("Bash Homebrew non installato; eseguire la task 30 UPDATE")
    else:
        reporter.fail("Homebrew mancante: necessario per gli strumenti macOS del progetto")

    _command_check(
        reporter, command=["xcodegen", "--version"], label="XcodeGen",
        cwd=root, which=which, runner=runner, unavailable="XcodeGen mancante",
    )
    _command_check(
        reporter, command=["python3", "--version"], label="Python",
        cwd=root, which=which, runner=runner, unavailable="Python 3 mancante",
    )
    check_playwright(root, reporter, brew=brew, runner=runner)
    _command_check(
        reporter, command=["openssl", "version"], label="OpenSSL",
        cwd=root, which=which, runner=runner, unavailable="OpenSSL mancante",
    )
    if _has(which, "ios-deploy"):
        reporter.ok("ios-deploy presente (Release iOS 15/16)")
    else:
        reporter.warn("ios-deploy assente (necessario soltanto per Release iOS 15/16)")

    rustup = which("rustup")
    if rustup:
        targets = run_optional_command(
            [rustup, "target", "list", "--installed"], cwd=root, runner=runner
        )
        installed = set((targets.stdout or "").split())
        for target in ios_rust_targets(architecture):
            if targets.returncode == 0 and target in installed:
                reporter.ok(f"Target Rust {target} presente")
            else:
                reporter.warn(f"Target Rust {target} mancante o non verificabile")
        reporter.command_output(targets)
    else:
        reporter.warn("rustup non disponibile: target Rust iOS non verificati")

    if brew:
        outdated = run_optional_command(
            [brew, "outdated", "--formula", "xcodegen", "ios-deploy"],
            cwd=root,
            runner=runner,
        )
        outdated_items = [line.strip() for line in (outdated.stdout or "").splitlines() if line.strip()]
        if outdated.returncode == 0 and not outdated_items:
            reporter.ok("Formula Homebrew xcodegen e ios-deploy aggiornate")
        elif outdated.returncode == 0:
            reporter.warn("Formula Homebrew aggiornabili: " + ", ".join(outdated_items))
        else:
            reporter.warn(f"brew outdated non riuscito: {_output(outdated) or 'errore'}")
        reporter.command_output(outdated)
    if _has(which, "softwareupdate"):
        updates = run_optional_command(
            ["softwareupdate", "--list"], cwd=root, runner=runner
        )
        if updates.returncode == 0:
            details = _output(updates)
            reporter.ok(
                "Elenco aggiornamenti Apple consultato"
                + (f": {details.splitlines()[0]}" if details else "")
            )
        else:
            reporter.warn(f"softwareupdate --list: {_output(updates) or 'controllo non riuscito'}")
        reporter.command_output(updates)

    if _has(which, "mount") and _has(which, "git"):
        mounts = run_optional_command(["mount"], cwd=root, runner=runner)
        if mounts.returncode == 0 and _mount_type_for_path(mounts.stdout or "", root) == "smbfs":
            filemode = run_optional_command(
                ["git", "-C", str(root), "config", "--local", "--get", "core.filemode"],
                cwd=root,
                runner=runner,
            )
            value = (filemode.stdout or "").strip().casefold()
            if filemode.returncode == 0 and value == "false":
                reporter.ok("Repository SMB: core.filemode=false configurato")
            else:
                reporter.warn(
                    "Repository SMB: core.filemode non impostato a false; "
                    f"configurazione rilevata: {value or 'assente'}"
                )
            reporter.command_output(filemode)


def check_rust_and_workspace(
    root: Path,
    reporter: Reporter,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
) -> None:
    reporter.section("Git, Rust e workspace")
    _command_check(
        reporter, command=["git", "--version"], label="Git",
        cwd=root, which=which, runner=runner, unavailable="Git non trovato nel PATH",
    )
    if _has(which, "git"):
        prefix = run_optional_command(
            ["git", "-C", str(root), "rev-parse", "--show-prefix"],
            cwd=root,
            runner=runner,
        )
        if prefix.returncode == 0 and not (prefix.stdout or "").strip():
            reporter.ok("Root Git corretta")
        else:
            reporter.fail(
                f"La directory attesa non coincide con la root Git: "
                f"{_output(prefix) or root}"
            )
    if (root / "Cargo.toml").is_file() and (root / "Cargo.lock").is_file():
        reporter.ok("Cargo.toml e Cargo.lock presenti nella root")
    else:
        reporter.fail("Cargo.toml o Cargo.lock non trovato nella root del repository")

    rustc = which("rustc")
    if rustc:
        result = run_optional_command([rustc, "--version"], cwd=root, runner=runner)
        version = parse_version(_output(result))
        if result.returncode == 0 and version and version >= MINIMUM_RUST_VERSION:
            reporter.ok(f"rustc {_version_text(result)} (MSRV 1.95)")
        elif result.returncode == 0 and version:
            reporter.fail(f"rustc {_version_text(result)} inferiore alla MSRV 1.95")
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
        active = run_optional_command(
            [rustup, "show", "active-toolchain"], cwd=root, runner=runner
        )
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

        components = run_optional_command(
            [rustup, "component", "list", "--installed"], cwd=root, runner=runner
        )
        component_names = {
            line.split("-", 1)[0]
            for line in (components.stdout or "").splitlines()
            if line.strip()
        }
        for component in ("rustfmt", "clippy"):
            if components.returncode == 0 and component in component_names:
                reporter.ok(f"{component} installato")
            else:
                reporter.warn(f"{component} mancante o non verificabile")
        reporter.command_output(components)

        targets = run_optional_command(
            [rustup, "target", "list", "--installed"], cwd=root, runner=runner
        )
        if targets.returncode == 0 and "wasm32-unknown-unknown" in (targets.stdout or "").split():
            reporter.ok("Target WebAssembly presente")
        else:
            reporter.warn("Target WebAssembly mancante o non verificabile")
        reporter.command_output(targets)
    else:
        reporter.fail("rustup non trovato nel PATH")

    cargo = which("cargo")
    if cargo:
        metadata = run_optional_command(
            [cargo, "metadata", "--locked", "--no-deps", "--format-version", "1"],
            cwd=root,
            runner=runner,
        )
        if metadata.returncode == 0:
            reporter.ok("Workspace Cargo/Cargo.lock coerenti")
        else:
            reporter.fail(f"cargo metadata --locked: {_output(metadata) or 'controllo fallito'}")
        reporter.command_output(metadata)

    _command_check(
        reporter, command=["trunk", "--version"], label="Trunk (policy latest)",
        cwd=root, which=which, runner=runner, unavailable="Trunk non installato",
    )

    code = which("code")
    if not code:
        reporter.warn("CLI code assente: estensioni VS Code non controllate")
    else:
        extensions = run_optional_command(
            [code, "--list-extensions"], cwd=root, runner=runner
        )
        if extensions.returncode != 0:
            reporter.warn(f"Impossibile leggere le estensioni VS Code: {_output(extensions)}")
        else:
            installed = {line.strip().casefold() for line in (extensions.stdout or "").splitlines()}
            for extension in RECOMMENDED_EXTENSIONS:
                if extension.casefold() in installed:
                    reporter.ok(f"Estensione {extension}")
                else:
                    reporter.warn(f"Estensione VS Code mancante: {extension}")
        reporter.command_output(extensions)


def check_environment(
    root: Path,
    architecture: str,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    output: Callable[[str], object],
    verbose: bool,
) -> Reporter:
    reporter = Reporter(output=output, verbose=verbose)
    reporter.section("Integrità macOS")
    check_macos(root, architecture, reporter, which=which, runner=runner)
    check_rust_and_workspace(root, reporter, which=which, runner=runner)
    reporter.section("Riepilogo controllo ambiente")
    reporter.summary()
    return reporter


def update_homebrew(
    root: Path,
    architecture: str,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
) -> None:
    brew = which("brew")
    if not brew:
        raise UpdateEnvironmentError(
            "Homebrew non trovato. Installarlo dalla procedura ufficiale https://brew.sh/."
        )
    reporter.section("Aggiornamento Homebrew")
    run_required_command([brew, "update"], cwd=root, runner=runner, label="brew update")
    reporter.ok("Indice Homebrew aggiornato")
    for formula in REQUIRED_FORMULAS:
        installed = run_optional_command(
            [brew, "list", "--formula", "--versions", formula],
            cwd=root,
            runner=runner,
        ).returncode == 0
        command = brew_formula_command(
            formula,
            installed=installed,
            architecture=architecture,
            brew=brew,
        )
        action = "Aggiornamento" if installed else "Installazione"
        run_required_command(
            command,
            cwd=root,
            runner=runner,
            label=f"{action} formula Homebrew {formula}",
        )
        reporter.ok(f"{action} formula Homebrew {formula}")

    prefix = run_required_command(
        [brew, "--prefix", "bash"],
        cwd=root,
        runner=runner,
        label="Risoluzione Bash Homebrew",
    )
    bash = Path((prefix.stdout or "").strip()) / "bin" / "bash"
    if not bash.is_file() or not os.access(bash, os.X_OK):
        raise UpdateEnvironmentError(f"Bash Homebrew non trovato dopo l'installazione: {bash}")
    version = run_required_command(
        [str(bash), "--version"],
        cwd=root,
        runner=runner,
        label="Verifica Bash Homebrew",
    )
    parsed = parse_version(_output(version))
    if not parsed or parsed[0] < 4:
        raise UpdateEnvironmentError(
            f"Bash Homebrew >= 4 richiesto; rilevato {_output(version) or 'versione sconosciuta'}"
        )
    reporter.ok(f"Bash Homebrew {_version_text(version)} verificato")


def update_rust_toolchain(
    root: Path,
    architecture: str,
    *,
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

    reporter.section("Aggiornamento rustup e componenti Rust")
    self_update = run_optional_command([rustup, "self", "update"], cwd=root, runner=runner)
    if self_update.returncode == 0:
        reporter.ok("rustup aggiornato")
    else:
        reporter.warn(
            "rustup self update non riuscito; può essere gestito da un package manager esterno: "
            + (_output(self_update) or "nessun dettaglio")
        )
    reporter.command_output(self_update)

    run_required_command(
        [rustup, "update", "stable"],
        cwd=root,
        runner=runner,
        label="Aggiornamento Rust stable",
    )
    reporter.ok("Toolchain Rust stable aggiornata")

    components = run_required_command(
        [rustup, "component", "list", "--toolchain", "stable", "--installed"],
        cwd=root,
        runner=runner,
        label="Inventario componenti Rust stable",
    )
    installed_components = {
        line.split("-", 1)[0]
        for line in (components.stdout or "").splitlines()
        if line.strip()
    }
    for component in ("rustfmt", "clippy"):
        if component in installed_components:
            reporter.ok(f"{component} già installato")
            continue
        run_required_command(
            [rustup, "component", "add", "--toolchain", "stable", component],
            cwd=root,
            runner=runner,
            label=f"Installazione componente Rust {component}",
        )
        reporter.ok(f"{component} installato")

    targets = run_required_command(
        [rustup, "target", "list", "--toolchain", "stable", "--installed"],
        cwd=root,
        runner=runner,
        label="Inventario target Rust stable",
    )
    installed_targets = set((targets.stdout or "").split())
    required_targets = ("wasm32-unknown-unknown", *ios_rust_targets(architecture))
    for target in required_targets:
        if target in installed_targets:
            reporter.ok(f"Target Rust {target} già installato")
            continue
        run_required_command(
            [rustup, "target", "add", "--toolchain", "stable", target],
            cwd=root,
            runner=runner,
            label=f"Installazione target Rust {target}",
        )
        reporter.ok(f"Target Rust {target} installato")

    run_required_command(
        [cargo, "+stable", "install", "--locked", "trunk"],
        cwd=root,
        runner=runner,
        label="Installazione/aggiornamento Trunk",
    )
    reporter.ok("Trunk installato o aggiornato alla release stabile")


def update_vscode_extensions(
    root: Path,
    *,
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    reporter: Reporter,
    lookup: Callable[[], dict[str, str]] = marketplace_versions,
) -> None:
    code = which("code")
    if not code:
        reporter.warn("CLI code assente: aggiornamento estensioni VS Code saltato")
        return
    listing = run_optional_command(
        [code, "--list-extensions", "--show-versions"],
        cwd=root,
        runner=runner,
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
        latest = {key.casefold(): value for key, value in lookup().items()}
        marketplace_available = True
    except Exception as error:  # Marketplace non disponibile: non bloccare gli altri strumenti.
        latest = {}
        marketplace_available = False
        reporter.warn(f"Marketplace VS Code non consultabile: {error}")

    for extension in RECOMMENDED_EXTENSIONS:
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
    which: Callable[[str], str | None],
    runner: Callable[..., subprocess.CompletedProcess[str]] | None,
    output: Callable[[str], object],
    verbose: bool,
    marketplace_lookup: Callable[[], dict[str, str]] = marketplace_versions,
) -> int:
    reporter = Reporter(output=output, verbose=verbose)
    reporter.section("Verifica iniziale ambiente (diagnostica)")
    initial = check_environment(
        root,
        architecture,
        which=which,
        runner=runner,
        output=output,
        verbose=verbose,
    )
    output(
        "Verifica iniziale terminata; le anomalie correggibili saranno gestite "
        "dai passaggi di aggiornamento."
    )

    output("\nCiao-GUI | aggiornamento componenti | macOS")
    output(
        "Verranno gestiti soltanto: Bash Homebrew, XcodeGen, ios-deploy, Python 3, "
        "OpenSSL 3, Python 3.14 e Playwright/Chromium per Web E2E, Rust stable, "
        "rustfmt, clippy, WebAssembly, target Rust iOS, Trunk ed estensioni VS Code raccomandate."
    )
    output(
        "Non verranno eseguiti aggiornamenti generali di macOS, Xcode o di tutti i "
        "pacchetti Homebrew; non verranno predisposti componenti Linux/Android."
    )

    update_homebrew(root, architecture, which=which, runner=runner, reporter=reporter)
    update_rust_toolchain(root, architecture, which=which, runner=runner, reporter=reporter)
    update_playwright(root, which=which, runner=runner, reporter=reporter)
    update_vscode_extensions(
        root,
        which=which,
        runner=runner,
        reporter=reporter,
        lookup=marketplace_lookup,
    )

    output("\nAggiornamento dei componenti gestiti da Ciao-GUI completato.")
    output("\n==== Verifica finale ambiente ====")
    final = check_environment(
        root,
        architecture,
        which=which,
        runner=runner,
        output=output,
        verbose=verbose,
    )
    if final.errors:
        output(
            f"ERRORE: la verifica finale ha rilevato {final.errors} errori "
            f"(avvisi: {final.warnings})."
        )
        return 1
    output("Verifica finale superata.")
    return 0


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
    parser = argparse.ArgumentParser(
        description="Verifica e aggiorna i componenti gestiti dell'ambiente macOS Ciao-GUI."
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="mostra l'output completo dei comandi e la diagnostica dettagliata",
    )
    args = parser.parse_args(argv)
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
        print("rustup non trovato: installare prima Rust dal sito ufficiale https://rustup.rs/.", file=sys.stderr)
        return 1
    if not find("cargo"):
        print("Cargo non trovato nel PATH.", file=sys.stderr)
        return 1
    try:
        ios_rust_targets(current_architecture)
        root = repository_root(script_file, which=find, runner=runner)
        return update_environment(
            root,
            current_architecture,
            which=find,
            runner=runner,
            output=output,
            verbose=args.verbose,
        )
    except (UpdateEnvironmentError, OSError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
