#!/usr/bin/env python3
"""Test unitari del builder Android Python: filesystem e processi sono simulati."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).with_name("android-build.py")
SPEC = importlib.util.spec_from_file_location("android_build", MODULE_PATH)
assert SPEC and SPEC.loader
android_build = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = android_build
SPEC.loader.exec_module(android_build)
android_build.apply_shared_settings(android_build.load_project_config(android_build.ROOT))


class BuildConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        android_build.apply_shared_settings(android_build.load_project_config(android_build.ROOT))

    def write_params(self, folder: Path, values: dict) -> Path:
        project = json.loads((android_build.ROOT / "project.json").read_text(encoding="utf-8"))
        project["execution"]["tools"]["android"]["builder"] = values
        path = folder / "project-test.json"
        path.write_text(json.dumps(project), encoding="utf-8")
        return path

    def valid_params(self) -> dict:
        return {
            "profile": "Debug",
            "ui_testing": False,
            "adb_timeout": 15,
            "build_timeout": 1800,
            "dry_run": True,
            "verbose": False,
        }

    def test_minimum_android_sdk_and_gradle_directory_come_from_project_config(self):
        self.assertEqual(android_build.ANDROID_MIN_SDK, "26")
        self.assertEqual(android_build.GRADLE_INSTALL_DIRECTORY, str(android_build.ROOT / "build/android/cache/tools/gradle"))

    def test_gradle_install_directory_comes_from_selected_project_config(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            project = json.loads((android_build.ROOT / "project.json").read_text(encoding="utf-8"))
            project["execution"]["environment"]["platform"]["linux"]["targets"]["android"]["modules"]["gradle"]["install_directory"] = "build/android/cache/gradle-custom"
            path = folder / "project-test.json"
            path.write_text(json.dumps(project), encoding="utf-8")
            android_build.load_build_params(str(path), serial="emulator-5554")
            self.assertEqual(android_build.GRADLE_INSTALL_DIRECTORY, str(android_build.ROOT / "build/android/cache/gradle-custom"))

    def test_valid_json_is_loaded(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            path = self.write_params(folder, self.valid_params())
            args = android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")
            self.assertEqual(args.profile, "Debug")
            self.assertEqual(args.serial, "emulator-5554")
            self.assertFalse(args.ui_testing)
            self.assertEqual(args.adb_timeout, 15)
            self.assertEqual(args.build_timeout, 1800)
            self.assertTrue(args.dry_run)
            self.assertFalse(args.verbose)

    def test_missing_required_key_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            values = self.valid_params()
            del values["profile"]
            path = self.write_params(folder, values)
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")

    def test_serial_is_required_at_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            path = self.write_params(Path(temp), self.valid_params())
            with self.assertRaisesRegex(android_build.ConfigError, "--serial"):
                android_build.load_build_params(str(path))

    def test_serial_is_not_allowed_in_project_configuration(self):
        with tempfile.TemporaryDirectory() as temp:
            values = {**self.valid_params(), "serial": "emulator-5554"}
            path = self.write_params(Path(temp), values)
            with self.assertRaisesRegex(android_build.ConfigError, "serial"):
                android_build.load_build_params(str(path), serial="emulator-5554")

    def test_cli_serial_is_used_for_this_build(self):
        with tempfile.TemporaryDirectory() as temp:
            path = self.write_params(Path(temp), self.valid_params())
            args = android_build.load_build_params(str(path), serial="emulator-5556")
        self.assertEqual(args.serial, "emulator-5556")

    def test_builder_cli_requires_serial(self):
        with tempfile.TemporaryDirectory() as temp:
            path = self.write_params(Path(temp), self.valid_params())
            with self.assertRaises(SystemExit) as caught:
                android_build.main(["-c", str(path)])
        self.assertEqual(caught.exception.code, 2)

    def test_unknown_key_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            values = self.valid_params()
            values["profile_override"] = "Release"
            path = self.write_params(folder, values)
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")

    def test_invalid_profile_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            values = self.valid_params()
            values["profile"] = "Fast"
            path = self.write_params(folder, values)
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")

    def test_empty_serial_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            path = self.write_params(folder, self.valid_params())
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="  ")

    def test_boolean_is_strict(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            values = self.valid_params()
            values["ui_testing"] = "false"
            path = self.write_params(folder, values)
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")

    def test_timeout_must_be_positive(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            values = self.valid_params()
            values["adb_timeout"] = 0
            path = self.write_params(folder, values)
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")

    def test_non_numeric_timeout_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            values = self.valid_params()
            values["build_timeout"] = "1800"
            path = self.write_params(folder, values)
            with self.assertRaises(android_build.ConfigError):
                android_build.load_build_params(str(path), script_dir=folder, serial="emulator-5554")


class AbiTests(unittest.TestCase):
    def test_supported_abis(self):
        expected = {
            "arm64-v8a": "aarch64-linux-android",
            "armeabi-v7a": "armv7-linux-androideabi",
            "x86_64": "x86_64-linux-android",
            "x86": "i686-linux-android",
        }
        for abi, target in expected.items():
            with self.subTest(abi=abi):
                self.assertEqual(android_build.rust_target_for_abi(abi), target)

    def test_unsupported_abi_fails(self):
        with self.assertRaises(android_build.BuildError):
            android_build.rust_target_for_abi("riscv64")


class HostTests(unittest.TestCase):
    @mock.patch.object(android_build.platform, "system", return_value="Linux")
    @mock.patch.object(android_build.platform, "machine", return_value="x86_64")
    def test_linux_ndk_tag(self, *_):
        self.assertEqual(android_build.host_ndk_tag(), "linux-x86_64")

    @mock.patch.object(android_build.platform, "system", return_value="Darwin")
    @mock.patch.object(android_build.platform, "machine", return_value="arm64")
    def test_apple_silicon_ndk_tag(self, *_):
        self.assertEqual(android_build.host_ndk_tag(), "darwin-arm64")

    @mock.patch.object(android_build.platform, "system", return_value="Darwin")
    @mock.patch.object(android_build.platform, "machine", return_value="x86_64")
    def test_intel_mac_ndk_tag(self, *_):
        self.assertEqual(android_build.host_ndk_tag(), "darwin-x86_64")

    @mock.patch.object(android_build.platform, "system", return_value="Windows")
    @mock.patch.object(android_build.platform, "machine", return_value="AMD64")
    def test_windows_ndk_tag(self, *_):
        self.assertEqual(android_build.host_ndk_tag(), "windows-x86_64")

    @mock.patch.object(android_build.platform, "system", return_value="Linux")
    @mock.patch.object(android_build.platform, "machine", return_value="aarch64")
    def test_unsupported_host_fails(self, *_):
        with self.assertRaises(android_build.BuildError):
            android_build.host_ndk_tag()

    @mock.patch.object(android_build.os, "name", "nt")
    def test_windows_executable_suffix(self):
        self.assertEqual(android_build.executable_name("adb"), "adb.exe")


class ToolchainDiscoveryTests(unittest.TestCase):
    def test_find_sdk_from_android_home(self):
        with tempfile.TemporaryDirectory() as temp:
            sdk = Path(temp) / "sdk"
            sdk.mkdir()
            with mock.patch.dict(os.environ, {"ANDROID_HOME": str(sdk)}, clear=True):
                self.assertEqual(android_build.find_sdk(), sdk.resolve())

    def test_find_sdk_missing_fails(self):
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
            android_build.Path, "home", return_value=Path("/path/that/does/not/exist")
        ):
            with self.assertRaises(android_build.BuildError):
                android_build.find_sdk()

    def test_find_adb_from_sdk(self):
        with tempfile.TemporaryDirectory() as temp:
            sdk = Path(temp)
            adb = sdk / "platform-tools" / android_build.executable_name("adb")
            adb.parent.mkdir()
            adb.write_text("", encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(
                android_build.shutil, "which", return_value=None
            ):
                self.assertEqual(android_build.find_adb(sdk), str(adb))

    def test_find_ndk_reads_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            sdk = Path(temp)
            ndk = sdk / "ndk" / "99.1.2"
            ndk.mkdir(parents=True)
            (ndk / "source.properties").write_text(
                f"Pkg.Desc = Android NDK\nPkg.Revision = 99.1.2\n",
                encoding="utf-8",
            )
            with mock.patch.dict(os.environ, {}, clear=True):
                found, revision = android_build.find_ndk(sdk)
            self.assertEqual(found, ndk.resolve())
            self.assertEqual(revision, "99.1.2")

    def test_find_latest_android_platform_uses_stable_api_minor_and_extension(self):
        with tempfile.TemporaryDirectory() as temporary:
            sdk = Path(temporary)
            fixtures = (
                ("android-36-ext15", "36", "0", "15", "REL"),
                ("android-37.1-ext30", "37", "1", "30", "REL"),
                ("android-37.2-ext25", "37", "2", "25", "REL"),
                ("android-38", "38", "0", "0", "Baklava"),
            )
            for name, api, minor, extension, codename in fixtures:
                platform = sdk / "platforms" / name
                platform.mkdir(parents=True)
                (platform / "android.jar").write_text("", encoding="utf-8")
                (platform / "source.properties").write_text(
                    f"AndroidVersion.ApiLevel={api}\n"
                    f"AndroidVersion.Minor={minor}\n"
                    f"AndroidVersion.ExtensionLevel={extension}\n"
                    f"AndroidVersion.CodeName={codename}\n",
                    encoding="utf-8",
                )
            api, minor, extension, selected = android_build.find_latest_android_platform(sdk)
            self.assertEqual((api, minor, extension), (37, 2, 25))
            self.assertEqual(selected.name, "android-37.2-ext25")

    def test_find_latest_android_platform_parses_combined_api_and_minor_property(self):
        with tempfile.TemporaryDirectory() as temporary:
            sdk = Path(temporary)
            platform = sdk / "platforms" / "android-36.1"
            platform.mkdir(parents=True)
            (platform / "android.jar").write_text("", encoding="utf-8")
            (platform / "source.properties").write_text(
                "AndroidVersion.ApiLevel=36.1\n"
                "AndroidVersion.ExtensionLevel=0\n"
                "AndroidVersion.CodeName=REL\n",
                encoding="utf-8",
            )
            api, minor, extension, selected = android_build.find_latest_android_platform(sdk)
            self.assertEqual((api, minor, extension), (36, 1, 0))
            self.assertEqual(selected.name, "android-36.1")

    def test_find_ndk_prefers_newest_stable_sdk_ndk_over_stale_environment(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sdk = root / "sdk"
            configured = root / "runner-ndk"
            installed_latest = sdk / "ndk" / "30.0.16248370"
            preview = sdk / "ndk" / "31.0.16996043-beta1"
            for ndk, revision in (
                (configured, "27.3.13750724"),
                (installed_latest, "30.0.16248370"),
                (preview, "31.0.16996043-beta1"),
            ):
                ndk.mkdir(parents=True)
                (ndk / "source.properties").write_text(
                    f"Pkg.Revision = {revision}\n", encoding="utf-8"
                )
            with mock.patch.dict(
                os.environ, {"ANDROID_NDK_ROOT": str(configured)}, clear=True
            ):
                found, revision = android_build.find_ndk(sdk)
            self.assertEqual(found, installed_latest.resolve())
            self.assertEqual(revision, "30.0.16248370")

    def test_find_ndk_accepts_explicit_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            ndk = Path(temp) / "ndk-custom"
            ndk.mkdir()
            (ndk / "source.properties").write_text("Pkg.Revision = 30.1.0\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"ANDROID_NDK_ROOT": str(ndk)}, clear=True):
                found, revision = android_build.find_ndk(Path(temp))
            self.assertEqual(found, ndk.resolve())
            self.assertEqual(revision, "30.1.0")

    def test_find_ndk_rejects_missing_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            ndk = Path(temp) / "ndk"
            ndk.mkdir()
            (ndk / "source.properties").write_text("Pkg.Desc = NDK\n", encoding="utf-8")
            with mock.patch.dict(os.environ, {"ANDROID_NDK_ROOT": str(ndk)}, clear=True):
                with self.assertRaises(android_build.BuildError):
                    android_build.find_ndk(Path(temp))

    def test_find_java_home_accepts_current_jdk_from_17_onward(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            bindir = home / "bin"
            bindir.mkdir()
            (bindir / "java").write_text("", encoding="utf-8")
            (bindir / "javac").write_text("", encoding="utf-8")
            completed = [
                subprocess.CompletedProcess([], 0, 'openjdk version "21.0.1"\n', ""),
                subprocess.CompletedProcess([], 0, "javac 21.0.1\n", ""),
            ]
            with mock.patch.dict(os.environ, {"ANDROID_JAVA_HOME": str(home)}, clear=True), mock.patch.object(
                android_build.subprocess, "run", side_effect=completed
            ):
                self.assertEqual(android_build.find_java_home(), (home.resolve(), 21))



class ProjectBuildLayoutTests(unittest.TestCase):
    def test_prepare_context_uses_selected_android_build_layout(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "Ciao-GUI"
            root.mkdir()
            (root / "Cargo.toml").write_text("", encoding="utf-8")
            (root / "Cargo.lock").write_text("", encoding="utf-8")
            directories = [
                "custom-host/android/cargo/debug",
                "custom-host/android/cargo/release",
                "custom-host/android/logs/debug",
                "custom-host/android/logs/release",
                "custom-host/android/cache/gradle/user-home",
                "custom-host/android/gradle/build",
                "custom-host/android/cache/gradle/project-cache",
                "custom-host/android/artifacts/jniLibs",
                "custom-host/android/artifacts/apk",
                "custom-host/android/cache/signing",
            ]
            project = {
                "schema_version": 2,
                "execution": {
                    "build_layout": [{
                        "host": "host.kubuntu",
                        "target": "target.native-android",
                        "directories": directories,
                    }]
                },
            }
            cargo_target = root / "build/custom-host/android/cargo"
            cargo_target.mkdir(parents=True)
            gradle_root = root / "build/custom-host/android/cache/tools/gradle"
            gradle_bin = gradle_root / "gradle-99.0.0" / "bin"
            gradle_bin.mkdir(parents=True)
            (gradle_bin / "gradle").write_text("", encoding="utf-8")
            args = mock.Mock(
                profile="Debug", serial="emulator-5554",
                ui_testing=False, dry_run=True,
            )
            with (
                mock.patch.object(android_build, "ROOT", root),
                mock.patch.object(android_build, "GRADLE_INSTALL_DIRECTORY", str(gradle_root)),
                mock.patch.object(android_build, "find_sdk", return_value=root / "sdk"),
                mock.patch.object(android_build, "find_ndk", return_value=(root / "ndk", "30.1.0")),
                mock.patch.object(android_build, "find_java_home", return_value=(root / "jdk", 21)),
                mock.patch.object(android_build, "find_adb", return_value="adb"),
                mock.patch.object(android_build, "host_ndk_tag", return_value="linux-x86_64"),
                mock.patch.object(android_build, "find_latest_gradle", return_value=("99.0.0", gradle_bin / "gradle")),
                mock.patch.object(android_build, "find_latest_android_platform", return_value=(37, 2, 25, root / "sdk/platforms/android-37.2-ext25")),
                mock.patch.object(android_build.platform, "system", return_value="Linux"),
            ):
                context = android_build.prepare_context(args, project)
            self.assertEqual(context.cargo_target, cargo_target)
            self.assertEqual(context.log_dir, root / "build/custom-host/android/logs/debug")
            self.assertEqual(context.gradle_user_home, root / "build/custom-host/android/cache/gradle/user-home")
            self.assertEqual(context.gradle_build_dir, root / "build/custom-host/android/gradle/build")
            self.assertEqual(context.gradle_project_cache, root / "build/custom-host/android/cache/gradle/project-cache")
            self.assertEqual(context.env["CIAO_GUI_ANDROID_COMPILE_SDK"], "37")
            self.assertEqual(context.env["CIAO_GUI_ANDROID_COMPILE_SDK_MINOR"], "2")
            self.assertEqual(context.env["CIAO_GUI_ANDROID_COMPILE_SDK_EXTENSION"], "25")
            self.assertEqual(context.jni_libs_dir, root / "build/custom-host/android/artifacts/jniLibs")
            self.assertEqual(context.apk_dir, root / "build/custom-host/android/artifacts/apk")
            self.assertEqual(context.signing_dir, root / "build/custom-host/android/cache/signing")


class BuildPreparationTests(unittest.TestCase):
    def make_context(self, root: Path) -> android_build.BuildContext:
        ndk = root / "ndk"
        toolchain = ndk / "toolchains" / "llvm" / "prebuilt" / "linux-x86_64" / "bin"
        toolchain.mkdir(parents=True)
        linker = toolchain / "x86_64-linux-android26-clang"
        linker.write_text("", encoding="utf-8")
        (toolchain / "llvm-ar").write_text("", encoding="utf-8")
        return android_build.BuildContext(
            profile="Debug",
            serial="emulator-5554",
            ui_testing=False,
            sdk=root / "sdk",
            ndk=ndk,
            java_home=root / "jdk",
            gradle=root / "gradle",
            adb="adb",
            rust_target="x86_64-linux-android",
            android_abi="x86_64",
            ndk_host_tag="linux-x86_64",
            build_root=root / "build",
            cargo_target=root / "build" / "android" / "cargo",
            log_dir=root / "build" / "android" / "logs" / "debug",
            gradle_user_home=root / "build" / "android" / "cache" / "gradle" / "user-home",
            gradle_build_dir=root / "build" / "android" / "gradle" / "build",
            gradle_project_cache=root / "build" / "android" / "cache" / "gradle" / "project-cache",
            jni_libs_dir=root / "build" / "android" / "artifacts" / "jniLibs",
            apk_dir=root / "build" / "android" / "artifacts" / "apk",
            signing_dir=root / "build" / "android" / "cache" / "signing",
            env={"PATH": os.environ.get("PATH", "")},
        )

    def test_copy_runtime_cxx_library_packages_matching_ndk_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            context = self.make_context(root)
            runtime = (
                context.ndk / "toolchains" / "llvm" / "prebuilt"
                / context.ndk_host_tag / "sysroot" / "usr" / "lib"
                / context.rust_target / "libc++_shared.so"
            )
            runtime.parent.mkdir(parents=True)
            runtime.write_bytes(b"ndk-libcxx-runtime")
            destination = android_build.copy_runtime_cxx_library(
                context, context.jni_libs_dir
            )
            self.assertEqual(
                destination,
                context.jni_libs_dir / "x86_64" / "libc++_shared.so",
            )
            self.assertEqual(destination.read_bytes(), b"ndk-libcxx-runtime")

    def test_copy_runtime_cxx_library_fails_when_ndk_runtime_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            context = self.make_context(root)
            with self.assertRaisesRegex(
                android_build.BuildError, "libc\+\+_shared.so"
            ):
                android_build.copy_runtime_cxx_library(
                    context, context.jni_libs_dir
                )

    def test_prepare_linker_sets_cargo_environment(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            linker = android_build.prepare_linker(context)
            self.assertEqual(context.env["CARGO_TARGET_X86_64_LINUX_ANDROID_LINKER"], str(linker / "x86_64-linux-android26-clang"))
            self.assertEqual(context.env["CC"], context.env["CARGO_TARGET_X86_64_LINUX_ANDROID_LINKER"])
            self.assertIn(str(linker), context.env["PATH"])

    def test_verify_cxx_runtime_dependency_requires_dt_needed(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            toolchain = (
                context.ndk / "toolchains" / "llvm" / "prebuilt"
                / context.ndk_host_tag / "bin"
            )
            (toolchain / "llvm-readelf").write_text("", encoding="utf-8")
            library = Path(temp) / "libciao_gui_native.so"
            library.write_bytes(b"native")
            output = subprocess.CompletedProcess(
                [], 0, "0x00000001 (NEEDED) Shared library: [libc++_shared.so]", ""
            )
            with mock.patch.object(
                android_build, "run_command", return_value=output
            ) as run:
                android_build.verify_cxx_runtime_dependency(context, library)
            self.assertEqual(run.call_args.args[0][1:], ["-d", str(library)])

    def test_verify_cxx_runtime_dependency_rejects_missing_dt_needed(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            toolchain = (
                context.ndk / "toolchains" / "llvm" / "prebuilt"
                / context.ndk_host_tag / "bin"
            )
            (toolchain / "llvm-readelf").write_text("", encoding="utf-8")
            library = Path(temp) / "libciao_gui_native.so"
            library.write_bytes(b"native")
            output = subprocess.CompletedProcess([], 0, "Dynamic section:", "")
            with mock.patch.object(
                android_build, "run_command", return_value=output
            ):
                with self.assertRaisesRegex(
                    android_build.BuildError, "DT_NEEDED"
                ):
                    android_build.verify_cxx_runtime_dependency(context, library)

    def test_verify_rust_target_present(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            args = mock.Mock(dry_run=False)
            result = subprocess.CompletedProcess([], 0, "x86_64-linux-android\n", "")
            with mock.patch.object(android_build.shutil, "which", return_value="/usr/bin/rustup"), mock.patch.object(
                android_build, "run_command", return_value=result
            ):
                android_build.verify_rust_target(context, args)

    def test_verify_rust_target_missing_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            args = mock.Mock(dry_run=False)
            result = subprocess.CompletedProcess([], 0, "aarch64-linux-android\n", "")
            with mock.patch.object(android_build.shutil, "which", return_value="/usr/bin/rustup"), mock.patch.object(
                android_build, "run_command", return_value=result
            ):
                with self.assertRaises(android_build.BuildError):
                    android_build.verify_rust_target(context, args)

    def test_release_signing_dry_run_does_not_create_keystore(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            context.profile = "Release"
            context.build_root = Path(temp) / "build"
            args = mock.Mock(dry_run=True)
            with mock.patch.object(android_build.Path, "home", return_value=Path(temp) / "home"), mock.patch.object(
                android_build.shutil, "which", return_value="/usr/bin/keytool"
            ):
                android_build.prepare_signing(context, args)
            self.assertFalse(context.signing_dir.exists())

    def test_debug_profile_does_not_prepare_signing(self):
        with tempfile.TemporaryDirectory() as temp:
            context = self.make_context(Path(temp))
            args = mock.Mock(dry_run=False)
            android_build.prepare_signing(context, args)
            self.assertNotIn("CARGO_APK_RELEASE_KEYSTORE", context.env)


if __name__ == "__main__":
    unittest.main(verbosity=2)
