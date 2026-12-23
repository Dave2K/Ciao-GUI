#!/usr/bin/env python3
"""Build and launch the macOS Native app inside its Ciao-GUI.app bundle."""
from __future__ import annotations

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time

ICON_SIZES = (
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
)
LSREGISTER_CANDIDATES = (
    "/System/Library/Frameworks/CoreServices.framework/Versions/A/Frameworks/LaunchServices.framework/Versions/A/Support/lsregister",
    "/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister",
)


class RunMacOSError(RuntimeError):
    """Controlled launcher error."""


def repository_root(script_file: str | Path) -> Path:
    root = Path(script_file).resolve().parents[2]
    if root.name != "Ciao-GUI":
        raise RunMacOSError(f"Root repository inattesa: {root}")
    return root


def select_profile(choice: str) -> tuple[str, str]:
    value = choice.strip() or "1"
    if value == "1":
        return "Release", "release"
    if value == "2":
        return "Debug", "debug"
    raise RunMacOSError("Scelta non valida.")


def require_commands(names: tuple[str, ...], *, which=shutil.which) -> None:
    for name in names:
        if which(name) is None:
            raise RunMacOSError(f"Comando richiesto non trovato: {name}")


def run(args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None,
        runner=subprocess.run) -> subprocess.CompletedProcess:
    result = runner(args, cwd=cwd, env=env, check=False)
    if result.returncode:
        raise RunMacOSError(f"Comando fallito ({result.returncode}): {' '.join(args)}")
    return result


def build(root: Path, profile_dir: str, *, runner=subprocess.run) -> Path:
    target_dir = root / "build" / "macos" / "native" / "cargo"
    logs_dir = root / "build" / "macos" / "native" / "logs" / profile_dir
    if not (root / "Cargo.lock").is_file():
        raise RunMacOSError("Cargo.lock non trovato.")
    target_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["CARGO_TARGET_DIR"] = str(target_dir)
    env["CIAO_GUI_LOG_DIR"] = str(logs_dir)
    args = ["cargo", "build", "--locked", "--package", "ciao-gui-native", "--bin", "ciao-gui"]
    if profile_dir == "release":
        args.insert(2, "--release")
    run(args, cwd=root, env=env, runner=runner)
    executable = target_dir / profile_dir / "ciao-gui"
    if not executable.is_file() or not os.access(executable, os.X_OK):
        raise RunMacOSError(f"Eseguibile compilato non trovato: {executable}")
    return executable


