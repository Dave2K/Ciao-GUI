#!/usr/bin/env python3
"""Compila la libreria Rust Android e crea l'APK senza gestire il lifecycle ADB.

La selezione/accensione dell'AVD e l'installazione/avvio dell'app appartengono
all'orchestratore. Questo componente riceve un seriale ADB già pronto.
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
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Sequence


TOOLS_ROOT = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS_ROOT))
from common.config import (  # noqa: E402
    ConfigError, validate_boolean, validate_choice, validate_number,
)
from tools.common.project_config import (  # noqa: E402
    ProjectConfigError, add_config_argument, load_project_config, resolve_build_layout_path,
)


class BuildError(RuntimeError):
    """Errore di preparazione o compilazione Android."""


ANDROID_MIN_SDK = ""
GRADLE_INSTALL_DIRECTORY = ""


def apply_shared_settings(project: dict, *, root: Path = ROOT) -> None:
    shared = project.get("execution", {}).get("environment", {}).get("shared")
    minimum_sdk = shared.get("android_min_sdk") if isinstance(shared, dict) else None
    if not isinstance(minimum_sdk, str) or not minimum_sdk.isdigit():
        raise ConfigError("execution.environment.shared.android_min_sdk deve essere una versione minima numerica.")
    environment = project.get("execution", {}).get("environment", {})
    host = {"Linux": "linux", "Windows": "windows", "Darwin": "macos"}.get(platform.system())
    platform_config = environment.get("platform", {}).get(host, {}) if host else {}
    android_modules = (
        platform_config.get("targets", {}).get("android", {}).get("modules", {})
        if isinstance(platform_config, dict) else {}
    )
    gradle_config = android_modules.get("gradle", {}) if isinstance(android_modules, dict) else {}
    install_directory = gradle_config.get("install_directory")
    if not isinstance(install_directory, str) or not install_directory.strip():
        raise ConfigError("execution.environment.platform.*.targets.android.modules.gradle.install_directory non valido.")
    candidate = Path(install_directory).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as error:
        raise ConfigError("Gradle install_directory deve rimanere nella repository.") from error
    global ANDROID_MIN_SDK, GRADLE_INSTALL_DIRECTORY
    ANDROID_MIN_SDK = minimum_sdk
    GRADLE_INSTALL_DIRECTORY = str(resolved)

@dataclass
class BuildContext:
    profile: str
    serial: str
    ui_testing: bool
    sdk: Path
    ndk: Path
    java_home: Path
    gradle: Path
    adb: str
    rust_target: str
    android_abi: str
    ndk_host_tag: str
    build_root: Path
    cargo_target: Path
    log_dir: Path
    gradle_user_home: Path
    gradle_build_dir: Path
    gradle_project_cache: Path
    jni_libs_dir: Path
    apk_dir: Path
    signing_dir: Path
    env: dict[str, str]


def fail(message: str) -> None:
    raise BuildError(message)


def executable_name(name: str) -> str:
    return name + ".exe" if os.name == "nt" and not name.lower().endswith(".exe") else name


def host_ndk_tag() -> str:
    system = platform.system().lower()
    machine = platform.machine().lower()
    if system == "linux":
        if machine not in ("x86_64", "amd64"):
            fail(f"NDK host non supportato in questa fase: {system}/{machine}")
        return "linux-x86_64"
    if system == "darwin":
        if machine in ("arm64", "aarch64"):
            return "darwin-arm64"
        if machine in ("x86_64", "amd64"):
            return "darwin-x86_64"
    if system == "windows" and machine in ("x86_64", "amd64"):
        return "windows-x86_64"
    fail(f"NDK host non supportato: {system}/{machine}")
    raise AssertionError("unreachable")


def rust_target_for_abi(abi: str) -> str:
    targets = {
        "arm64-v8a": "aarch64-linux-android",
        "armeabi-v7a": "armv7-linux-androideabi",
        "x86_64": "x86_64-linux-android",
        "x86": "i686-linux-android",
    }
    try:
        return targets[abi]
    except KeyError:
        fail(f"ABI Android non supportata: {abi}")


def run_command(
    argv: Sequence[str],
    *,
    env: dict[str, str],
    cwd: Path = ROOT,
    timeout: float = 1800,
    log_file: Path | None = None,
    dry_run: bool = False,
) -> subprocess.CompletedProcess[str]:
    command = [str(item) for item in argv]
    print("$ " + subprocess.list2cmdline(command), flush=True)
    if dry_run:
        return subprocess.CompletedProcess(command, 0, "", "")
    started = time.monotonic()
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        output = error.stdout or ""
        if isinstance(output, bytes):
            output = output.decode(errors="replace")
        if log_file:
            log_file.write_text(output, encoding="utf-8", errors="replace")
        fail(f"Timeout dopo {timeout:g}s: {' '.join(command)}\n{output[-5000:]}")
    except OSError as error:
        fail(f"Impossibile eseguire {' '.join(command)}: {error}")

    output = result.stdout or ""
    if output:
        print(output, end="" if output.endswith("\n") else "\n", flush=True)
    if log_file:
        log_file.write_text(output, encoding="utf-8", errors="replace")
    duration = time.monotonic() - started
    if result.returncode != 0:
        fail(
            f"Comando fallito (exit {result.returncode}, {duration:.1f}s): "
            f"{' '.join(command)}\n{output[-5000:]}"
        )
    return result


def find_sdk() -> Path:
    candidates: list[Path] = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = os.environ.get(key, "").strip()
        if value:
            candidates.append(Path(value).expanduser())
    home = Path.home()
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "")
        if local:
            candidates.append(Path(local) / "Android" / "Sdk")
    elif sys.platform == "darwin":
        candidates.append(home / "Library" / "Android" / "sdk")
    candidates.append(home / "Android" / "Sdk")
    for candidate in candidates:
        if candidate.is_dir():
            return candidate.resolve()
    fail("Android SDK non trovato. Impostare ANDROID_HOME o ANDROID_SDK_ROOT.")
    raise AssertionError("unreachable")


def find_adb(sdk: Path) -> str:
    configured = os.environ.get("ADB", "").strip()
    if configured:
        located = shutil.which(configured)
        candidate = Path(configured).expanduser()
        if located:
            return located
        if candidate.is_file():
            return str(candidate.resolve())
        fail(f"ADB indica un eseguibile non trovato: {configured}")
    candidate = sdk / "platform-tools" / executable_name("adb")
    if candidate.is_file():
        return str(candidate)
    located = shutil.which("adb")
    if located:
        return located
    fail(f"ADB non trovato: {candidate}")


def version_tuple(value: str) -> tuple[int, ...] | None:
    match = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?(?:-ext(\d+))?", value)
    if not match:
        return None
    parts = tuple(int(part or 0) for part in match.groups()[:4])
    extension = match.group(5)
    return parts + ((int(extension),) if extension else ())


def find_ndk(sdk: Path) -> tuple[Path, str]:
    configured = os.environ.get("ANDROID_NDK_ROOT") or os.environ.get("NDK_HOME")
    candidates: list[Path] = []
    if configured:
        candidates.append(Path(configured).expanduser())
    candidates.extend((sdk / "ndk").glob("*"))

    installed: list[tuple[tuple[int, ...], Path, str]] = []
    seen: set[Path] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        seen.add(candidate)
        properties = candidate / "source.properties"
        if not candidate.is_dir() or not properties.is_file():
            continue
        match = re.search(r"^Pkg\.Revision\s*=\s*(.+?)\s*$", properties.read_text(encoding="utf-8"), re.MULTILINE)
        revision = match.group(1) if match else ""
        parsed = version_tuple(revision) if re.fullmatch(r"\d+(?:\.\d+){1,3}", revision) else None
        if parsed:
            installed.append((parsed, candidate.resolve(), revision))
    if installed:
        _, path, revision = max(installed, key=lambda item: item[0])
        return path, revision
    fail("Android NDK stabile non trovato. Eseguire prima la task 30 UPDATE oppure impostare ANDROID_NDK_ROOT.")


def find_latest_android_platform(sdk: Path) -> tuple[int, int, int, Path]:
    platforms = sdk / "platforms"
    candidates: list[tuple[tuple[int, int, int], int, int, int, Path]] = []
    for item in platforms.glob("android-*"):
        match = re.fullmatch(r"android-(\d+)(?:\.(\d+))?(?:-ext(\d+))?", item.name)
        source_properties = item / "source.properties"
        if not match or not (item / "android.jar").is_file() or not source_properties.is_file():
            continue
        properties = {}
        for line in source_properties.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                properties[key.strip()] = value.strip()
        if properties.get("AndroidVersion.CodeName", "REL") != "REL":
            continue
        api_value = properties.get("AndroidVersion.ApiLevel", match.group(1))
        api_match = re.fullmatch(r"(\d+)(?:\.(\d+))?", api_value)
        if not api_match:
            continue
        try:
            api = int(api_match.group(1))
            minor_value = properties.get("AndroidVersion.Minor")
            minor = int(minor_value) if minor_value is not None else int(
                api_match.group(2) or match.group(2) or 0
            )
            extension_value = properties.get("AndroidVersion.ExtensionLevel", match.group(3) or 0)
            extension = int(extension_value)
        except (TypeError, ValueError):
            continue
        candidates.append(((api, minor, extension), api, minor, extension, item))
    if not candidates:
        fail(f"Nessuna Android SDK Platform stabile installata in {platforms}. Eseguire prima la task 30 UPDATE.")
    _, api, minor, extension, path = max(candidates, key=lambda item: item[0])
    return api, minor, extension, path

def find_latest_gradle(install_root: Path) -> tuple[str, Path]:
    candidates: list[tuple[tuple[int, ...], str, Path]] = []
    for item in install_root.glob("gradle-*"):
        if not item.is_dir():
            continue
        version = item.name.removeprefix("gradle-")
        parsed = version_tuple(version)
        binary = item / "bin" / executable_name("gradle")
        if parsed and binary.is_file():
            candidates.append((parsed, version, binary))
    if not candidates:
        fail(f"Nessuna distribuzione Gradle installata in {install_root}. Eseguire prima la task 30 UPDATE.")
    _, version, binary = max(candidates, key=lambda item: item[0])
    return version, binary


def find_java_home() -> tuple[Path, int]:
    configured = os.environ.get("ANDROID_JAVA_HOME") or os.environ.get("JAVA_HOME")
    if configured:
        candidate = Path(configured).expanduser()
    else:
        javac = shutil.which("javac")
        if not javac:
            fail("JDK non trovato: installare il JDK corrente (minimo 17) o impostare ANDROID_JAVA_HOME.")
        candidate = Path(javac).resolve().parent.parent
    java = candidate / "bin" / executable_name("java")
    javac = candidate / "bin" / executable_name("javac")
    if not java.is_file() or not javac.is_file():
        fail(f"JDK incompleto in {candidate}: servono java e javac.")
    java_result = subprocess.run([str(java), "-version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    javac_result = subprocess.run([str(javac), "-version"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False)
    java_match = re.search(r'version "([0-9]+)', java_result.stdout)
    javac_match = re.search(r"javac\s+([0-9]+)", javac_result.stdout)
    java_major = int(java_match.group(1)) if java_match else 0
    javac_major = int(javac_match.group(1)) if javac_match else 0
    if java_result.returncode or javac_result.returncode or java_major < 17 or javac_major < 17 or java_major != javac_major:
        fail(f"Serve JDK >=17 con java e javac coerenti. Rilevati: java {java_major}, javac {javac_major}.")
    return candidate.resolve(), java_major

def prepare_context(args: argparse.Namespace, project: dict | None = None) -> BuildContext:
    if ROOT.name != "Ciao-GUI" or not (ROOT / "Cargo.toml").is_file() or not (ROOT / "Cargo.lock").is_file():
        fail(f"Root repository Ciao-GUI non valida: {ROOT}")
    project = project or getattr(args, "project", None)
    if not isinstance(project, dict):
        fail("Configurazione project.json non disponibile per il build layout Android.")
    host = {"Linux": "host.kubuntu", "Windows": "host.windows", "Darwin": "host.macos"}.get(platform.system())
    if host is None:
        fail(f"Host Android non supportato: {platform.system()}")
    try:
        cargo_target = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/cargo",
        )
        log_dir = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", f"android/logs/{args.profile.lower()}",
        )
        gradle_user_home = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/cache/gradle/user-home",
        )
        gradle_build_dir = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/gradle/build",
        )
        gradle_project_cache = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/cache/gradle/project-cache",
        )
        jni_libs_dir = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/artifacts/jniLibs",
        )
        apk_dir = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/artifacts/apk",
        )
        signing_dir = resolve_build_layout_path(
            ROOT, project, host, "target.native-android", "android/cache/signing",
        )
    except ProjectConfigError as error:
        fail(f"Layout build Android non valido: {error}")
    build_root = ROOT / "build"
    if not cargo_target.is_dir():
        fail(f"Directory Cargo assente: {cargo_target}. Eseguire prima la preparazione directory build.")
    sdk = find_sdk()
    ndk, ndk_revision = find_ndk(sdk)
    java_home, java_major = find_java_home()
    adb = find_adb(sdk)
    ndk_tag = host_ndk_tag()
    gradle_root = Path(GRADLE_INSTALL_DIRECTORY)
    if not gradle_root.is_absolute():
        gradle_root = ROOT / gradle_root
    gradle_version, gradle = find_latest_gradle(gradle_root)
    android_compile_sdk, android_compile_sdk_minor, android_compile_sdk_extension, _ = find_latest_android_platform(sdk)
    env = os.environ.copy()
    env.update({
        "CIAO_GUI_ANDROID_COMPILE_SDK": str(android_compile_sdk),
        "CIAO_GUI_ANDROID_COMPILE_SDK_MINOR": str(android_compile_sdk_minor),
        "CIAO_GUI_ANDROID_COMPILE_SDK_EXTENSION": str(android_compile_sdk_extension),
        "ANDROID_HOME": str(sdk),
        "ANDROID_SDK_ROOT": str(sdk),
        "ANDROID_NDK_ROOT": str(ndk),
        "ANDROID_NDK_HOME": str(ndk),
        "NDK_HOME": str(ndk),
        "JAVA_HOME": str(java_home),
        "CARGO_TARGET_DIR": str(cargo_target),
        "GRADLE_USER_HOME": str(gradle_user_home),
        "CIAO_GUI_ANDROID_GRADLE_BUILD_DIR": str(gradle_build_dir),
        "CIAO_GUI_ANDROID_JNI_LIBS_DIR": str(jni_libs_dir),
    })
    path_parts = [
        str(java_home / "bin"),
        str(sdk / "platform-tools"),
        str(sdk / "emulator"),
        str(Path.home() / ".cargo" / "bin"),
        env.get("PATH", ""),
    ]
    env["PATH"] = os.pathsep.join(part for part in path_parts if part)
    if not args.dry_run:
        version = run_command([str(gradle), "--version"], env=env, timeout=60)
        if f"Gradle {gradle_version}" not in version.stdout:
            fail(f"Versione Gradle non valida: attesa {gradle_version}.")
    print(f"SDK: {sdk}")
    print(f"NDK: {ndk} (versione {ndk_revision})")
    print(f"JDK: {java_home} (Java {java_major}, minimo 17)")
    print(f"Android SDK Platform: API {android_compile_sdk}")
    print(f"Gradle: {gradle} ({gradle_version}, ultima release installata)")
    return BuildContext(
        profile=args.profile,
        serial=args.serial,
        ui_testing=args.ui_testing,
        sdk=sdk,
        ndk=ndk,
        java_home=java_home,
        gradle=gradle,
        adb=adb,
        rust_target="",
        android_abi="",
        ndk_host_tag=ndk_tag,
        build_root=build_root,
        cargo_target=cargo_target,
        log_dir=log_dir,
        gradle_user_home=gradle_user_home,
        gradle_build_dir=gradle_build_dir,
        gradle_project_cache=gradle_project_cache,
        jni_libs_dir=jni_libs_dir,
        apk_dir=apk_dir,
        signing_dir=signing_dir,
        env=env,
    )


def detect_device_abi(context: BuildContext, args: argparse.Namespace) -> None:
    result = run_command(
        [context.adb, "-s", context.serial, "shell", "getprop", "ro.product.cpu.abilist"],
        env=context.env,
        timeout=args.adb_timeout,
        dry_run=args.dry_run,
    )
    abi_list = result.stdout.strip().replace("\r", "")
    if not abi_list:
        result = run_command(
            [context.adb, "-s", context.serial, "shell", "getprop", "ro.product.cpu.abi"],
            env=context.env,
            timeout=args.adb_timeout,
            dry_run=args.dry_run,
        )
        abi_list = result.stdout.strip().replace("\r", "")
    if args.dry_run and not abi_list:
        abi_list = "x86_64"
    if not abi_list:
        fail(f"ADB non ha restituito l'ABI per il dispositivo {context.serial}.")
    context.android_abi = abi_list.split(",", 1)[0].strip()
    context.rust_target = rust_target_for_abi(context.android_abi)
    if context.ui_testing:
        emulator = run_command(
            [context.adb, "-s", context.serial, "shell", "getprop", "ro.kernel.qemu"],
            env=context.env,
            timeout=args.adb_timeout,
            dry_run=args.dry_run,
        )
        if not args.dry_run and emulator.stdout.strip() != "1":
            fail("La build UI-testing Android richiede un AVD (ro.kernel.qemu=1).")
    print(f"Dispositivo: {context.serial}")
    print(f"ABI Android: {context.android_abi}")
    print(f"Target Rust: {context.rust_target}")


def verify_rust_target(context: BuildContext, args: argparse.Namespace) -> None:
    rustup = shutil.which("rustup", path=context.env.get("PATH"))
    if not rustup:
        fail("rustup non trovato nel PATH.")
    result = run_command([rustup, "target", "list", "--installed"], env=context.env, timeout=30, dry_run=args.dry_run)
    if not args.dry_run and context.rust_target not in result.stdout.split():
        fail(f"Target Rust mancante: {context.rust_target}. Installarlo prima con: rustup target add {context.rust_target}")

def prepare_linker(context: BuildContext) -> Path:
    toolchain = context.ndk / "toolchains" / "llvm" / "prebuilt" / context.ndk_host_tag / "bin"
    names = {
        "aarch64-linux-android": f"aarch64-linux-android{ANDROID_MIN_SDK}-clang",
        "armv7-linux-androideabi": f"armv7a-linux-androideabi{ANDROID_MIN_SDK}-clang",
        "x86_64-linux-android": f"x86_64-linux-android{ANDROID_MIN_SDK}-clang",
        "i686-linux-android": f"i686-linux-android{ANDROID_MIN_SDK}-clang",
    }
    linker = toolchain / executable_name(names[context.rust_target])
    if not linker.is_file():
        fail(f"Linker NDK non trovato: {linker}")
    target_env = context.rust_target.upper().replace("-", "_")
    context.env[f"CARGO_TARGET_{target_env}_LINKER"] = str(linker)
    context.env["CC"] = str(linker)
    context.env["AR"] = str(toolchain / executable_name("llvm-ar"))
    context.env["PATH"] = str(toolchain) + os.pathsep + context.env["PATH"]
    return toolchain


def prepare_signing(context: BuildContext, args: argparse.Namespace) -> None:
    if context.profile != "Release" or context.env.get("CARGO_APK_RELEASE_KEYSTORE"):
        return
    keystore = context.signing_dir / "debug.keystore"
    if not keystore.is_file():
        legacy = Path.home() / ".android" / "debug.keystore"
        if legacy.is_file():
            if not args.dry_run:
                keystore.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(legacy, keystore)
            else:
                print(f"[DRY-RUN] Copia keystore locale: {legacy} -> {keystore}")
        else:
            keytool = shutil.which(executable_name("keytool"), path=context.env.get("PATH"))
            if not keytool:
                keytool_candidate = context.java_home / "bin" / executable_name("keytool")
                keytool = str(keytool_candidate) if keytool_candidate.is_file() else None
            if not keytool:
                fail("keytool non trovato: impossibile creare il keystore locale.")
            if args.dry_run:
                print(f"[DRY-RUN] Creazione keystore: {keystore}")
            else:
                keystore.parent.mkdir(parents=True, exist_ok=True)
                command = [
                    keytool, "-genkeypair", "-v", "-keystore", str(keystore),
                    "-storepass", "android", "-keypass", "android",
                    "-alias", "androiddebugkey", "-keyalg", "RSA", "-keysize", "2048",
                    "-validity", "10000", "-dname", "CN=Android Debug,O=Android,C=US",
                ]
                run_command(command, env=context.env, timeout=120, dry_run=False)
    if not args.dry_run and os.name != "nt":
        keystore.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(keystore.parent, 0o700)
        if keystore.is_file():
            os.chmod(keystore, 0o600)
    context.env["CARGO_APK_RELEASE_KEYSTORE"] = str(keystore)
    context.env.setdefault("CARGO_APK_RELEASE_KEYSTORE_PASSWORD", "android")


def verify_cxx_runtime_dependency(context: BuildContext, library: Path) -> None:
    """Rifiuta una libreria Android che non dichiara la dipendenza libc++_shared."""
    toolchain = context.ndk / "toolchains" / "llvm" / "prebuilt" / context.ndk_host_tag / "bin"
    readelf = toolchain / executable_name("llvm-readelf")
    if not readelf.is_file():
        fail(f"llvm-readelf NDK non trovato: {readelf}")
    result = run_command(
        [str(readelf), "-d", str(library)],
        env=context.env,
        timeout=30,
        dry_run=False,
    )
    if "libc++_shared.so" not in result.stdout:
        fail(
            "La libreria Rust Android non dichiara DT_NEEDED per libc++_shared.so. "
            "Controllare il linker Rust e RUSTFLAGS."
        )


def copy_runtime_cxx_library(context: BuildContext, jni_root: Path) -> Path:
    """Pacchetta la libc++ condivisa della stessa NDK usata dal linker Rust."""
    runtime = context.ndk / "toolchains" / "llvm" / "prebuilt" / context.ndk_host_tag / "sysroot" / "usr" / "lib" / context.rust_target / "libc++_shared.so"
    if not runtime.is_file():
        fail(f"Runtime Android libc++_shared.so non trovato nella NDK selezionata: {runtime}")
    destination = jni_root / context.android_abi / "libc++_shared.so"
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(runtime, destination)
    print(f"Runtime C++ Android: {destination}")
    return destination


def build(context: BuildContext, args: argparse.Namespace) -> Path:
    profile_dir = "release" if context.profile == "Release" else "debug"
    variant = context.profile
    logs = context.log_dir
    if not args.dry_run:
        logs.mkdir(parents=True, exist_ok=True)
        context.apk_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    rust_log = logs / f"rust-{profile_dir}-{timestamp}.log"
    cargo_args = [
        "cargo", "build", "--locked",
        "--manifest-path", str(ROOT / "sources" / "apps" / "native" / "Cargo.toml"),
        "--package", "ciao-gui-native", "--lib",
        "--target", context.rust_target,
    ]
    if context.profile == "Release":
        cargo_args.append("--release")
    if context.ui_testing:
        cargo_args.extend(["--features", "ui-testing"])
        context.env["SLINT_EMIT_DEBUG_INFO"] = "1"
    run_command(cargo_args, env=context.env, timeout=args.build_timeout, log_file=rust_log, dry_run=args.dry_run)

    library = context.cargo_target / context.rust_target / profile_dir / "libciao_gui_native.so"
    if not args.dry_run and (not library.is_file() or library.stat().st_size == 0):
        fail(f"Libreria Rust Android non trovata o vuota: {library}")
    if not args.dry_run:
        verify_cxx_runtime_dependency(context, library)
    jni_root = Path(context.env["CIAO_GUI_ANDROID_JNI_LIBS_DIR"])
    jni_library = jni_root / context.android_abi / "libciao_gui_native.so"
    if not args.dry_run:
        jni_library.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(library, jni_library)
        copy_runtime_cxx_library(context, jni_root)

    toolchain = context.ndk / "toolchains" / "llvm" / "prebuilt" / context.ndk_host_tag / "bin"
    if context.profile == "Release":
        strip = toolchain / executable_name("llvm-strip")
        if not strip.is_file():
            fail(f"llvm-strip NDK non trovato: {strip}")
        run_command(
            [str(strip), "--strip-unneeded", str(jni_library)],
            env=context.env, timeout=args.build_timeout,
            log_file=logs / f"strip-release-{timestamp}.log",
            dry_run=args.dry_run,
        )

    gradle_task = f"assemble{variant}"
    gradle_log = logs / f"gradle-{profile_dir}-{timestamp}.log"
    run_command(
        [
            str(context.gradle), "--no-daemon", "--console=plain",
            "--project-cache-dir", str(context.gradle_project_cache),
            "-p", str(ROOT / "sources" / "apps" / "native" / "android"),
            f":app:{gradle_task}",
        ],
        env=context.env, timeout=args.build_timeout, log_file=gradle_log,
        dry_run=args.dry_run,
    )
    apk_build = (
        Path(context.env["CIAO_GUI_ANDROID_GRADLE_BUILD_DIR"])
        / "outputs" / "apk" / profile_dir / f"app-{profile_dir}.apk"
    )
    apk = context.apk_dir / f"app-{profile_dir}.apk"
    if not args.dry_run:
        if not apk_build.is_file() or apk_build.stat().st_size == 0:
            fail(f"APK non trovato o vuoto dopo Gradle: {apk_build}")
        shutil.copy2(apk_build, apk)
    return apk


BUILD_PARAM_KEYS = (
    "profile", "ui_testing", "adb_timeout",
    "build_timeout", "dry_run", "verbose",
)


def load_build_params(
    path: str | None = None,
    *,
    script_dir: Path | None = None,
    serial: str | None = None,
) -> argparse.Namespace:
    """Carica la configurazione persistente e il seriale runtime CLI."""

    project_root = script_dir or ROOT
    project = load_project_config(project_root, path)
    apply_shared_settings(project, root=project_root)
    params = project.get("execution", {}).get("tools", {}).get("android", {}).get("builder")
    if not isinstance(params, dict):
        raise ConfigError("Sezione execution.tools.android.builder mancante o non valida.")
    unknown = sorted(set(params) - set(BUILD_PARAM_KEYS))
    missing = sorted(set(BUILD_PARAM_KEYS) - set(params))
    if unknown or missing:
        detail = []
        if unknown:
            detail.append("chiavi non riconosciute: " + ", ".join(unknown))
        if missing:
            detail.append("chiavi mancanti: " + ", ".join(missing))
        raise ConfigError("Configurazione builder non valida: " + "; ".join(detail))
    if not isinstance(serial, str) or not serial.strip():
        raise ConfigError("Specificare un seriale ADB non vuoto tramite --serial.")
    return argparse.Namespace(
        profile=validate_choice(params, "profile", ("Debug", "Release")),
        serial=serial.strip(),
        ui_testing=validate_boolean(params, "ui_testing"),
        adb_timeout=validate_number(params, "adb_timeout", minimum=0),
        build_timeout=validate_number(params, "build_timeout", minimum=0),
        dry_run=validate_boolean(params, "dry_run"),
        verbose=validate_boolean(params, "verbose"),
        project=project,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Android Ciao-GUI.")
    add_config_argument(parser)
    parser.add_argument("--serial", required=True, help="seriale ADB selezionato per questa build")
    cli = parser.parse_args(argv)
    try:
        args = load_build_params(cli.config_path, serial=cli.serial)
        context = prepare_context(args, args.project)
        detect_device_abi(context, args)
        verify_rust_target(context, args)
        prepare_linker(context)
        prepare_signing(context, args)
        if args.verbose:
            print(f"NDK host tag: {context.ndk_host_tag}")
            print(f"Cargo target directory: {context.cargo_target}")
            print(f"Gradle build directory: {context.env['CIAO_GUI_ANDROID_GRADLE_BUILD_DIR']}")
            print(f"JNI staging directory: {context.env['CIAO_GUI_ANDROID_JNI_LIBS_DIR']}")
        apk = build(context, args)
        result = {
            "result": "SUCCESS",
            "profile": context.profile,
            "serial": context.serial,
            "abi": context.android_abi,
            "rust_target": context.rust_target,
            "ui_testing": context.ui_testing,
            "apk": str(apk),
            "dry_run": args.dry_run,
        }
        print("ANDROID_BUILD_RESULT=" + json.dumps(result, ensure_ascii=False))
        return 0
    except (BuildError, ConfigError, ProjectConfigError, OSError, UnicodeError) as error:
        print(f"ERRORE BUILD ANDROID: {error}", file=sys.stderr)
        print("ANDROID_BUILD_RESULT=" + json.dumps({"result": "ERROR", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
