#!/usr/bin/env python3
"""Diagnostica e aggiornamento selettivo degli strumenti Ciao-GUI su Linux."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import shlex
import stat
import subprocess
try:
    import tomllib
except ModuleNotFoundError:  # Python minimo non ancora soddisfatto.
    tomllib = None
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.common.project_config import ProjectConfigError, add_config_argument, load_project_config, load_vscode_extensions, resolve_build_layout_path

SILENT = False
VERBOSE = False
COLLECT_DIAGNOSTICS = True
DIAGNOSTIC_ERRORS: list[str] = []
DIAGNOSTIC_WARNINGS: list[str] = []
SUMMARY_RESULTS: list[dict[str, str]] = []
LAST_CHECK_RESULTS: list[dict[str, str]] = []
ACTIVE_PHASE = "Configurazione e selezione target"
ERROR_OUTPUT_PATTERN = re.compile(r"\b(?:error|errore|exception|traceback|fatal)\b", re.IGNORECASE)
WARNING_OUTPUT_PATTERN = re.compile(
    r"\b(?:warn(?:ing)?s?|avvis[oi]|attenzion[ei])\b|\b[a-z][a-z0-9_]*warning\b",
    re.IGNORECASE,
)
SCRIPT_DIR = Path(__file__).resolve().parent
PLATFORMS = ("linux",)
ACTIVE_PROJECT_DOCUMENT: dict[str, Any] | None = None
EXTENSIONS: tuple[str, ...] = ()


class ConfigError(ValueError):
    pass


def apply_shared_settings(project_document: dict[str, Any]) -> None:
    """Carica il documento del progetto e le raccomandazioni VS Code canoniche."""
    global EXTENSIONS, ACTIVE_PROJECT_DOCUMENT
    ACTIVE_PROJECT_DOCUMENT = project_document
    EXTENSIONS = load_vscode_extensions(ROOT)

class OperationError(RuntimeError):
    pass


def collect_diagnostics(output: str) -> None:
    """Conserva errori e warning da mostrare nel riepilogo essenziale."""
    if SILENT or VERBOSE or not COLLECT_DIAGNOSTICS:
        return
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if ERROR_OUTPUT_PATTERN.search(line) and line not in DIAGNOSTIC_ERRORS:
            DIAGNOSTIC_ERRORS.append(line)
        elif WARNING_OUTPUT_PATTERN.search(line) and line not in DIAGNOSTIC_WARNINGS:
            DIAGNOSTIC_WARNINGS.append(line)


def add_summary_result(name: str, status: str, detail: str | None = None) -> None:
    item = {"name": name, "status": status}
    if detail:
        item["detail"] = detail
    SUMMARY_RESULTS.append(item)


def emit_summary() -> None:
    """Riepiloga i controlli realmente eseguiti e le diagnostiche residue."""
    if SILENT:
        return
    print("\n===== RIEPILOGO UPDATE-ENVIRONMENT =====")
    if not VERBOSE:
        if DIAGNOSTIC_ERRORS:
            print("ERRORI:")
            for line in DIAGNOSTIC_ERRORS:
                print(f"[ERROR] {line}")
        if DIAGNOSTIC_WARNINGS:
            print("WARNING:")
            for line in DIAGNOSTIC_WARNINGS:
                print(f"[WARNING] {line}")

    for status in ("FAIL", "BLOCKED", "PASS", "SKIP"):
        for item in SUMMARY_RESULTS:
            if item["status"] != status:
                continue
            detail = f" — {item['detail']}" if item.get("detail") else ""
            print(f"[{status}] {item['name']}{detail}")

    counts = {
        status: sum(item["status"] == status for item in SUMMARY_RESULTS)
        for status in ("PASS", "FAIL", "BLOCKED", "SKIP")
    }
    print(" ".join(f"{key}={value}" for key, value in counts.items()))


def command(args: Sequence[str], *, cwd: Path = ROOT, capture: bool = True,
            capture_stderr: bool = False, display_captured_output: bool = True,
            check: bool = True, input_text: str | None = None,
            timeout: int | None = None) -> subprocess.CompletedProcess[str]:
    arguments = [str(value) for value in args]
    is_sudo = bool(arguments) and Path(arguments[0]).name == "sudo"
    if capture:
        stdout_target = subprocess.PIPE
        stderr_target = subprocess.PIPE if capture_stderr else subprocess.STDOUT
    elif SILENT:
        stdout_target = stderr_target = subprocess.DEVNULL
    elif VERBOSE:
        stdout_target = stderr_target = None
    else:
        stdout_target = subprocess.PIPE
        # sudo may prompt for a password: keep its stderr visible.
        stderr_target = None if is_sudo else subprocess.PIPE

    try:
        result = subprocess.run(
            arguments, cwd=cwd, text=True,
            stdout=stdout_target, stderr=stderr_target,
            input=input_text, check=False, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise OperationError(f"Impossibile eseguire {' '.join(arguments)}: {error}") from error

    if capture and VERBOSE and display_captured_output:
        if isinstance(result.stdout, str) and result.stdout:
            sys.stdout.write(result.stdout)
            sys.stdout.flush()
        if isinstance(result.stderr, str) and result.stderr:
            sys.stderr.write(result.stderr)
            sys.stderr.flush()
    elif not SILENT and not VERBOSE:
        if isinstance(result.stdout, str):
            collect_diagnostics(result.stdout)
        if isinstance(result.stderr, str):
            collect_diagnostics(result.stderr)

    if check and result.returncode:
        output = "\n".join(
            value.strip() for value in (result.stdout, result.stderr)
            if isinstance(value, str) and value.strip()
        )
        raise OperationError(
            output or f"Comando terminato con exit code {result.returncode}: {' '.join(arguments)}"
        )
    return result

def has(name: str) -> bool:
    return shutil.which(name) is not None


def require(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise OperationError(f"Comando richiesto non trovato: {name}")
    return path


def say(message: str = "") -> None:
    if SILENT:
        return
    if VERBOSE:
        print(message, flush=True)
    else:
        collect_diagnostics(message)

def section(title: str) -> None:
    say(f"\n==== {title} ====")


def version_tuple(value: str) -> tuple[int, ...] | None:
    match = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?(?:-ext(\d+))?", value)
    if not match:
        return None
    parts = tuple(int(part or 0) for part in match.groups()[:4])
    extension = match.group(5)
    return parts + ((int(extension),) if extension else ())


def check_python(minimum_version: str) -> tuple[int, int, int] | None:
    section("Python per gli script di test")
    if not isinstance(minimum_version, str) or re.fullmatch(r"\d+(?:\.\d+){1,2}", minimum_version) is None:
        raise ConfigError("common.executables.python.minimum_version deve essere una versione major.minor[.patch].")
    required = tuple(int(part) for part in minimum_version.split("."))
    version = tuple(sys.version_info[:len(required)])
    version_text = ".".join(map(str, sys.version_info[:3]))
    if version >= required:
        say(f"[OK] Python {version_text} (richiesto >= {minimum_version})")
        return tuple(sys.version_info[:3])
    say(f"[ERRORE] Python {version_text}: richiesto >= {minimum_version}")
    return None


def configured_project_path(value: Any, label: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{label} deve essere una stringa non vuota in project.json.")
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(ROOT.resolve())
    except ValueError as error:
        raise ConfigError(f"{label} deve rimanere all'interno della repository: {value!r}.") from error
    return resolved


def check_playwright(config: dict[str, Any]) -> bool | None:
    """Verifica Playwright nel Python globale e i browser nella cache utente.

    Restituisce None quando pip non è disponibile e il controllo non è eseguibile.
    """
    section("Playwright e Chromium per Web E2E")
    if not isinstance(config, dict):
        raise ConfigError("Configurazione Playwright mancante o non valida.")

    minimum = config.get("python_minimum")
    if not isinstance(minimum, str) or re.fullmatch(r"\d+(?:\.\d+){1,2}", minimum) is None:
        raise ConfigError("playwright.python_minimum non è una versione valida.")
    required = tuple(int(part) for part in minimum.split("."))
    if tuple(sys.version_info[:len(required)]) < required:
        say(f"[AVVISO] Python globale inferiore al minimo Playwright {minimum}")
        return False

    python = Path(sys.executable)
    browsers = config.get("browsers")
    packages = config.get("packages")
    if not isinstance(browsers, list) or not browsers or not all(
        isinstance(item, str) and item.strip() for item in browsers
    ):
        raise ConfigError("playwright.browsers deve essere un elenco non vuoto di stringhe.")
    if not isinstance(packages, list) or not packages or not all(
        isinstance(item, str) and item.strip() for item in packages
    ):
        raise ConfigError("playwright.packages deve essere un elenco non vuoto di stringhe.")

    pip_result = command(
        [python, "-m", "pip", "--version"],
        check=False,
        display_captured_output=False,
    )
    if pip_result.returncode:
        say(f"[BLOCCATO] Impossibile verificare Playwright: pip non disponibile nell'interprete globale {python}")
        return None
    say(f"[OK] pip disponibile: {(pip_result.stdout or '').strip()}")

    result = command(
        [python, "-m", "pip", "show", *packages],
        check=False,
        display_captured_output=False,
    )
    if result.returncode:
        say("[AVVISO] Pacchetti Playwright mancanti nel site-packages utente del Python globale")
        return False
    dry = command([python, "-m", "playwright", "install", "--dry-run", *browsers], check=False)
    listing = command([python, "-m", "playwright", "install", "--list"], check=False)
    expected = re.findall(r"^\s*Install location:\s*(.+?)\s*$", dry.stdout or "", re.M)
    listed = set(re.findall(r"(/[\w./-]+)", listing.stdout or ""))
    missing = [
        os.path.normpath(item) for item in expected
        if os.path.normpath(item) not in listed or not Path(item).is_dir()
    ]
    if dry.returncode == 0 and listing.returncode == 0 and expected and not missing:
        say(f"[OK] Playwright e {len(expected)} revisioni/componenti browser presenti")
        return True
    say("[AVVISO] Revisioni Chromium/componenti ausiliari Playwright mancanti o non coerenti")
    return False


def cargo_minimum_rust_version() -> tuple[int, ...] | None:
    cargo_manifest = ROOT / "Cargo.toml"
    if not cargo_manifest.is_file():
        return None
    if tomllib is None:
        raise ConfigError("Interprete Python privo del modulo tomllib; controllare il minimo dichiarato in project.json.")
    try:
        document = tomllib.loads(cargo_manifest.read_text(encoding="utf-8"))
        value = document["workspace"]["package"]["rust-version"]
    except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise ConfigError(f"Impossibile leggere workspace.package.rust-version da Cargo.toml: {error}") from error
    parsed = version_tuple(value) if isinstance(value, str) else None
    if parsed is None:
        raise ConfigError("Cargo.toml workspace.package.rust-version non è una versione valida.")
    return parsed


def rustup_toolchain_matches(active: str, expected: str) -> bool:
    """Confronta il canale configurato evitando falsi positivi come stable/unstable."""
    if not isinstance(active, str) or not isinstance(expected, str) or not expected.strip():
        return False
    actual = active.strip().split(maxsplit=1)[0] if active.strip() else ""
    return actual == expected or actual.startswith(expected + "-")


def check_rust(
    *,
    strict: bool = False,
    check_components: bool,
    check_trunk: bool,
    check_vscode: bool,
    rust_targets: Sequence[str],
    rust_toolchain: str | None = None,
    rust_components: Sequence[str] = (),
    trunk_minimum_version: str | None = None,
) -> bool:
    section("Git, Rust e workspace")
    ok = True
    for name in ("git", "rustup"):
        if has(name):
            result = command([name, "--version"], check=False)
            say(f"[OK] {result.stdout.strip().splitlines()[0]}" if result.stdout else f"[AVVISO] Versione {name} non leggibile")
        else:
            say(f"[ERRORE] {name} non trovato")
            ok = False
    if not isinstance(rust_toolchain, str) or not rust_toolchain.strip():
        raise ConfigError("common.components.rust.toolchain deve essere dichiarata per verificare Rust.")
    for name in ("cargo", "rustc"):
        if has(name):
            result = command([name, f"+{rust_toolchain}", "--version"], check=False)
            say(
                f"[OK] {result.stdout.strip().splitlines()[0]}"
                if result.returncode == 0 and result.stdout
                else f"[ERRORE] Versione {name} +{rust_toolchain} non leggibile"
            )
            if result.returncode:
                ok = False
        else:
            say(f"[ERRORE] {name} non trovato")
            ok = False
    if not (ROOT / "Cargo.toml").is_file() or not (ROOT / "Cargo.lock").is_file():
        say("[ERRORE] Cargo.toml o Cargo.lock non trovato nella root")
        ok = False
    elif has("cargo"):
        metadata = command([
            "cargo", f"+{rust_toolchain}", "metadata", "--locked", "--no-deps", "--format-version", "1",
        ], check=False, display_captured_output=False)
        if metadata.returncode:
            say(f"[ERRORE] cargo +{rust_toolchain} metadata --locked non riuscito")
            ok = False
        else:
            say(f"[OK] Workspace Cargo/Cargo.lock coerenti con {rust_toolchain}")
    try:
        minimum_rust = cargo_minimum_rust_version()
    except ConfigError as error:
        say(f"[ERRORE] {error}")
        minimum_rust = None
        ok = False
    if minimum_rust is None and tomllib is not None:
        say("[ERRORE] MSRV non dichiarata in Cargo.toml workspace.package.rust-version")
        ok = False
    if has("rustc"):
        rust_version = command(["rustc", f"+{rust_toolchain}", "--version"], check=False).stdout.strip()
        found = version_tuple(rust_version)
        if found and minimum_rust and found >= minimum_rust:
            say(f"[OK] {rust_version} (richiesto >= {'.'.join(map(str, minimum_rust))})")
        else:
            required = ".".join(map(str, minimum_rust)) if minimum_rust else "non dichiarata"
            say(f"[ERRORE] {rust_version or 'rustc non disponibile'}: richiesto >= {required}")
            ok = False
    if has("rustup") and rust_toolchain:
        active_result = command(["rustup", "show", "active-toolchain"], check=False)
        active = active_result.stdout.strip()
        toolchain_ok = active_result.returncode == 0 and rustup_toolchain_matches(active, rust_toolchain)
        say(
            f"[OK] Toolchain {rust_toolchain} attiva: {active}"
            if toolchain_ok else
            f"[AVVISO] Toolchain attiva diversa da {rust_toolchain}: {active or 'non rilevata'}"
        )
        ok = ok and (toolchain_ok or not strict)
        if check_components:
            if not rust_components:
                raise ConfigError("common.components.rust.items deve dichiarare i componenti Rust richiesti.")
            components_result = command([
                "rustup", "component", "list", "--toolchain", rust_toolchain, "--installed",
            ], check=False)
            components = components_result.stdout.splitlines()
            for item in rust_components:
                present = components_result.returncode == 0 and any(
                    line.startswith(item + "-") for line in components
                )
                say(f"[OK] {item} installato" if present else f"[AVVISO] {item} mancante")
                ok = ok and (present or not strict)
        if rust_targets:
            targets_result = command([
                "rustup", "target", "list", "--toolchain", rust_toolchain, "--installed",
            ], check=False)
            installed = targets_result.stdout.splitlines()
            for target in rust_targets:
                present = targets_result.returncode == 0 and target in installed
                say(f"[OK] Target Rust {target}" if present else f"[AVVISO] Target Rust {target} mancante")
                ok = ok and (present or not strict)
    elif check_components or rust_targets:
        raise ConfigError("common.components.rust.toolchain deve essere dichiarata per verificare componenti o target Rust.")
    if check_trunk:
        if not isinstance(trunk_minimum_version, str) or version_tuple(trunk_minimum_version) is None:
            raise ConfigError("trunk.minimum_version deve essere dichiarata in project.json.")
        if has("trunk"):
            trunk_version = command(["trunk", "--version"], check=False).stdout.strip()
            parsed = version_tuple(trunk_version)
            minimum = version_tuple(trunk_minimum_version)
            trunk_ok = bool(parsed and minimum and parsed >= minimum)
            say(
                f"[OK] Trunk {trunk_version} (richiesto >= {trunk_minimum_version})"
                if trunk_ok else f"[AVVISO] Trunk non conforme: {trunk_version} (richiesto >= {trunk_minimum_version})"
            )
            ok = ok and (trunk_ok or not strict)
        else:
            say("[AVVISO] Trunk non installato")
            ok = ok and not strict
    if check_vscode and has("code"):
        installed_extensions = command(["code", "--list-extensions"], check=False).stdout.lower().splitlines()
        for extension in EXTENSIONS:
            say(f"[OK] Estensione {extension}" if extension.lower() in installed_extensions else f"[AVVISO] Estensione VS Code mancante: {extension}")
    elif check_vscode:
        say("[AVVISO] CLI code assente: estensioni VS Code non controllate")
    return ok


def sdk_package_listing(android_cli: str, sdk: Path, pattern: str) -> list[str]:
    result = command(
        [android_cli, f"--sdk={sdk}", "sdk", "list", "--all", pattern],
        check=False,
    )
    if result.returncode:
        raise OperationError(f"Impossibile interrogare i pacchetti Android SDK ({pattern}): {result.stdout}")
    packages: list[str] = []
    for line in (result.stdout or "").splitlines():
        match = re.match(r"^\s*((?:platforms/android-[0-9.]+(?:-ext[0-9]+)?)|(?:build-tools/[0-9.]+)|(?:ndk/[0-9.]+)|(?:system-images/android-[^\s]+))\s+", line)
        if match:
            packages.append(match.group(1))
    return list(dict.fromkeys(packages))


def latest_sdk_package(android_cli: str, sdk: Path, pattern: str) -> str:
    packages = sdk_package_listing(android_cli, sdk, pattern)
    if not packages:
        raise OperationError(f"Nessun pacchetto SDK stabile disponibile per {pattern}.")
    def package_version(package: str) -> tuple[int, ...]:
        value = package.rsplit("/", 1)[-1]
        if value.startswith("android-"):
            value = value.removeprefix("android-")
        parsed = version_tuple(value)
        if parsed is None:
            raise OperationError(f"Versione non interpretabile nel pacchetto SDK {package!r}.")
        return parsed
    return max(packages, key=package_version)


def latest_android_system_image(android_cli: str, sdk: Path) -> str:
    # Accetta soltanto API numeriche che hanno una SDK Platform stabile.
    # Questo esclude esplicitamente directory preview/canary anche se compaiono
    # nell'elenco dei pacchetti installati.
    stable_apis: set[str] = set()
    for package in sdk_package_listing(android_cli, sdk, "platforms/android-*"):
        match = re.fullmatch(r"platforms/android-(\d+(?:\.\d+)*(?:-ext\d+)?)", package)
        if match:
            stable_apis.add(match.group(1))

    packages: list[str] = []
    for package in sdk_package_listing(
        android_cli, sdk, "system-images/android-*/google_apis*/x86_64"
    ):
        match = re.fullmatch(
            r"system-images/android-(\d+(?:\.\d+)*(?:-ext\d+)?)/(google_apis|google_apis_ps16k)/x86_64",
            package,
        )
        if match and match.group(1) in stable_apis:
            packages.append(package)

    if not packages:
        raise OperationError("Nessuna system image stabile Google APIs x86_64 disponibile.")

    def key(package: str) -> tuple[tuple[int, ...], int, str]:
        parts = package.split("/")
        api = version_tuple(parts[1].removeprefix("android-"))
        if api is None:
            raise OperationError(f"Versione API non interpretabile nella system image {package!r}.")
        preferred = 1 if parts[2] == "google_apis_ps16k" else 0
        return api, preferred, package

    return max(packages, key=key)


def gradle_release_metadata() -> dict[str, str]:
    try:
        with urllib.request.urlopen("https://services.gradle.org/versions/current", timeout=30) as response:
            metadata = json.load(response)
    except (OSError, json.JSONDecodeError) as error:
        raise OperationError(f"Impossibile determinare la release stabile corrente di Gradle: {error}") from error
    version = metadata.get("version")
    download_url = metadata.get("downloadUrl")
    checksum_url = metadata.get("checksumUrl")
    if (
        not isinstance(version, str)
        or version_tuple(version) is None
        or not isinstance(download_url, str)
        or not download_url.startswith("https://services.gradle.org/")
        or not isinstance(checksum_url, str)
        or not checksum_url.startswith("https://services.gradle.org/")
        or metadata.get("current") is not True
        or metadata.get("snapshot") is True
        or metadata.get("broken") is True
    ):
        raise OperationError("Metadati della release stabile Gradle non validi o non attendibili.")
    try:
        with urllib.request.urlopen(checksum_url, timeout=30) as response:
            checksum = response.read().decode("ascii").strip().split()[0]
    except (OSError, UnicodeDecodeError, IndexError) as error:
        raise OperationError(f"Checksum ufficiale Gradle non disponibile: {error}") from error
    if not re.fullmatch(r"[0-9a-fA-F]{64}", checksum):
        raise OperationError("Checksum SHA-256 ufficiale Gradle non valido.")
    return {"version": version, "download_url": download_url, "checksum": checksum}


def jdk_versions_compatible(java_major: int, javac_major: int, minimum_major: int) -> bool:
    """Richiede java/javac coerenti e non inferiori al minimo configurato."""
    return (
        java_major >= minimum_major
        and javac_major >= minimum_major
        and java_major == javac_major
    )


def check_linux(
    *,
    strict: bool = False,
    selected_targets: set[str],
    apt_packages: Sequence[str],
    check_android_sdk: bool,
    check_gradle: bool,
    gradle_module: dict[str, Any] | None = None,
    jdk_minimum_major: int | None = None,
) -> bool:
    section("Integrità Linux")
    if check_android_sdk and (
        isinstance(jdk_minimum_major, bool)
        or not isinstance(jdk_minimum_major, int)
        or jdk_minimum_major < 1
    ):
        raise ConfigError("android.sdk.jdk.minimum_major_version deve essere un intero positivo.")
    errors = 0
    issue = "ERRORE" if strict else "AVVISO"
    if has("dpkg"):
        audit = command(["dpkg", "--audit"], check=False).stdout.strip()
        say("[OK] dpkg senza pacchetti incompleti" if not audit else f"[ERRORE] dpkg: {audit}")
        errors += bool(audit)
    if has("apt-get"):
        is_root = os.geteuid() == 0
        if is_root:
            result = command(["apt-get", "check"], check=False)
        elif has("sudo"):
            result = command(["sudo", "-n", "apt-get", "check"], check=False)
        else:
            result = None
        if result is None:
            say("[AVVISO] Controllo APT non eseguito: privilegi amministrativi non disponibili")
        else:
            say("[OK] APT dipendenze coerenti" if result.returncode == 0 else "[AVVISO] Controllo APT non verificabile o dipendenze non coerenti")
            errors += result.returncode != 0 and is_root
    if has("systemctl"):
        failed = command(["systemctl", "--failed", "--no-legend", "--plain"], check=False)
        if failed.returncode == 0:
            say("[OK] Nessuna unità systemd in stato failed" if not failed.stdout.strip() else f"[AVVISO] Unità systemd failed: {failed.stdout.strip().replace(chr(10), ' ')}")
    if has("journalctl"):
        journal = command(["journalctl", "--verify"], check=False)
        say("[OK] Journal systemd integro" if journal.returncode == 0 else "[AVVISO] journalctl --verify segnala errori o accesso incompleto")

    packages = list(dict.fromkeys(apt_packages))
    missing = []
    if has("dpkg-query"):
        missing = [name for name in packages if command(
            ["dpkg-query", "-W", "-f=${db:Status-Status}", name],
            check=False, display_captured_output=False,
        ).stdout.strip() != "installed"]
    else:
        missing = list(packages)
    say("[OK] Pacchetti APT richiesti installati" if not missing else f"[{issue}] Pacchetti APT mancanti: " + " ".join(missing))
    errors += bool(missing and strict)
    if packages and has("apt-get"):
        simulation = command(["apt-get", "-s", "install", "--only-upgrade", *packages], check=False)
        upgrades = re.findall(r"^Inst (\S+)", simulation.stdout or "", re.M)
        say("[OK] Nessun aggiornamento APT rilevato per i pacchetti richiesti" if simulation.returncode == 0 and not upgrades else "[AVVISO] Aggiornamenti APT: " + " ".join(upgrades))

    if check_android_sdk:
        section("Android SDK, NDK e JDK")
        sdk = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or Path.home() / "Android/Sdk").expanduser()
        say(f"[OK] Android SDK: {sdk}" if sdk.is_dir() else f"[{issue}] Android SDK non trovato: {sdk}")
        errors += not sdk.is_dir() and strict
        android_cli = android_cli_path()
        latest_platform = latest_build_tools = latest_ndk = ""
        if not android_cli:
            say(f"[{issue}] Android CLI non trovata nel PATH o nelle directory locali standard")
            errors += strict
        else:
            try:
                latest_platform = latest_sdk_package(android_cli, sdk, "platforms/android-*")
                latest_build_tools = latest_sdk_package(android_cli, sdk, "build-tools/*")
                latest_ndk = latest_sdk_package(android_cli, sdk, "ndk/*")
                say(f"[OK] Release stabile Android SDK rilevata: {latest_platform}, {latest_build_tools}, {latest_ndk}")
            except OperationError as error:
                say(f"[{issue}] Impossibile verificare le release Android stabili: {error}")
                errors += strict
        required_files = (
            sdk / latest_platform / "android.jar" if latest_platform else sdk / "platforms",
            sdk / latest_build_tools / "aapt2" if latest_build_tools else sdk / "build-tools",
            sdk / latest_ndk / "source.properties" if latest_ndk else sdk / "ndk",
            sdk / "platform-tools/adb",
            sdk / "emulator/emulator",
        )
        for item in required_files:
            present = item.exists()
            say(f"[OK] {item.relative_to(sdk)} presente" if present else f"[{issue}] {item.relative_to(sdk)} assente")
            errors += not present and strict
        java_home_value = os.environ.get("ANDROID_JAVA_HOME") or os.environ.get("JAVA_HOME")
        java_home = Path(java_home_value).expanduser() if java_home_value else None
        java = java_home / "bin/java" if java_home else Path(shutil.which("java") or "/nonexistent")
        javac = java_home / "bin/javac" if java_home else Path(shutil.which("javac") or "/nonexistent")
        if java.is_file() and javac.is_file():
            jv = command([java, "-version"], check=False).stdout
            jcv = command([javac, "-version"], check=False).stdout
            java_match = re.search(r'version "([0-9]+)', jv)
            javac_match = re.search(r"javac ([0-9]+)", jcv)
            java_major = int(java_match.group(1)) if java_match else 0
            javac_major = int(javac_match.group(1)) if javac_match else 0
            jdk_ok = jdk_versions_compatible(java_major, javac_major, jdk_minimum_major)
            say(
                f"[OK] JDK {java_major} (minimo {jdk_minimum_major})"
                if jdk_ok else
                f"[{issue}] JDK non conforme: java {java_major}, javac {javac_major}; minimo {jdk_minimum_major}"
            )
            errors += not jdk_ok and strict
        else:
            say(f"[{issue}] JDK non trovato: servono java e javac (minimo {jdk_minimum_major})")
            errors += strict
        avd_home = configured_avd_home()
        avd_names = installed_avd_names(sdk)
        if avd_names:
            say(f"[OK] AVD installati ({len(avd_names)}): " + ", ".join(avd_names))
            configs = [avd_config_path(name, avd_home) for name in avd_names]
            for avd_name, avd_config in zip(avd_names, configs):
                if not avd_config.is_file():
                    say(f"[AVVISO] Configurazione AVD non trovata: {avd_config}")
                    continue
                image_match = re.search(
                    r"^image[.]sysdir[.]1=(.+)$",
                    avd_config.read_text(encoding="utf-8", errors="replace"), re.M,
                )
                if image_match:
                    image_dir = sdk / image_match.group(1).strip().strip("/")
                    image_ok = image_dir.is_dir()
                    say(
                        f"[OK] System image {avd_name}: {image_dir}"
                        if image_ok else f"[{issue}] System image AVD assente ({avd_name}): {image_dir}"
                    )
                    errors += not image_ok and strict
        else:
            say("[AVVISO] Nessun AVD installato rilevato da emulator -list-avds")
    if check_gradle:
        try:
            gradle_root, _ = gradle_installation_paths(gradle_module or {})
            metadata = gradle_release_metadata()
            version = metadata["version"]
            gradle = gradle_root / f"gradle-{version}" / "bin/gradle"
            gradle_result = command([gradle, "--version"], check=False) if gradle.is_file() else None
            gradle_ok = bool(
                gradle_result and gradle_result.returncode == 0
                and f"Gradle {metadata['version']}" in gradle_result.stdout
            )
            say(f"[OK] Gradle stabile {metadata['version']} presente" if gradle_ok else f"[{issue}] Gradle stabile {metadata['version']} mancante o non valido: {gradle}")
            errors += not gradle_ok and strict
        except (ConfigError, OperationError) as error:
            say(f"[{issue}] Verifica Gradle non riuscita: {error}")
            errors += strict
    return errors == 0

def installed_avd_names(sdk: Path) -> list[str]:
    """Legge tutti i profili AVD installati senza imporre un nome predefinito."""
    executable = sdk / "emulator" / ("emulator.exe" if os.name == "nt" else "emulator")
    if not executable.is_file():
        return []
    result = command([executable, "-list-avds"], check=False)
    if result.returncode != 0:
        return []
    return list(dict.fromkeys(
        line.strip() for line in (result.stdout or "").splitlines() if line.strip()
    ))


def configured_avd_home() -> Path:
    if os.environ.get("ANDROID_AVD_HOME"):
        return Path(os.environ["ANDROID_AVD_HOME"]).expanduser()
    if os.environ.get("ANDROID_EMULATOR_HOME"):
        return Path(os.environ["ANDROID_EMULATOR_HOME"]).expanduser() / "avd"
    if os.environ.get("ANDROID_USER_HOME"):
        return Path(os.environ["ANDROID_USER_HOME"]).expanduser() / "avd"
    return Path.home() / ".android" / "avd"


def avd_config_path(avd_name: str, avd_home: Path) -> Path:
    """Risolve config.ini anche quando il descrittore .ini indica una directory personalizzata."""
    direct = avd_home / f"{avd_name}.avd" / "config.ini"
    descriptor = avd_home / f"{avd_name}.ini"
    if descriptor.is_file():
        values = {}
        for line in descriptor.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
        configured_path = values.get("path")
        if configured_path:
            candidate = Path(configured_path).expanduser()
            if not candidate.is_absolute():
                user_home = Path(os.environ.get("ANDROID_USER_HOME", Path.home() / ".android")).expanduser()
                candidate = user_home / candidate
            configured = candidate / "config.ini"
            if configured.is_file():
                return configured
    return direct


def avd_system_image_paths(sdk: Path, avd_names: Sequence[str], avd_home: Path) -> list[Path]:
    """Restituisce le System Image referenziate da tutti gli AVD installati."""
    images: list[Path] = []
    for avd_name in avd_names:
        config = avd_config_path(avd_name, avd_home)
        if not config.is_file():
            continue
        match = re.search(
            r"^image[.]sysdir[.]1=(.+)$",
            config.read_text(encoding="utf-8", errors="replace"),
            re.M,
        )
        if not match:
            continue
        relative = match.group(1).strip().strip("/")
        if relative.startswith("system-images/"):
            path = sdk / relative
            if path not in images:
                images.append(path)
    return images


def check_environment(*, strict: bool = False, selected_targets: set[str], apt_packages: Sequence[str], selected_modules: list[tuple[str, str, dict[str, Any]]]) -> bool:
    section("Verifica ambiente")
    say(f"Ciao-GUI | controllo ambiente | {datetime.now().astimezone().isoformat(timespec='seconds')}")
    say(f"Repository: {ROOT}")
    if platform.system() != "Linux":
        say("[ERRORE] Questa implementazione è destinata a Linux")
        return False
    executables_module = next(
        (module for group, name, module in selected_modules if group == "common" and name == "executables"),
        None,
    )
    if executables_module is None:
        raise ConfigError("common.executables non selezionato: minimo Python non verificabile.")
    python_config = required_config_object(
        executables_module, "python", "common.executables.python"
    )
    python_minimum = python_config.get("minimum_version")
    if not isinstance(python_minimum, str) or re.fullmatch(
        r"\d+(?:\.\d+){1,2}", python_minimum
    ) is None:
        raise ConfigError("common.executables.python.minimum_version non valido o mancante.")
    python_ok = check_python(python_minimum) is not None
    check_components = False
    check_vscode = any(group == "common" and name == "vscode" for group, name, _ in selected_modules)
    check_trunk = False
    check_playwright_required = False
    rust_toolchain: str | None = None
    rust_components: tuple[str, ...] = ()
    sdk_module = next(
        (module for group, name, module in selected_modules if group == "android" and name == "sdk"),
        None,
    )
    check_android_sdk = sdk_module is not None
    jdk_minimum_major = None
    if sdk_module is not None:
        jdk_config = required_config_object(sdk_module, "jdk", "android.sdk.jdk")
        jdk_minimum_major = jdk_config.get("minimum_major_version")
        if (
            isinstance(jdk_minimum_major, bool)
            or not isinstance(jdk_minimum_major, int)
            or jdk_minimum_major < 1
        ):
            raise ConfigError(
                "android.sdk.jdk.minimum_major_version deve essere un intero positivo."
            )
    gradle_module = next(
        (module for group, name, module in selected_modules if group == "android" and name == "gradle"),
        None,
    )
    check_gradle = gradle_module is not None
    trunk_config: dict[str, Any] | None = None
    playwright_config: dict[str, Any] | None = None
    rust_targets: list[str] = []
    for group, name, module in selected_modules:
        if group == "common" and name == "components":
            rust = required_config_object(module, "rust", "common.components.rust")
            check_components = rust.get("enabled", True)
            rust_toolchain = rust.get("toolchain")
            update_config = rust.get("update", {})
            raw_components = rust.get(
                "components",
                update_config.get("components", rust.get("items", []))
                if isinstance(update_config, dict) else rust.get("items", []),
            )
            if not isinstance(raw_components, list) or not all(
                isinstance(item, str) and item.strip() for item in raw_components
            ):
                raise ConfigError("common.components.rust.items deve essere un elenco di stringhe.")
            rust_components = tuple(raw_components)
            if check_components and (
                not isinstance(rust_toolchain, str) or not rust_toolchain.strip() or not rust_components
            ):
                raise ConfigError(
                    "common.components.rust deve dichiarare toolchain e items per la diagnostica Rust."
                )
        elif group == "web" and name == "cargo":
            trunk_config = required_config_object(module, "trunk", "web.cargo.trunk")
            check_trunk = trunk_config.get("enabled", True)
        elif group == "web" and name == "python":
            playwright_config = required_config_object(module, "playwright", "web.python.playwright")
            check_playwright_required = playwright_config.get("enabled", True)
        elif name == "rust":
            rust_targets.extend(required_config_list(module, "targets", f"{group}.rust.targets"))
    linux_ok = check_linux(
        strict=strict, selected_targets=selected_targets, apt_packages=apt_packages,
        check_android_sdk=check_android_sdk, check_gradle=check_gradle,
        gradle_module=gradle_module, jdk_minimum_major=jdk_minimum_major,
    )
    playwright_ok = check_playwright(playwright_config) if check_playwright_required else True
    rust_ok = check_rust(
        strict=strict, check_components=check_components, check_trunk=check_trunk,
        check_vscode=check_vscode, rust_targets=rust_targets,
        rust_toolchain=rust_toolchain, rust_components=rust_components,
        trunk_minimum_version=trunk_config.get("minimum_version") if trunk_config else None,
    )
    global LAST_CHECK_RESULTS
    playwright_status = (
        "SKIP" if not check_playwright_required
        else "PASS" if playwright_ok is True
        else "BLOCKED" if playwright_ok is None
        else "FAIL"
    )
    playwright_result = {
        "name": "Playwright e Chromium",
        "status": playwright_status,
    }
    if playwright_status == "BLOCKED":
        playwright_result["detail"] = f"pip non disponibile nell'interprete globale {sys.executable}"

    LAST_CHECK_RESULTS = [
        {"name": "Versione minima Python", "status": "PASS" if python_ok else "FAIL"},
        {"name": "Integrità Linux e prerequisiti selezionati", "status": "PASS" if linux_ok else "FAIL"},
        playwright_result,
        {"name": "Rust, toolchain e workspace", "status": "PASS" if rust_ok else "FAIL"},
    ]
    if VERBOSE:
        playwright_label = (
            "SKIP" if not check_playwright_required
            else "OK" if playwright_ok is True
            else "BLOCKED" if playwright_ok is None
            else "ERROR"
        )
        say("\n==== Riepilogo controllo ambiente ====")
        say(f"Python: {'OK' if python_ok else 'ERRORE'} | Linux: {'OK' if linux_ok else 'AVVISI/ERRORI'} | Playwright: {playwright_label} | Rust/workspace: {'OK' if rust_ok else 'ERRORI'}")
    playwright_check_ok = playwright_ok is True if strict and "web" in selected_targets else True
    return python_ok and linux_ok and rust_ok and playwright_check_ok


def resolve_target_order(targets: dict[str, Any]) -> tuple[str, ...]:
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
        raise ConfigError("'targets.orders' può contenere soltanto nomi non vuoti.")
    if not orders:
        return tuple(groups)
    if len(orders) != len(set(orders)):
        raise ConfigError("'targets.orders' contiene gruppi duplicati.")
    unknown = [name for name in orders if name not in groups]
    missing = [name for name in groups if name not in orders]
    if unknown:
        raise ConfigError("Gruppi non riconosciuti: " + ", ".join(unknown))
    if missing:
        raise ConfigError("Gruppi non inclusi nell'ordine: " + ", ".join(missing))
    if "common" in groups and orders[0] != "common":
        raise ConfigError("'common' deve essere il primo gruppo.")
    return tuple(orders)


def validate_enabled(value: Any, label: str) -> None:
    if isinstance(value, dict):
        if "enabled" in value and not isinstance(value["enabled"], bool):
            raise ConfigError(f"{label}.enabled deve essere true oppure false.")
        for key, child in value.items():
            if key != "enabled":
                validate_enabled(child, f"{label}.{key}")
    elif isinstance(value, list):
        for index, child in enumerate(value):
            validate_enabled(child, f"{label}[{index}]")


def required_config_object(parent: dict[str, Any], key: str, label: str) -> dict[str, Any]:
    value = parent.get(key)
    if not isinstance(value, dict):
        raise ConfigError(f"{label} deve essere un oggetto dichiarato in project.json.")
    return value


def required_config_list(parent: dict[str, Any], key: str, label: str) -> list[str]:
    value = parent.get(key)
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() for item in value
    ):
        raise ConfigError(f"{label} deve essere un elenco di stringhe non vuote in project.json.")
    return value


def validate_config(config: dict[str, Any]) -> dict[str, tuple[str, ...]]:
    platforms = config.get("platform")
    if not isinstance(platforms, dict) or "linux" not in platforms:
        raise ConfigError("Configurazione platform.linux mancante.")
    linux = platforms["linux"]
    if not isinstance(linux, dict):
        raise ConfigError("platform.linux deve essere un oggetto JSON.")
    validate_enabled(linux, "platform.linux")
    targets = linux.get("targets")
    order = resolve_target_order(targets)
    result: dict[str, tuple[str, ...]] = {}
    for target in order:
        group = targets[target]
        if not isinstance(group, dict):
            raise ConfigError(f"platform.linux.targets.{target} deve essere un oggetto.")
        modules = group.get("modules")
        if not isinstance(modules, dict) or not isinstance(modules.get("orders"), list):
            raise ConfigError(f"platform.linux.targets.{target}.modules.orders non valido.")
        names = modules["orders"]
        if any(not isinstance(name, str) or not name.strip() for name in names):
            raise ConfigError(f"modules.orders non valido in {target}: sono richiesti nomi non vuoti.")
        if len(names) != len(set(names)):
            raise ConfigError(f"Moduli duplicati in {target}.")
        unknown = [name for name in names if name not in modules]
        if unknown:
            raise ConfigError(f"Moduli non riconosciuti in {target}: " + ", ".join(unknown))
        for name in names:
            if not isinstance(modules[name], dict):
                raise ConfigError(f"platform.linux.targets.{target}.modules.{name} deve essere un oggetto.")
            validate_enabled(modules[name], f"{target}.{name}")
            if target == "common" and name == "apt" and modules[name].get("enabled", True):
                configured_apt_update_command(modules[name])
        result[target] = tuple(names)
    return result


def select_modules(config: dict[str, Any], order: dict[str, tuple[str, ...]], targets: list[str]):
    linux = config["platform"]["linux"]
    if linux.get("enabled", True) is False:
        return []
    groups = linux["targets"]
    unknown = [name for name in targets if name not in order]
    if unknown:
        label = "Target non riconosciuto" if len(unknown) == 1 else "Target non riconosciuti"
        raise ConfigError(f"{label} per linux: " + ", ".join(unknown) + ".")
    if len(targets) != len(set(targets)):
        raise ConfigError("--target contiene target duplicati.")
    active = [name for name in targets if groups[name].get("enabled", True)]
    selected_groups = []
    if any(name != "common" for name in active) and "common" in order and groups["common"].get("enabled", True):
        selected_groups.append("common")
    selected_groups.extend(name for name in targets if name != "common" and groups[name].get("enabled", True))
    if "common" in active and not selected_groups:
        selected_groups.append("common")
    selected = []
    for group_name in selected_groups:
        modules = groups[group_name]["modules"]
        for name in order[group_name]:
            module = modules[name]
            if module.get("enabled", True):
                selected.append((group_name, name, module))
    return selected


def parse_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Diagnostica e aggiorna i componenti Ciao-GUI su Linux.")
    parser.add_argument("--platform", required=True, choices=PLATFORMS)
    parser.add_argument("--target", required=True, nargs="+", metavar="TARGET")
    add_config_argument(parser)
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--verbose", action="store_true", help="mostra l'output completo dei controlli e dei comandi.")
    output_group.add_argument("--silent", action="store_true", help="sopprime l'output, incluso il riepilogo.")
    parser.add_argument("--check-only", action="store_true", help="esegue soltanto la diagnostica")
    return parser.parse_args(argv)

def apt_install(packages: Sequence[str], *, update_command: Sequence[str]) -> None:
    if not packages:
        return
    require("apt-get")
    require("sudo")
    command(list(update_command), capture=False)
    command(["sudo", "apt-get", "install", "-y", "--no-install-recommends", *packages], capture=False)


def ensure_rustup(module: dict[str, Any]) -> None:
    cargo_bin = Path.home() / ".cargo" / "bin"
    os.environ["PATH"] = str(cargo_bin) + os.pathsep + os.environ.get("PATH", "")
    if not has("rustup"):
        install = module.get("install")
        if not isinstance(install, dict):
            raise ConfigError("rust.install deve essere dichiarato in project.json.")
        url = install.get("url")
        arguments = install.get("args")
        if not isinstance(url, str) or not url.strip():
            raise ConfigError("rust.install.url deve essere una stringa non vuota.")
        if not isinstance(arguments, list) or not arguments or not all(
            isinstance(item, str) and item.strip() for item in arguments
        ):
            raise ConfigError("rust.install.args deve essere un elenco non vuoto di stringhe.")
        say("Rustup non presente: avvio l'installazione dalla fonte ufficiale.")
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                installer = response.read().decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise OperationError(f"Download installer Rustup non riuscito: {error}") from error
        if not installer.strip():
            raise OperationError("Installer Rustup vuoto: installazione annullata.")
        command(["sh", "-s", "--", *arguments], capture=False, input_text=installer)
        if not has("rustup"):
            raise OperationError("Installazione Rustup terminata, ma rustup non è disponibile in ~/.cargo/bin.")

    update = module.get("update")
    if not isinstance(update, dict):
        raise ConfigError("rust.update deve essere dichiarato in project.json.")
    commands = update.get("commands")
    if commands is None:
        single = update.get("command")
        commands = [single] if isinstance(single, str) else None
    if not isinstance(commands, list) or not commands or not all(
        isinstance(item, str) and item.strip() for item in commands
    ):
        raise ConfigError("rust.update.command(s) deve contenere almeno un comando valido.")
    run_configured_commands(commands, "rust.update")

def update_rust(
    module: dict[str, Any],
    *,
    default_toolchain: str | None = None,
) -> None:
    require("rustup")
    toolchain = module.get("toolchain") or default_toolchain
    if not isinstance(toolchain, str) or not toolchain.strip():
        raise ConfigError("rust.toolchain deve essere dichiarato o ereditato dal modulo comune.")

    update = module.get("update", {})
    if not isinstance(update, dict):
        raise ConfigError("rust.update deve essere un oggetto.")
    update_commands = update.get("commands")
    if update_commands is None:
        single = update.get("command")
        update_commands = [single] if isinstance(single, str) else []
    if not isinstance(update_commands, list) or not all(
        isinstance(item, str) and item.strip() for item in update_commands
    ):
        raise ConfigError("rust.update.command(s) deve contenere stringhe valide.")
    run_configured_commands(update_commands, "rust.update")

    components = module.get("components", update.get("components", module.get("items", [])))
    targets = module.get("targets", update.get("targets", []))
    if not isinstance(components, list) or not all(
        isinstance(item, str) and item.strip() for item in components
    ):
        raise ConfigError("rust.components deve essere un elenco di stringhe.")
    if not isinstance(targets, list) or not all(
        isinstance(item, str) and item.strip() for item in targets
    ):
        raise ConfigError("rust.targets deve essere un elenco di stringhe.")

    if components:
        installed_components = command([
            "rustup", "component", "list", "--toolchain", toolchain, "--installed",
        ]).stdout
        installed_names = {
            line.split("-", 1)[0] for line in installed_components.splitlines() if line.strip()
        }
        missing_components = [item for item in components if item not in installed_names]
        if missing_components:
            command([
                "rustup", "component", "add", "--toolchain", toolchain, *missing_components,
            ], capture=False)

    if targets:
        installed_targets = command([
            "rustup", "target", "list", "--toolchain", toolchain, "--installed",
        ]).stdout.splitlines()
        missing_targets = [target for target in targets if target not in installed_targets]
        if missing_targets:
            command([
                "rustup", "target", "add", "--toolchain", toolchain, *missing_targets,
            ], capture=False)

def update_trunk(config: dict[str, Any]) -> None:
    install = config.get("install", {})
    command_text = install.get("command") if isinstance(install, dict) else None
    if not isinstance(command_text, str) or not command_text.strip():
        raise ConfigError("trunk.install.command deve essere una stringa non vuota.")
    arguments = shlex.split(command_text)
    if not arguments:
        raise ConfigError("trunk.install.command non contiene un comando.")
    command(arguments, capture=False)


def _normalize_package_name(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value).casefold()


def _playwright_pip_inventory(python: Path) -> tuple[set[str], set[str]]:
    # pip può scrivere warning/notifiche su stderr: non unirli al payload JSON su stdout.
    installed_result = command(
        [python, "-m", "pip", "list", "--format=json"], capture_stderr=True
    )
    outdated_result = command(
        [python, "-m", "pip", "list", "--outdated", "--format=json"], capture_stderr=True
    )
    try:
        installed_data = json.loads(installed_result.stdout or "[]")
        outdated_data = json.loads(outdated_result.stdout or "[]")
    except json.JSONDecodeError as error:
        raise OperationError(f"Inventario pip Playwright non valido: {error}") from error
    if not isinstance(installed_data, list) or not isinstance(outdated_data, list):
        raise OperationError("Gli inventari pip Playwright devono essere array JSON.")
    installed = {
        _normalize_package_name(item["name"])
        for item in installed_data if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    outdated = {
        _normalize_package_name(item["name"])
        for item in outdated_data if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    return installed, outdated


def _playwright_install_groups(
    install_commands: Sequence[str],
) -> tuple[list[list[str]], list[list[str]]]:
    """Risolvi i comandi pip/browser usando il Python globale dell'updater."""
    pip_commands: list[list[str]] = []
    browser_commands: list[list[str]] = []
    for raw_command in install_commands:
        arguments = shlex.split(raw_command)
        if not arguments:
            raise ConfigError("playwright.install_commands contiene un comando vuoto.")
        if len(arguments) < 3 or arguments[1] != "-m":
            continue

        module = arguments[2]
        if module not in {"pip", "playwright"}:
            continue
        if Path(arguments[0]).name not in {"python", "python3"}:
            raise ConfigError(
                "I comandi Playwright devono usare direttamente python/python3 globale."
            )
        arguments[0] = sys.executable

        if module == "pip" and "install" in arguments and "--upgrade" in arguments:
            if "--user" not in arguments or "--break-system-packages" not in arguments:
                raise ConfigError(
                    "pip Playwright deve installare nel site utente con --user "
                    "e --break-system-packages."
                )
            pip_commands.append(arguments)
        elif module == "playwright" and "install" in arguments and not any(
            flag in arguments for flag in ("--dry-run", "--list")
        ):
            if "--with-deps" not in arguments:
                raise ConfigError(
                    "L'installazione Chromium Playwright deve includere --with-deps."
                )
            browser_commands.append(arguments)

    if not pip_commands:
        raise ConfigError("playwright.install_commands deve dichiarare un comando pip globale.")
    if not browser_commands:
        raise ConfigError(
            "playwright.install_commands deve dichiarare install browser con --with-deps."
        )
    return pip_commands, browser_commands


