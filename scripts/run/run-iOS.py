#!/usr/bin/env python3
"""Build and install Ciao-GUI for iOS Simulator or a connected iPhone."""
from __future__ import annotations

import datetime as dt
import fnmatch
import glob
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

BUNDLE_ID = "com.dave2k.ciaogui"
REQUIRED_COMMANDS = ("xcodebuild", "xcrun", "xcodegen", "python3", "openssl")


class LauncherError(RuntimeError):
    """Expected launcher failure with a user-facing message."""


def repository_root(script_file: Path) -> Path:
    root = script_file.resolve().parents[2]
    if root.name != "Ciao-GUI":
        raise LauncherError(f"Root repository inattesa: {root}")
    return root


def validate_configuration(value: str) -> str:
    if value not in ("Release", "Debug"):
        raise LauncherError("CIAO_IOS_PROFILE deve essere Release oppure Debug.")
    return value


def validate_choice(value: str, maximum: int, description: str) -> int:
    try:
        choice = int(value or "1")
    except ValueError as exc:
        raise LauncherError(f"Selezione {description} non valida.") from exc
    if choice < 1 or choice > maximum:
        raise LauncherError(f"Selezione {description} fuori intervallo.")
    return choice - 1


def available_simulators(payload: dict) -> list[dict]:
    devices = payload.get("devices", {})
    return [
        device
        for runtime_devices in devices.values()
        for device in runtime_devices
        if device.get("isAvailable", True)
    ]


def available_iphones(payload: object) -> list[dict]:
    devices = payload if isinstance(payload, list) else payload.get("devices", [])
    return [
        device for device in devices
        if not device.get("simulator", False)
        and device.get("available", False)
        and device.get("platform") == "com.apple.platform.iphoneos"
        and device.get("identifier")
    ]


def normalize_device_id(value: str) -> str:
    return value.replace("-", "").lower()


def provisioning_profile_matches(
    profile: dict, device_id: str, bundle_id: str,
    requested_team: str = "", now: dt.datetime | None = None,
) -> bool:
    teams = profile.get("TeamIdentifier", [])
    if not teams or (requested_team and requested_team not in teams):
        return False
    devices = profile.get("ProvisionedDevices", [])
    if normalize_device_id(device_id) not in {
        normalize_device_id(item) for item in devices
    }:
        return False
    app_identifier = profile.get("Entitlements", {}).get("application-identifier", "")
    prefix, separator, pattern = app_identifier.partition(".")
    if not separator or prefix not in profile.get("ApplicationIdentifierPrefix", []):
        return False
    if not fnmatch.fnmatchcase(bundle_id, pattern):
        return False
    expiration = profile.get("ExpirationDate")
    if expiration is not None:
        now = now or dt.datetime.now(dt.timezone.utc)
        if expiration.tzinfo is None:
            expiration = expiration.replace(tzinfo=dt.timezone.utc)
        if expiration <= now:
            return False
    return True


def find_provisioning_profile(
    device_id: str, derived_data: Path, requested_team: str = "",
    home: Path | None = None,
) -> tuple[str, str] | None:
    home = home or Path.home()
    profile_dirs = (
        home / "Library/MobileDevice/Provisioning Profiles",
        home / "Library/Developer/Xcode/UserData/Provisioning Profiles",
    )
    paths: list[str] = []
    for directory in profile_dirs:
        for extension in ("mobileprovision", "provisionprofile"):
            paths.extend(glob.glob(str(directory / ("*." + extension))))
    roots = (derived_data, home / "Library/Developer/Xcode/DerivedData")
    for root in roots:
        paths.extend(glob.glob(
            str(root / "**/Build/Products/*-iphoneos/Ciao-GUI.app/embedded.mobileprovision"),
            recursive=True,
        ))
    matches = []
    for raw_path in dict.fromkeys(paths):
        path = Path(raw_path)
        try:
            try:
                decoded = subprocess.run(
                    ["security", "cms", "-D", "-i", str(path)],
                    check=True, capture_output=True,
                ).stdout
            except (OSError, subprocess.CalledProcessError):
                decoded = subprocess.run(
                    ["openssl", "cms", "-verify", "-noverify", "-inform", "DER",
                     "-in", str(path)],
                    check=True, capture_output=True,
                ).stdout
            profile = plistlib.loads(decoded)
        except (OSError, subprocess.CalledProcessError, plistlib.InvalidFileException):
            continue
        if not provisioning_profile_matches(profile, device_id, BUNDLE_ID, requested_team):
            continue
        expiration = profile.get("ExpirationDate") or dt.datetime.max.replace(
            tzinfo=dt.timezone.utc
        )
        matches.append((profile.get("UUID", ""), profile["TeamIdentifier"][0], expiration))
    if not matches:
        return None
    matches.sort(key=lambda item: item[2], reverse=True)
    return matches[0][0], matches[0][1]