def run_output(args: list[str], *, cwd: Path | None = None, runner=subprocess.run) -> str:
    result = runner(args, cwd=cwd, check=False, capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise RunMacOSError(f"Comando fallito ({result.returncode}): {' '.join(args)}")
    return result.stdout or ""


def bundle_info_plist() -> str:
    return """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDevelopmentRegion</key><string>it</string>
    <key>CFBundleExecutable</key><string>ciao-gui</string>
    <key>CFBundleIconFile</key><string>Ciao-GUI.icns</string>
    <key>CFBundleIdentifier</key><string>com.dave2k.ciaogui</string>
    <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
    <key>CFBundleName</key><string>Ciao-GUI</string>
    <key>CFBundleDisplayName</key><string>Ciao-GUI</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>0.1.0</string>
    <key>CFBundleVersion</key><string>1</string>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
"""


def create_bundle(root: Path, executable: Path, icon_source: Path, *, runner=subprocess.run) -> Path:
    app_root = root / "build" / "macos" / "native" / "artifacts" / "app"
    app_bundle = app_root / "Ciao-GUI.app"
    iconset = app_root / "Ciao-GUI.iconset"
    if not icon_source.is_file():
        raise RunMacOSError(f"Icona applicazione non trovata: {icon_source}")
    app_root.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(iconset, ignore_errors=True)
    shutil.rmtree(app_bundle, ignore_errors=True)
    (iconset).mkdir()
    (app_bundle / "Contents" / "MacOS").mkdir(parents=True)
    (app_bundle / "Contents" / "Resources").mkdir(parents=True)

    for filename, pixels in ICON_SIZES:
        run(["sips", "-z", str(pixels), str(pixels), str(icon_source),
             "--out", str(iconset / filename)], runner=runner)
    icon_file = app_bundle / "Contents" / "Resources" / "Ciao-GUI.icns"
    run(["iconutil", "-c", "icns", "-o", str(icon_file), str(iconset)], runner=runner)
    shutil.rmtree(iconset)
    if not icon_file.is_file() or icon_file.stat().st_size == 0:
        raise RunMacOSError(f"iconutil non ha creato l'icona: {icon_file}")

    app_executable = app_bundle / "Contents" / "MacOS" / "ciao-gui"
    shutil.copy2(executable, app_executable)
    app_executable.chmod(0o755)
    (app_bundle / "Contents" / "Info.plist").write_text(bundle_info_plist(), encoding="utf-8")
    (app_bundle / "Contents" / "PkgInfo").write_bytes(b"APPL????")
    run_output(["plutil", "-lint", str(app_bundle / "Contents" / "Info.plist")], runner=runner)
    icon_type = run_output(["file", str(icon_file)], runner=runner)
    if "Mac OS X icon" not in icon_type:
        raise RunMacOSError(f"Il file generato non è riconosciuto come icona macOS: {icon_file}")
    executable_type = run_output(["file", str(app_executable)], runner=runner)
    if "Mach-O" not in executable_type:
        raise RunMacOSError(f"L'eseguibile nel bundle non è un binario Mach-O: {app_executable}")
    return app_bundle


def register_bundle(app_bundle: Path, *, runner=subprocess.run, exists=os.path.exists, executable=os.access) -> None:
    for candidate in LSREGISTER_CANDIDATES:
        if exists(candidate) and executable(candidate, os.X_OK):
            try:
                run([candidate, "-f", str(app_bundle)], runner=runner)
            except RunMacOSError:
                print("AVVISO: registrazione LaunchServices non riuscita.")
            return
    print("AVVISO: lsregister non trovato; macOS registrerà il bundle al primo avvio.")


def main(argv: list[str] | None = None) -> int:
    del argv
    started = time.perf_counter()
    if platform.system() != "Darwin":
        print("ERRORE: Questo script va eseguito su macOS.", file=sys.stderr)
        return 1
    try:
        root = repository_root(__file__)
        if not (root / "Cargo.lock").is_file():
            raise RunMacOSError("Cargo.lock non trovato.")
        require_commands(("cargo", "sips", "iconutil", "open", "plutil", "file"))
        icon_source = root / "sources" / "assets" / "branding" / "Robot italiano sorridente in primo piano ritagliato.png"
        if not icon_source.is_file():
            raise RunMacOSError(f"Icona applicazione non trovata: {icon_source}")
        print("Profilo di esecuzione:")
        print("  1) Release")
        print("  2) Debug")
        profile_name, profile_dir = select_profile(input("Seleziona [1/2] (default 1): "))
        print(f"Compilazione Ciao-GUI macOS ({profile_name})")
        executable = build(root, profile_dir)
        app_bundle = create_bundle(root, executable, icon_source)
        register_bundle(app_bundle)
        app_bundle.touch()
        print(f"Bundle creato: {app_bundle}")
        print(f"Icona bundle: {app_bundle / 'Contents' / 'Resources' / 'Ciao-GUI.icns'}")
        print("Info.plist: valido")
        print(f"Avvio Ciao-GUI macOS ({profile_name})")
        run(["open", "-n", "-W", str(app_bundle)])
        print(f"[CIAO-GUI] Durata launcher macOS: {(time.perf_counter() - started):.1f} s")
        return 0
    except (RunMacOSError, OSError, subprocess.SubprocessError) as error:
        print(f"ERRORE: {error}", file=sys.stderr)
        print(f"[CIAO-GUI] Durata launcher macOS: {(time.perf_counter() - started):.1f} s (fallito)")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