def _playwright_command_packages(arguments: Sequence[str]) -> tuple[str, ...]:
    index = arguments.index("--upgrade")
    return tuple(
        _normalize_package_name(item)
        for item in arguments[index + 1:]
        if not item.startswith("-")
    )


def update_playwright(config: dict[str, Any]) -> None:
    """Aggiorna Playwright nel site utente e Chromium nella cache browser utente."""
    minimum = config.get("python_minimum")
    if not isinstance(minimum, str) or re.fullmatch(r"\d+(?:\.\d+){1,2}", minimum) is None:
        raise ConfigError("playwright.python_minimum non è una versione valida.")
    required = tuple(int(part) for part in minimum.split("."))
    if tuple(sys.version_info[:len(required)]) < required:
        raise OperationError(f"Python {minimum} o superiore è richiesto per Playwright.")

    python = Path(sys.executable)
    packages = config.get("packages")
    browsers = config.get("browsers")
    install_commands = config.get("install_commands")
    if not isinstance(packages, list) or not packages or not all(
        isinstance(item, str) and item.strip() for item in packages
    ):
        raise ConfigError("playwright.packages deve essere un elenco non vuoto di stringhe.")
    if not isinstance(browsers, list) or not browsers or not all(
        isinstance(item, str) and item.strip() for item in browsers
    ):
        raise ConfigError("playwright.browsers deve essere un elenco non vuoto di stringhe.")
    if not isinstance(install_commands, list) or not install_commands or not all(
        isinstance(item, str) and item.strip() for item in install_commands
    ):
        raise ConfigError("playwright.install_commands deve essere un elenco non vuoto di comandi.")

    pip_commands, browser_commands = _playwright_install_groups(install_commands)
    installed, outdated = _playwright_pip_inventory(python)
    required_packages = {_normalize_package_name(item) for item in packages}
    missing = required_packages - installed
    stale = required_packages & outdated
    installable = {
        item for args in pip_commands for item in _playwright_command_packages(args)
    }
    if missing - installable:
        raise ConfigError(
            "Nessun comando pip configurato per i pacchetti mancanti: "
            + ", ".join(sorted(missing - installable))
        )

    for arguments in pip_commands:
        targets = set(_playwright_command_packages(arguments))
        if targets & (missing | stale):
            command(arguments, capture=False)

    installed, _ = _playwright_pip_inventory(python)
    missing = required_packages - installed
    if missing:
        raise OperationError("Pacchetti Playwright non installati: " + ", ".join(sorted(missing)))

    if not check_playwright(config):
        for arguments in browser_commands:
            command(arguments, capture=False)
        if not check_playwright(config):
            raise OperationError("Installazione Playwright/browser incompleta.")


