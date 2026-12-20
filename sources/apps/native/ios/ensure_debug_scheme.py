#!/usr/bin/env python3
"""Crea uno scheme Xcode condiviso con l'avvio Debug sotto LLDB."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def buildable_reference(target_id: str) -> ET.Element:
    """Descrive l'app Rust come prodotto eseguibile del progetto Xcode."""
    return ET.Element(
        "BuildableReference",
        {
            "BuildableIdentifier": "primary",
            "BlueprintIdentifier": target_id,
            "BuildableName": "Ciao-GUI.app",
            "BlueprintName": "Ciao-GUI",
            "ReferencedContainer": "container:Ciao-GUI.xcodeproj",
        },
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Uso: ensure_debug_scheme.py percorso/Ciao-GUI.xcodeproj")

    project_dir = Path(sys.argv[1])
    project_file = project_dir / "project.pbxproj"
    project_text = project_file.read_text(encoding="utf-8")
    target_match = re.search(
        r"(?m)^\s*([A-F0-9]{24}) /\* Ciao-GUI \*/ = \{\s*isa = PBXNativeTarget;",
        project_text,
    )
    if target_match is None:
        raise SystemExit(f"Target Xcode Ciao-GUI non trovato in {project_file}")
    target_id = target_match.group(1)

    scheme = ET.Element("Scheme", {"LastUpgradeVersion": "2660", "version": "1.7"})
    build_action = ET.SubElement(
        scheme,
        "BuildAction",
        {"parallelizeBuildables": "YES", "buildImplicitDependencies": "YES"},
    )
    entries = ET.SubElement(build_action, "BuildActionEntries")
    entry = ET.SubElement(
        entries,
        "BuildActionEntry",
        {
            "buildForTesting": "YES",
            "buildForRunning": "YES",
            "buildForProfiling": "YES",
            "buildForArchiving": "YES",
            "buildForAnalyzing": "YES",
        },
    )
    entry.append(buildable_reference(target_id))

    test_action = ET.SubElement(
        scheme,
        "TestAction",
        {
            "buildConfiguration": "Debug",
            "selectedDebuggerIdentifier": "Xcode.DebuggerFoundation.Debugger.LLDB",
            "selectedLauncherIdentifier": "Xcode.DebuggerFoundation.Launcher.LLDB",
            "shouldUseLaunchSchemeArgsEnv": "YES",
        },
    )
    ET.SubElement(test_action, "Testables")
    macro_expansion = ET.SubElement(test_action, "MacroExpansion")
    macro_expansion.append(buildable_reference(target_id))

    launch_action = ET.SubElement(
        scheme,
        "LaunchAction",
        {
            "buildConfiguration": "Debug",
            "selectedDebuggerIdentifier": "Xcode.DebuggerFoundation.Debugger.LLDB",
            "selectedLauncherIdentifier": "Xcode.DebuggerFoundation.Launcher.LLDB",
            "launchStyle": "0",
            "useCustomWorkingDirectory": "NO",
            "ignoresPersistentStateOnLaunch": "NO",
            "debugDocumentVersioning": "YES",
            "debugServiceExtension": "internal",
            "allowLocationSimulation": "YES",
        },
    )
    runnable = ET.SubElement(
        launch_action, "BuildableProductRunnable", {"runnableDebuggingMode": "0"}
    )
    runnable.append(buildable_reference(target_id))

    profile_action = ET.SubElement(
        scheme,
        "ProfileAction",
        {
            "buildConfiguration": "Release",
            "shouldUseLaunchSchemeArgsEnv": "YES",
            "savedToolIdentifier": "",
            "useCustomWorkingDirectory": "NO",
            "debugDocumentVersioning": "YES",
        },
    )
    profile_runnable = ET.SubElement(
        profile_action, "BuildableProductRunnable", {"runnableDebuggingMode": "0"}
    )
    profile_runnable.append(buildable_reference(target_id))
    ET.SubElement(scheme, "AnalyzeAction", {"buildConfiguration": "Debug"})
    ET.SubElement(
        scheme,
        "ArchiveAction",
        {"buildConfiguration": "Release", "revealArchiveInOrganizer": "YES"},
    )

    # La cartella xcshareddata rende lo scheme disponibile a Xcode e xcodebuild.
    scheme_dir = project_dir / "xcshareddata" / "xcschemes"
    scheme_dir.mkdir(parents=True, exist_ok=True)
    scheme_path = scheme_dir / "Ciao-GUI.xcscheme"
    ET.indent(scheme, space="  ")
    ET.ElementTree(scheme).write(scheme_path, encoding="UTF-8", xml_declaration=True)
    print(f"Scheme Debug condiviso pronto: {scheme_path}")


if __name__ == "__main__":
    main()