def run(command: list[str], *, env: dict | None = None, check: bool = True,
        capture: bool = False) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            command, env=env, check=check, text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture else None,
        )
    except FileNotFoundError as exc:
        raise LauncherError(f"Comando '{command[0]}' non trovato.") from exc
    except subprocess.CalledProcessError as exc:
        raise LauncherError(
            f"Comando fallito ({exc.returncode}): {' '.join(command)}"
        ) from exc


def stream_to_log(command: list[str], log_path: Path, *, append: bool = False) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with log_path.open("a" if append else "w", encoding="utf-8") as log:
            process = subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1,
            )
            assert process.stdout is not None
            for line in process.stdout:
                sys.stdout.write(line)
                sys.stdout.flush()
                log.write(line)
                log.flush()
            code = process.wait()
    except OSError as exc:
        raise LauncherError(f"Impossibile avviare {command[0]}: {exc}") from exc
    if code:
        raise LauncherError(f"Comando fallito ({code}): {' '.join(command)}")


def ask(prompt: str, input_fn=input) -> str:
    return input_fn(prompt).strip()


def select_configuration(input_fn=input, environ=os.environ) -> str:
    if environ.get("CIAO_IOS_PROFILE"):
        value = validate_configuration(environ["CIAO_IOS_PROFILE"])
        print(f"Profilo imposto dalla task: {value}")
        return value
    print("Profilo di esecuzione:\n  1) Release\n  2) Debug")
    choice = ask("Seleziona [1/2] (default 1): ", input_fn) or "1"
    index = validate_choice(choice, 2, "profilo")
    return ("Release", "Debug")[index]


def select_destination(input_fn=input) -> str:
    print("\nDestinazione iOS:\n  1) Simulatore\n  2) iPhone collegato")
    choice = ask("Seleziona [1/2] (default 1): ", input_fn) or "1"
    return ("simulator", "device")[validate_choice(choice, 2, "destinazione")]


def select_device(devices: list[dict], kind: str, input_fn=input) -> dict:
    if not devices:
        if kind == "simulator":
            raise LauncherError("Nessun simulatore iOS disponibile in Xcode.")
        raise LauncherError(
            "Nessun iPhone fisico disponibile per Xcode. Verifica USB, sblocco "
            "del telefono e autorizzazione del Mac."
        )
    print("\nSimulatori iOS disponibili:" if kind == "simulator"
          else "\niPhone collegati o abbinati:")
    for index, device in enumerate(devices, 1):
        if kind == "simulator":
            detail = device.get("state", "stato sconosciuto")
        else:
            detail = f"iOS {device.get('operatingSystemVersion', 'versione sconosciuta')}"
        print(f"  {index}) {device.get('name') or device.get('modelName') or 'iPhone senza nome'} ({detail})")
    raw = ask(f"Seleziona dispositivo [1-{len(devices)}] (default 1): ", input_fn)
    return devices[validate_choice(raw, len(devices), "dispositivo")]


def valid_team_id(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Z0-9]{10}", value))


def copy_tree(source: Path, destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination, symlinks=True)


def prepare_project(repo: Path, project_dir: Path, build_root: Path) -> Path:
    ios_dir = repo / "sources/apps/native/ios"
    legacy = ios_dir / "Ciao-GUI.xcodeproj"
    if legacy.is_dir():
        stash = build_root / "ios/temp/legacy-generated-project"
        if stash.exists():
            raise LauncherError(f"Esiste già una copia del vecchio progetto Xcode: {stash}")
        stash.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(legacy), str(stash))
        print(f"Vecchio progetto Xcode spostato fuori dai sorgenti: {stash}")
    icon_dir = ios_dir / "Assets.xcassets/AppIcon.appiconset"
    if not icon_dir.is_dir():
        raise LauncherError(f"Catalogo icone iOS non trovato: {icon_dir}")
    env = os.environ.copy()
    env["CIAO_GUI_IOS_HELPER"] = str(ios_dir / "build_for_ios_with_cargo.bash")
    env["CIAO_GUI_IOS_ASSETS"] = str(ios_dir / "Assets.xcassets")
    run(["xcodegen", "generate", "--spec", str(ios_dir / "project.yml"),
         "--project", str(project_dir)], env=env)
    plist_source = ios_dir / "Info.plist"
    if not plist_source.is_file() or plist_source.stat().st_size == 0:
        raise LauncherError(f"Info.plist iOS non trovato o vuoto: {plist_source}")
    shutil.copy2(plist_source, project_dir / "Info.plist")
    run(["plutil", "-lint", str(project_dir / "Info.plist")])
    print(f"Info.plist iOS copiato nella build: {project_dir / 'Info.plist'}")
    assets_dest = project_dir / "Assets.xcassets"
    copy_tree(ios_dir / "Assets.xcassets", assets_dest)
    contents = assets_dest / "AppIcon.appiconset/Contents.json"
    icon = assets_dest / "AppIcon.appiconset/AppIcon.png"
    if not contents.is_file():
        raise LauncherError(f"Catalogo asset iOS copiato ma incompleto: {assets_dest}")
    if not icon.is_file() or icon.stat().st_size == 0:
        raise LauncherError(f"Icona AppIcon iOS assente o vuota: {assets_dest}")
    print(f"Catalogo asset iOS copiato nella build: {assets_dest}")
    run(["python3", str(ios_dir / "ensure_debug_scheme.py"),
         str(project_dir / "Ciao-GUI.xcodeproj")])
    return project_dir / "Ciao-GUI.xcodeproj"