def marketplace_versions() -> dict[str, str]:
    payload = {
        "filters": [{"criteria": [{"filterType": 7, "value": name}],
                     "pageNumber": 1, "pageSize": 1, "sortBy": 0, "sortOrder": 0}
                    for name in EXTENSIONS],
        "assetTypes": [], "flags": 1,
    }
    request = urllib.request.Request(
        "https://marketplace.visualstudio.com/_apis/public/gallery/extensionquery",
        data=json.dumps(payload).encode(),
        headers={"Accept": "application/json;api-version=7.2-preview.1",
                 "Content-Type": "application/json"}, method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)
    versions = {}
    for item in result.get("results", []):
        for extension in item.get("extensions", []):
            key = (extension.get("publisher", {}).get("publisherName", "") + "." +
                   extension.get("extensionName", "")).lower()
            items = extension.get("versions", [])
            if key and items:
                versions[key] = items[0].get("version", "")
    return versions


def ensure_vscode_repository(
    repository: dict[str, Any], *,
    apt_update_command: Sequence[str] | None = None,
) -> None:
    """Configura la sorgente APT Microsoft e migra la vecchia vscode.list duplicata."""
    required = ("key_url", "keyring", "sources_file", "uri", "suite", "component", "gpg_package")
    missing = [key for key in required if not isinstance(repository.get(key), str) or not repository[key].strip()]
    if missing:
        raise ConfigError("Configurazione repository VS Code incompleta: " + ", ".join(missing))

    require("sudo")
    require("dpkg")
    architecture = command(["dpkg", "--print-architecture"]).stdout.strip()
    if architecture not in ("amd64", "arm64"):
        raise OperationError(f"Architettura non supportata dal repository VS Code Microsoft: {architecture}")
    key_url = repository["key_url"]
    keyring = Path(repository["keyring"])
    sources_file = Path(repository["sources_file"])
    legacy_list = sources_file.with_name("vscode.list")
    uri = repository["uri"]
    suite = repository["suite"]
    component = repository["component"]
    gpg_package = repository["gpg_package"]

    architectures = [architecture]
    remove_legacy_list = False
    if legacy_list.is_file():
        active_lines = [
            line.strip() for line in legacy_list.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        ]
        matching_lines = [line for line in active_lines if uri in line]
        if matching_lines:
            if len(active_lines) != 1 or len(matching_lines) != 1:
                raise OperationError(
                    f"La sorgente {legacy_list} contiene più definizioni; "
                    "non viene modificata per evitare di rimuovere repository estranei."
                )
            match = re.fullmatch(r"deb\s+\[([^]]+)\]\s+(\S+)\s+(\S+)\s+(.+)", matching_lines[0])
            if not match:
                raise OperationError(f"Formato della vecchia sorgente VS Code non riconosciuto: {legacy_list}")
            options = dict(
                item.split("=", 1) for item in match.group(1).split()
                if "=" in item
            )
            old_components = match.group(4).split()
            if (
                match.group(2) != uri
                or match.group(3) != suite
                or old_components != [component]
                or options.get("signed-by") != str(keyring)
            ):
                raise OperationError(
                    f"La vecchia sorgente {legacy_list} punta allo stesso URI ma usa "
                    "suite, componenti o chiave differenti; intervento manuale richiesto."
                )
            old_architectures = options.get("arch", "").split(",")
            architectures = list(dict.fromkeys([*old_architectures, architecture]))
            remove_legacy_list = True

    # Se la chiave esiste già, migra la sorgente prima di qualsiasi apt-get update.
    # Se manca, conserva la voce legacy finché la chiave non è stata preparata.
    if remove_legacy_list and keyring.is_file():
        with tempfile.TemporaryDirectory(prefix="ciao-vscode-source-") as temporary:
            source_definition = Path(temporary) / "vscode.sources"
            source_definition.write_text(
                f"Types: deb\nURIs: {uri}\nSuites: {suite}\nComponents: {component}\n"
                f"Architectures: {','.join(architectures)}\nSigned-By: {keyring}\n",
                encoding="utf-8",
            )
            command(
                ["sudo", "install", "-D", "-m", "0644", str(source_definition), str(sources_file)],
                capture=False,
            )
        command(["sudo", "rm", "--", str(legacy_list)], capture=False)
        remove_legacy_list = False

    if not has("gpg"):
        if apt_update_command is None:
            raise ConfigError("common.modules.apt.update_command necessario per installare gpg.")
        # Refresh preliminare: la sorgente Microsoft non è ancora installata.
        apt_install([gpg_package], update_command=apt_update_command)
    require("gpg")

    try:
        with urllib.request.urlopen(key_url, timeout=30) as response:
            signing_key = response.read().decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise OperationError(f"Download chiave APT Microsoft non riuscito: {error}") from error
    if not signing_key.strip():
        raise OperationError("Chiave APT Microsoft vuota: configurazione VS Code annullata.")

    with tempfile.TemporaryDirectory(prefix="ciao-vscode-") as temporary:
        temporary_path = Path(temporary)
        key_source = temporary_path / "microsoft.asc"
        key_binary = temporary_path / "microsoft.gpg"
        source_definition = temporary_path / "vscode.sources"
        key_source.write_text(signing_key, encoding="utf-8")
        command(["gpg", "--dearmor", "--yes", "--output", str(key_binary), str(key_source)])
        if not key_binary.is_file() or key_binary.stat().st_size == 0:
            raise OperationError("Conversione della chiave APT Microsoft non riuscita.")
        command(
            ["sudo", "install", "-D", "-m", "0644", str(key_binary), str(keyring)],
            capture=False,
        )
        source_definition.write_text(
            f"Types: deb\nURIs: {uri}\nSuites: {suite}\nComponents: {component}\n"
            f"Architectures: {','.join(architectures)}\nSigned-By: {keyring}\n",
            encoding="utf-8",
        )
        command(
            ["sudo", "install", "-D", "-m", "0644", str(source_definition), str(sources_file)],
            capture=False,
        )
        if remove_legacy_list:
            command(["sudo", "rm", "--", str(legacy_list)], capture=False)

def configured_apt_update_command(module: dict[str, Any]) -> tuple[str, ...]:
    raw_command = module.get("update_command") if isinstance(module, dict) else None
    if not isinstance(raw_command, str) or not raw_command.strip():
        raise ConfigError("common.modules.apt.update_command deve essere dichiarato in project.json.")
    try:
        arguments = shlex.split(raw_command)
    except ValueError as error:
        raise ConfigError("common.modules.apt.update_command non è valido.") from error
    if len(arguments) < 3 or arguments[:3] != ["sudo", "apt-get", "update"]:
        raise ConfigError(
            "common.modules.apt.update_command deve invocare 'sudo apt-get update'."
        )
    return tuple(arguments)


def configured_apt_install_packages(section: dict[str, Any], label: str) -> tuple[str, ...]:
    commands = section.get("commands") if isinstance(section, dict) else None
    if not isinstance(commands, list) or not commands or not all(
        isinstance(item, str) and item.strip() for item in commands
    ):
        raise ConfigError(f"{label}.commands deve essere un elenco non vuoto di comandi.")
    packages: list[str] = []
    for raw_command in commands:
        arguments = shlex.split(raw_command)
        try:
            apt_index = arguments.index("apt-get")
        except ValueError:
            continue
        if apt_index + 1 >= len(arguments) or arguments[apt_index + 1] != "install":
            continue
        for item in arguments[apt_index + 2:]:
            if item.startswith("-"):
                continue
            packages.append(item)
    if not packages:
        raise ConfigError(f"{label}.commands non dichiara alcun pacchetto apt-get install.")
    return tuple(dict.fromkeys(packages))