def resolve_team(project: Path, configuration: str, requested: str) -> str:
    if requested:
        team = requested
    else:
        result = run([
            "xcodebuild", "-project", str(project), "-scheme", "Ciao-GUI",
            "-configuration", configuration, "-showBuildSettings",
        ], env={k: v for k, v in os.environ.items() if k != "DEVELOPMENT_TEAM"},
           capture=True)
        team = ""
        for line in result.stdout.splitlines():
            match = re.match(r"\s*DEVELOPMENT_TEAM = (\S+)\s*$", line)
            if match:
                team = match.group(1)
                break
    if not valid_team_id(team):
        raise LauncherError(
            "Team ID non trovato. Seleziona un Personal Team in Xcode > Signing & Capabilities."
        )
    return team


def main() -> int:
    if platform.system() != "Darwin":
        raise LauncherError("Questo script va eseguito su macOS con Xcode installato.")
    for command in REQUIRED_COMMANDS:
        if shutil.which(command) is None:
            raise LauncherError(f"Comando '{command}' non trovato.")
    repo = repository_root(Path(__file__))
    ios_dir = repo / "sources/apps/native/ios"
    build_root = repo / "build"
    project_dir = build_root / "ios/xcode/project"
    derived_data = build_root / "ios/xcode/DerivedData"
    cargo_target = build_root / "ios/cargo"
    for directory in (
        project_dir, derived_data, cargo_target, build_root / "ios/logs",
        build_root / "ios/temp/staging",
    ):
        directory.mkdir(parents=True, exist_ok=True)
    configuration = select_configuration()
    log_dir = build_root / "ios/logs" / configuration.lower()
    log_dir.mkdir(parents=True, exist_ok=True)
    destination_kind = select_destination()
    project = prepare_project(repo, project_dir, build_root)
    cleanup_paths: list[Path] = []
    try:
        if destination_kind == "simulator":
            result = run(
                ["xcrun", "simctl", "list", "devices", "available", "--json"],
                capture=True,
            )
            devices = available_simulators(json.loads(result.stdout))
        else:
            device_fd, device_name = tempfile.mkstemp(
                prefix="ciao-gui-ios-devices.", dir=log_dir
            )
            os.close(device_fd)
            device_json = Path(device_name)
            cleanup_paths.append(device_json)
            with device_json.open("w", encoding="utf-8") as output:
                result = subprocess.run(
                    ["xcrun", "xcdevice", "list"], stdout=output,
                    stderr=subprocess.PIPE, text=True,
                )
            if result.returncode:
                raise LauncherError(
                    "Non riesco a leggere i dispositivi Xcode. Collega e sblocca "
                    "l'iPhone, poi autorizza il Mac nella finestra sul telefono."
                )
            devices = available_iphones(json.loads(device_json.read_text(encoding="utf-8")))
        device = select_device(devices, destination_kind)
        device_id = device.get("udid") or device["identifier"]
        device_name = device.get("name") or device.get("modelName") or "iPhone senza nome"
        install_method = ""
        team = ""
        if destination_kind == "simulator":
            if device.get("state") != "Booted":
                run(["xcrun", "simctl", "boot", device_id])
            run(["xcrun", "simctl", "bootstatus", device_id, "-b"])
            product_platform = "iphonesimulator"
        else:
            product_platform = "iphoneos"
            version = device.get("operatingSystemVersion", "versione sconosciuta")
            try:
                major = int(version.split(".", 1)[0])
            except ValueError as exc:
                raise LauncherError(
                    f"Non riesco a determinare la versione iOS del dispositivo: {version}"
                ) from exc
            install_method = "ios-deploy" if major < 17 else "devicectl"
            if install_method == "ios-deploy" and configuration == "Release" and not shutil.which("ios-deploy"):
                raise LauncherError(
                    f"Per iOS {version} installa ios-deploy nel macOS guest: brew install ios-deploy"
                )
            requested_team = os.environ.get("DEVELOPMENT_TEAM", "")
            if install_method == "ios-deploy":
                profile = find_provisioning_profile(device_id, derived_data, requested_team)
                if profile:
                    profile_uuid, profile_team = profile
                    if not requested_team:
                        os.environ["DEVELOPMENT_TEAM"] = profile_team
                    print(f"Profilo Xcode gestito trovato: {profile_uuid}")
                else:
                    print("Nessun provisioning profile locale trovato; proverò la firma automatica di Xcode.")
            team = resolve_team(project, configuration, os.environ.get("DEVELOPMENT_TEAM", ""))
            print(f"Team ID di sviluppo: {team}")

        print(f"\nBuild Ciao-GUI iOS {configuration} per {device_name}")
        xcode_args = [
            "-project", str(project), "-scheme", "Ciao-GUI",
            "-configuration", configuration, "-destination", f"id={device_id}",
            "-derivedDataPath", str(derived_data), f"CARGO_TARGET_DIR={cargo_target}",
        ]
        if destination_kind == "device":
            xcode_args += [
                f"DEVELOPMENT_TEAM={team}", "-allowProvisioningUpdates",
                "-allowProvisioningDeviceRegistration", "CODE_SIGN_STYLE=Automatic",
            ]
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S") + f"-{os.getpid()}"
        log_path = log_dir / f"xcodebuild-{stamp}.log"
        if destination_kind == "device" and configuration == "Release":
            archive = build_root / "ios/artifacts/archive" / f"Ciao-GUI-{stamp}.xcarchive"
            export_dir = build_root / "ios/artifacts/ipa" / stamp
            archive.parent.mkdir(parents=True, exist_ok=True)
            export_dir.mkdir(parents=True, exist_ok=True)
            print(f"Creazione archivio iOS: {archive}")
            stream_to_log(["xcodebuild", *xcode_args, "-archivePath", str(archive), "archive"], log_path)
            app_path = archive / "Products/Applications/Ciao-GUI.app"
            export_options = build_root / "ios/temp/staging" / f"export-options-{os.getpid()}.plist"
            cleanup_paths.append(export_options)
            with export_options.open("wb") as file:
                plistlib.dump({
                    "method": "development", "signingStyle": "automatic", "teamID": team,
                }, file)
            run(["plutil", "-lint", str(export_options)])
            print(f"Esportazione IPA in: {export_dir}")
            stream_to_log([
                "xcodebuild", "-exportArchive", "-archivePath", str(archive),
                "-exportPath", str(export_dir), "-exportOptionsPlist",
                str(export_options), "-allowProvisioningUpdates",
            ], log_path, append=True)
            ipa_files = [p for p in export_dir.glob("*.ipa") if p.is_file() and p.stat().st_size]
            if not ipa_files:
                raise LauncherError(f"Xcode non ha prodotto un file IPA in: {export_dir}")
            print(f"Archivio iOS: {archive}")
            print(f"Pacchetto IPA: {ipa_files[0]}")
        else:
            stream_to_log(["xcodebuild", *xcode_args, "build"], log_path)
            app_path = derived_data / "Build/Products" / f"{configuration}-{product_platform}" / "Ciao-GUI.app"
        print(f"Log build Xcode: {log_path}")
        if not app_path.is_dir():
            raise LauncherError(f"App iOS compilata non trovata: {app_path}")
        if configuration == "Debug":
            print("Build Debug completata per "
                  f"{device_name}. Apro il progetto con lo scheme LLDB condiviso.")
            try:
                run(["open", "-a", "Xcode", str(project)])
            except LauncherError as exc:
                raise LauncherError(
                    f"Non riesco ad aprire Xcode. Apri {project} e avvia Ciao-GUI con Run (▶)."
                ) from exc
            print(f"In Xcode seleziona {device_name}, verifica lo scheme Ciao-GUI (Debug) e premi Run (▶).")
            return 0
        staging_root = build_root / "ios/temp/staging"
        staging = Path(tempfile.mkdtemp(prefix="ciao-gui-ios-app.", dir=staging_root))
        cleanup_paths.append(staging)
        staged_app = staging / "Ciao-GUI.app"
        shutil.copytree(app_path, staged_app, symlinks=True)
        if destination_kind == "simulator":
            run(["open", "-a", "Simulator", "--args", "-CurrentDeviceUDID", device_id])
            run(["xcrun", "simctl", "install", device_id, str(staged_app)])
        elif install_method == "ios-deploy":
            run(["ios-deploy", "--id", device_id, "--bundle", str(staged_app), "--no-wifi"])
        else:
            run(["xcrun", "devicectl", "device", "install", "app",
                 "--device", device_id, str(staged_app)])
        print(f"Ciao-GUI iOS {configuration} installata su {device_name}. Avvio non eseguito.")
        return 0
    finally:
        for path in cleanup_paths:
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (LauncherError, OSError, json.JSONDecodeError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        raise SystemExit(1)