def run_configured_commands(commands: Sequence[str], label: str) -> None:
    for raw_command in commands:
        arguments = shlex.split(raw_command)
        if not arguments:
            raise ConfigError(f"{label} contiene un comando vuoto.")
        command(arguments, capture=False)


def update_vscode_package(
    module: dict[str, Any], *,
    repository_ready: bool = False,
    apt_update_command: Sequence[str] | None = None,
    refresh_indexes: bool = True,
) -> None:
    require("apt-get")
    require("sudo")
    if not repository_ready:
        repository = module.get("repository")
        if not isinstance(repository, dict):
            raise ConfigError("vscode.repository deve essere dichiarato in project.json.")
        ensure_vscode_repository(repository, apt_update_command=apt_update_command)

    install_config = module.get("install")
    update_config = module.get("update")
    install_packages = configured_apt_install_packages(install_config, "vscode.install")
    update_packages = configured_apt_install_packages(update_config, "vscode.update")
    if install_packages != update_packages:
        raise ConfigError(
            "vscode.install.commands e vscode.update.commands devono riferirsi agli stessi pacchetti."
        )
    if len(install_packages) != 1:
        raise ConfigError("vscode.install/update deve dichiarare un solo pacchetto APT.")
    package_name = install_packages[0]
    dpkg_format = "-f=${db:Status-Status}"
    status = command(
        ["dpkg-query", "-W", dpkg_format, package_name],
        check=False,
    ).stdout.strip()
    selected = update_config if status == "installed" else install_config
    commands = selected.get("commands") if isinstance(selected, dict) else None
    if not isinstance(commands, list) or not commands:
        raise ConfigError("Comandi APT VS Code mancanti in project.json.")
    if refresh_indexes:
        if apt_update_command is None:
            raise ConfigError("common.modules.apt.update_command necessario per aggiornare VS Code.")
        command(list(apt_update_command), capture=False)
    run_configured_commands(commands, "vscode.update" if status == "installed" else "vscode.install")

def update_vscode_extensions() -> None:
    if not has("code"):
        say("[AVVISO] CLI code assente: aggiornamento estensioni saltato")
        return
    installed_output = command(["code", "--list-extensions", "--show-versions"], check=False)
    if installed_output.returncode:
        say("[AVVISO] Impossibile leggere le estensioni VS Code installate")
        return
    installed = {}
    for line in installed_output.stdout.splitlines():
        if "@" in line:
            name, version = line.split("@", 1)
            installed[name.lower()] = version
    try:
        latest = marketplace_versions()
    except (OSError, ValueError, TimeoutError) as error:
        say(f"[AVVISO] Marketplace VS Code non consultabile: {error}")
        latest = {}
    for extension in EXTENSIONS:
        current = installed.get(extension.lower())
        remote = latest.get(extension.lower())
        if not current:
            suffix = f"@{remote}" if remote else ""
            command(["code", "--install-extension", extension + suffix], capture=False, check=False)
            continue
        if not remote:
            say(f"[AVVISO] Versione Marketplace non verificabile per {extension}; aggiornamento saltato")
            continue
        current_tuple, remote_tuple = version_tuple(current), version_tuple(remote)
        if current_tuple is None or remote_tuple is None:
            say(f"[AVVISO] Versioni non confrontabili per {extension}; aggiornamento saltato")
        elif current_tuple < remote_tuple:
            result = command(["code", "--install-extension", f"{extension}@{remote}"], capture=False, check=False)
            if result.returncode:
                say(f"[AVVISO] Aggiornamento estensione non riuscito: {extension}")
        else:
            say(f"[OK] {extension} {current} già aggiornata")


def android_cli_path() -> str | None:
    installed = shutil.which("android")
    if installed:
        return installed
    for candidate in (
        Path.home() / ".local/bin/android",
        Path.home() / ".android/bin/android",
        Path.home() / "bin/android",
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def ensure_android_cli(module: dict[str, Any]) -> str:
    """Installa Android CLI ufficiale per l'utente se assente e la aggiorna."""
    android_cli = android_cli_path()
    cli_config = module.get("cli")
    if not isinstance(cli_config, dict):
        raise ConfigError("android.sdk.cli deve essere dichiarato in project.json.")
    install_config = cli_config.get("install")
    if not isinstance(install_config, dict):
        raise ConfigError("android.sdk.cli.install deve essere dichiarato in project.json.")
    if not android_cli:
        machine = platform.machine().lower()
        architectures = {
            "x86_64": "linux_x86_64", "amd64": "linux_x86_64",
            "aarch64": "linux_arm64", "arm64": "linux_arm64",
        }
        platform_name = architectures.get(machine)
        if not platform_name:
            raise OperationError(f"Architettura Linux non supportata da Android CLI: {machine}")
        url = install_config.get("arm64_url" if platform_name == "linux_arm64" else "url")
        if not isinstance(url, str) or not url.strip():
            raise ConfigError("URL installer Android CLI mancante in project.json.")
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                installer = response.read().decode("utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise OperationError(f"Download Android CLI non riuscito: {error}") from error
        if not installer.strip():
            raise OperationError("Installer Android CLI vuoto: installazione annullata.")
        command(["bash", "-s"], capture=False, input_text=installer)
        android_cli = android_cli_path()
        if not android_cli:
            local_bin = Path.home() / ".local/bin"
            if local_bin.is_dir():
                os.environ["PATH"] = str(local_bin) + os.pathsep + os.environ.get("PATH", "")
                android_cli = android_cli_path()
        if not android_cli:
            raise OperationError("Installer Android CLI terminato, ma il comando android non è stato trovato.")
        os.environ["PATH"] = str(Path(android_cli).parent) + os.pathsep + os.environ.get("PATH", "")
    update_config = cli_config.get("update")
    update_args = update_config.get("args") if isinstance(update_config, dict) else None
    if not isinstance(update_args, list) or not update_args or not all(
        isinstance(item, str) and item.strip() for item in update_args
    ):
        raise ConfigError("android.sdk.cli.update.args deve essere un elenco non vuoto di stringhe.")
    command([android_cli, *update_args], capture=False)
    return android_cli


def repair_incomplete_android_platform(android_cli: str, sdk: Path, package: str) -> bool:
    """Rimuove soltanto una SDK Platform presente ma priva del proprio android.jar."""
    platform = sdk / package
    if not platform.is_dir() or (platform / "android.jar").is_file():
        return False
    say(f"[AVVISO] SDK Platform incompleta ({package}): rimozione del pacchetto prima della reinstallazione.")
    command([android_cli, f"--sdk={sdk}", "sdk", "remove", package], capture=False)
    return True


def verify_android_sdk_installation(sdk: Path, platform: str, build_tools: str, ndk: str) -> None:
    """Verifica gli artefatti essenziali, non la sola presenza del package marker."""
    required = (
        sdk / platform / "android.jar",
        sdk / build_tools / "aapt2",
        sdk / ndk / "source.properties",
    )
    missing = [path for path in required if not path.is_file()]
    if missing:
        formatted = ", ".join(str(path.relative_to(sdk)) for path in missing)
        raise OperationError(f"Android SDK installato ma incompleto; file mancanti: {formatted}")


def update_android_sdk(module: dict[str, Any]) -> None:
    image_config = module.get("system_image")
    if not isinstance(image_config, dict) or not isinstance(image_config.get("use_avd_config_when_available"), bool):
        raise ConfigError("android.sdk.system_image deve dichiarare use_avd_config_when_available.")
    default_image = image_config.get("default")
    if not isinstance(default_image, str) or "{latest_android_system_image}" not in default_image:
        raise ConfigError("android.sdk.system_image.default deve usare {latest_android_system_image}.")
    sdk = Path(os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or Path.home() / "Android/Sdk").expanduser()
    android_cli = ensure_android_cli(module)
    avd_home = configured_avd_home()
    latest_platform = latest_sdk_package(android_cli, sdk, "platforms/android-*")
    latest_build_tools = latest_sdk_package(android_cli, sdk, "build-tools/*")
    latest_ndk = latest_sdk_package(android_cli, sdk, "ndk/*")
    repair_incomplete_android_platform(android_cli, sdk, latest_platform)
    images: list[str] = []
    if image_config["use_avd_config_when_available"]:
        for image_path in avd_system_image_paths(sdk, installed_avd_names(sdk), avd_home):
            relative = image_path.relative_to(sdk).as_posix()
            if relative not in images:
                images.append(relative)
    latest_image = latest_android_system_image(android_cli, sdk)
    latest_image = default_image.replace(
        "{latest_android_system_image}", latest_image.removeprefix("system-images/")
    )
    if latest_image not in images:
        images.append(latest_image)
    configured_packages = module.get("packages")
    if not isinstance(configured_packages, list) or not all(
        isinstance(item, str) and item.strip() for item in configured_packages
    ):
        raise ConfigError("android.sdk.packages deve essere un elenco di stringhe.")
    packages = list(dict.fromkeys(configured_packages + [latest_platform, latest_build_tools, latest_ndk] + images))
    if packages:
        command([android_cli, f"--sdk={sdk}", "sdk", "install", *packages], capture=False)
    verify_android_sdk_installation(sdk, latest_platform, latest_build_tools, latest_ndk)

def extract_zip_preserving_permissions(archive: Path, destination: Path) -> None:
    """Estrae un archivio ZIP ripristinando i permessi Unix memorizzati negli entry."""
    with zipfile.ZipFile(archive) as package:
        members = package.infolist()
        extracted_members = [
            (member, Path(package.extract(member, destination)))
            for member in members
        ]

        directories: list[tuple[Path, int]] = []
        for member, path in extracted_members:
            if member.create_system != 3:
                continue
            mode = member.external_attr >> 16
            permissions = stat.S_IMODE(mode)
            if not permissions:
                continue
            if path.is_symlink():
                continue
            if member.is_dir():
                directories.append((path, permissions))
            elif path.is_file():
                path.chmod(permissions)

        # Ripristina le directory per ultime, dal livello più profondo.
        for path, permissions in sorted(directories, key=lambda item: len(item[0].parts), reverse=True):
            path.chmod(permissions)


def gradle_installation_paths(module: dict[str, Any]) -> tuple[Path, Path]:
    if ACTIVE_PROJECT_DOCUMENT is None:
        raise ConfigError("Documento project.json non inizializzato per il layout Gradle.")
    try:
        cache_root = resolve_build_layout_path(
            ROOT, ACTIVE_PROJECT_DOCUMENT, "host.linux",
            "target.native-android", "android/cache",
        )
    except ProjectConfigError as error:
        raise ConfigError(f"Layout cache Android non valido: {error}") from error

    def managed_path(value: Any, label: str) -> Path:
        if not isinstance(value, str) or not value.strip():
            raise ConfigError(f"{label} deve essere dichiarato in project.json.")
        candidate = Path(value).expanduser()
        if not candidate.is_absolute():
            candidate = ROOT / candidate
        resolved = candidate.resolve()
        try:
            resolved.relative_to(cache_root.resolve())
        except ValueError as error:
            raise ConfigError(f"{label} deve rimanere in {cache_root}: {value!r}.") from error
        return resolved

    root = managed_path(module.get("install_directory"), "gradle.install_directory")
    archive_directory = managed_path(module.get("archive_directory"), "gradle.archive_directory")
    return root, archive_directory


def update_gradle(module: dict[str, Any]) -> None:
    metadata = gradle_release_metadata()
    version = metadata["version"]
    root, archive_directory = gradle_installation_paths(module)
    archive = archive_directory / f"gradle-{version}-bin.zip"
    home = root / f"gradle-{version}"
    binary = home / "bin/gradle"
    if binary.is_file():
        installed = command([binary, "--version"], check=False)
        if installed.returncode == 0 and f"Gradle {version}" in installed.stdout:
            say(f"[OK] Gradle {version} già installato")
            return
    archive_directory.mkdir(parents=True, exist_ok=True)
    root.mkdir(parents=True, exist_ok=True)
    temporary = archive.with_suffix(archive.suffix + ".tmp")
    temporary.unlink(missing_ok=True)
    urllib.request.urlretrieve(metadata["download_url"], temporary)
    if hashlib.sha256(temporary.read_bytes()).hexdigest() != metadata["checksum"]:
        temporary.unlink(missing_ok=True)
        raise OperationError(f"Checksum SHA-256 Gradle {version} non valido.")
    temporary.replace(archive)
    extract_zip_preserving_permissions(archive, root)
    if not binary.is_file():
        raise OperationError(f"Gradle {version} non predisposto correttamente.")
    installed = command([binary, "--version"], check=False)
    if installed.returncode or f"Gradle {version}" not in installed.stdout:
        raise OperationError(f"Verifica versione Gradle {version} non superata.")
    say(f"[OK] Gradle {version} stabile installato e verificato con SHA-256 ufficiale.")

def apply_selected(selected: list[tuple[str, str, dict[str, Any]]]) -> None:
    vscode_repository_ready = False
    shared_rust_toolchain: str | None = None
    apt_update_command: tuple[str, ...] | None = None
    apt_indexes_refreshed = False
    for group, name, module in selected:
        if group == "common" and name == "apt":
            apt_update_command = configured_apt_update_command(module)
        elif group == "common" and name == "executables":
            vscode = required_config_object(module, "vscode", "common.executables.vscode")
            if vscode.get("enabled", True):
                repository = required_config_object(vscode, "repository", "common.executables.vscode.repository")
                ensure_vscode_repository(
                    repository, apt_update_command=apt_update_command
                )
                vscode_repository_ready = True
        elif group == "common" and name == "components":
            rust = required_config_object(module, "rust", "common.components.rust")
            shared_rust_toolchain = rust.get("toolchain")

    apt_packages: list[str] = []
    for group, name, module in selected:
        if group in ("common", "desktop", "android") and name == "apt":
            packages = module.get("packages")
            if not isinstance(packages, list) or not all(
                isinstance(item, str) and item.strip() for item in packages
            ):
                raise ConfigError(f"{group}.{name}.packages deve essere un elenco di stringhe.")
            apt_packages.extend(packages)
    if apt_packages:
        if apt_update_command is None:
            raise ConfigError("common.modules.apt.update_command necessario per installare pacchetti.")
        section("Pacchetti APT richiesti da Ciao-GUI")
        # Questo refresh avviene dopo ensure_vscode_repository: include anche
        # gli indici Microsoft quando la sorgente è stata appena configurata.
        apt_install(list(dict.fromkeys(apt_packages)), update_command=apt_update_command)
        apt_indexes_refreshed = True

    for group, name, module in selected:
        section(f"Aggiornamento {group}/{name}")
        if group == "common" and name == "executables":
            rust = required_config_object(module, "rust", "common.executables.rust")
            if rust.get("enabled", True):
                ensure_rustup(rust)
            vscode = required_config_object(module, "vscode", "common.executables.vscode")
            if vscode.get("enabled", True):
                update_vscode_package(
                    vscode,
                    repository_ready=vscode_repository_ready,
                    apt_update_command=apt_update_command,
                    refresh_indexes=not apt_indexes_refreshed,
                )
        elif group == "common" and name == "components":
            rust = required_config_object(module, "rust", "common.components.rust")
            if rust.get("enabled", True):
                update_rust(rust, default_toolchain=shared_rust_toolchain)
        elif group == "common" and name == "vscode":
            update_vscode_extensions()
        elif group == "web":
            if name == "rust":
                update_rust(module, default_toolchain=shared_rust_toolchain)
            elif name == "cargo":
                trunk = required_config_object(module, "trunk", "web.cargo.trunk")
                if trunk.get("enabled", True):
                    update_trunk(trunk)
            elif name == "python":
                playwright = required_config_object(module, "playwright", "web.python.playwright")
                if playwright.get("enabled", True):
                    update_playwright(playwright)
        elif group == "android":
            if name == "rust":
                update_rust(module, default_toolchain=shared_rust_toolchain)
            elif name == "sdk":
                update_android_sdk(module)
            elif name == "gradle":
                update_gradle(module)

def main(argv: list[str] | None = None) -> int:
    args = parse_arguments(argv)
    global SILENT, VERBOSE, COLLECT_DIAGNOSTICS
    global SUMMARY_RESULTS, LAST_CHECK_RESULTS, ACTIVE_PHASE

    SILENT = args.silent
    VERBOSE = args.verbose and not SILENT
    COLLECT_DIAGNOSTICS = True
    DIAGNOSTIC_ERRORS.clear()
    DIAGNOSTIC_WARNINGS.clear()
    SUMMARY_RESULTS = []
    LAST_CHECK_RESULTS = []
    ACTIVE_PHASE = "Configurazione e selezione target"

    try:
        if args.platform != "linux" or platform.system() != "Linux":
            raise OperationError("Questa implementazione Python è destinata esclusivamente a Linux.")
        if ROOT.name != "Ciao-GUI" or not (ROOT / ".git").exists():
            raise OperationError(f"Root repository inattesa: {ROOT}")
        project_document = load_project_config(ROOT, args.config_path)
        execution = project_document.get("execution", {})
        environment = execution.get("environment", {})
        config = environment
        if not isinstance(config, dict):
            raise ConfigError("execution.environment deve essere un oggetto.")
        apply_shared_settings(project_document)
        order = validate_config(config)
        selected = select_modules(config, order, args.target)
        apt_packages = list(dict.fromkeys(
            package
            for group, name, module in selected
            if name == "apt"
            for package in module.get("packages", [])
        ))
        selected_targets = set()
        linux_config = config["platform"]["linux"]
        if linux_config.get("enabled", True):
            selected_targets = {
                name for name in args.target
                if name != "common" and linux_config["targets"][name].get("enabled", True)
            }

        if not SILENT:
            print(f"Piattaforma: linux\nTarget: {', '.join(args.target)}")
            if VERBOSE:
                print("Moduli selezionati:")
                for group, name, _ in selected:
                    print(f"- {group}/{name}")

        if linux_config.get("enabled", True) is False:
            add_summary_result("Aggiornamento ambiente Linux", "SKIP", "piattaforma disabilitata in project.json")
            emit_summary()
            return 0
        if not selected:
            add_summary_result("Aggiornamento ambiente Linux", "SKIP", "nessun modulo abilitato nei target richiesti")
            emit_summary()
            return 0

        if args.check_only:
            ACTIVE_PHASE = "Verifica ambiente"
            environment_ok = check_environment(
                strict=True,
                selected_targets=selected_targets,
                apt_packages=apt_packages,
                selected_modules=selected,
            )
            SUMMARY_RESULTS.extend(LAST_CHECK_RESULTS)
            emit_summary()
            return 0 if environment_ok else 1

        ACTIVE_PHASE = "Diagnostica iniziale ambiente"
        # La diagnostica iniziale orienta gli interventi, ma il riepilogo finale
        # rappresenta lo stato residuo dopo l'aggiornamento.
        COLLECT_DIAGNOSTICS = False
        check_environment(
            strict=False,
            selected_targets=selected_targets,
            apt_packages=apt_packages,
            selected_modules=selected,
        )

        ACTIVE_PHASE = "Aggiornamento componenti selezionati"
        COLLECT_DIAGNOSTICS = True
        section("Aggiornamento componenti selezionati")
        apply_selected(selected)
        add_summary_result("Aggiornamento componenti selezionati", "PASS")

        ACTIVE_PHASE = "Verifica finale ambiente"
        section("Verifica finale ambiente")
        environment_ok = check_environment(
            strict=True,
            selected_targets=selected_targets,
            apt_packages=apt_packages,
            selected_modules=selected,
        )
        SUMMARY_RESULTS.extend(LAST_CHECK_RESULTS)
        if not environment_ok:
            raise OperationError("La verifica finale ha rilevato errori.")
        say("\nAggiornamento dei componenti gestiti da Ciao-GUI completato.")
        emit_summary()
        return 0
    except (ConfigError, ProjectConfigError, json.JSONDecodeError) as error:
        message = f"ERRORE configurazione: {error}"
        print(message, file=sys.stderr)
        if not any(item["status"] == "FAIL" for item in SUMMARY_RESULTS):
            add_summary_result(ACTIVE_PHASE, "FAIL", str(error))
        emit_summary()
        return 2
    except (OperationError, OSError, urllib.error.URLError, zipfile.BadZipFile) as error:
        message = f"ERRORE: {error}"
        print(message, file=sys.stderr)
        if not any(item["status"] == "FAIL" for item in SUMMARY_RESULTS):
            status = "BLOCKED" if "destinata esclusivamente" in str(error) else "FAIL"
            add_summary_result(ACTIVE_PHASE, status, str(error))
        emit_summary()
        return 1
    except KeyboardInterrupt:
        message = "INTERRUZIONE: aggiornamento annullato dall'utente (Ctrl+C)."
        print(message, file=sys.stderr)
        add_summary_result(ACTIVE_PHASE, "BLOCKED", "interrotto dall'utente (Ctrl+C)")
        emit_summary()
        return 130

if __name__ == "__main__":
    raise SystemExit(main())
