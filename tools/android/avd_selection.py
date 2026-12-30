"""Scelta esplicita degli AVD installati e già collegati ad ADB."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "common"))
from interaction import InteractionError, choose_value, interactive_mode  # noqa: E402


class AvdSelectionError(RuntimeError):
    """Errore nella scoperta o nella selezione di un AVD."""


def resolve_emulator_path() -> str:
    """Individua l'eseguibile Emulator tramite SDK o variabile tecnica EMULATOR."""
    executable = "emulator.exe" if os.name == "nt" else "emulator"
    configured = os.environ.get("EMULATOR", "").strip()
    if configured:
        candidate = Path(configured).expanduser()
        if candidate.is_file():
            return str(candidate)
        located = shutil.which(configured)
        if located:
            return located
    sdk_candidates: list[Path] = []
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        value = os.environ.get(key, "").strip()
        if value:
            sdk_candidates.append(Path(value).expanduser() / "emulator" / executable)
    home = Path.home()
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "").strip()
        if local:
            sdk_candidates.append(Path(local) / "Android" / "Sdk" / "emulator" / executable)
    elif sys.platform == "darwin":
        sdk_candidates.append(home / "Library" / "Android" / "sdk" / "emulator" / executable)
    sdk_candidates.append(home / "Android" / "Sdk" / "emulator" / executable)
    for candidate in sdk_candidates:
        if candidate.is_file():
            return str(candidate)
    located = shutil.which("emulator")
    if located:
        return located
    raise AvdSelectionError(
        "Android Emulator non trovato. Impostare ANDROID_HOME/ANDROID_SDK_ROOT "
        "oppure rendere emulator disponibile nel PATH."
    )


def list_available_avds(emulator: str) -> list[str]:
    """Restituisce tutti i profili AVD installati, nell'ordine dell'SDK."""
    try:
        result = subprocess.run(
            [emulator, "-list-avds"], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, check=False,
        )
    except OSError as error:
        raise AvdSelectionError(f"Impossibile ottenere l'elenco AVD: {error}") from error
    if result.returncode != 0:
        raise AvdSelectionError(
            f"emulator -list-avds non riuscito (exit {result.returncode}): {result.stdout.strip()}"
        )
    return list(dict.fromkeys(line.strip() for line in result.stdout.splitlines() if line.strip()))


def choose_avd(
    emulator: str,
    *,
    selected: str | None = None,
    adb: str | None = None,
    interactive: bool | None = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], object] = print,
) -> str:
    """Seleziona un AVD: riusa l'unico attivo, altrimenti sceglie tra attivi o installati."""
    available = list_available_avds(emulator)
    if not available:
        raise AvdSelectionError(
            "Nessun AVD installato. Esecuzione interrotta; nessun AVD viene creato automaticamente."
        )
    if selected is not None:
        if selected not in available:
            raise AvdSelectionError(
                f"AVD richiesto {selected!r} non installato. Disponibili: {', '.join(available)}."
            )
        return selected

    active = running_avds(adb or os.environ.get("ADB", "adb"), emulator)
    if len(active) == 1:
        name, serial = next(iter(active.items()))
        output_fn(f"Un solo AVD già avviato: {name} ({serial}); selezione automatica.")
        return name

    if len(active) > 1:
        choices = list(active)
        prompt = "Più AVD sono già avviati: scegliere quello da utilizzare."
    else:
        choices = available
        if len(choices) == 1:
            output_fn(f"Un solo AVD installato e nessuno avviato: verrà avviato {choices[0]}.")
            return choices[0]
        prompt = "Nessun AVD è avviato. Scegliere quale AVD installato avviare."

    try:
        return choose_value(
            prompt,
            choices,
            interactive=interactive_mode(interactive),
            input_fn=input_fn,
            output_fn=output_fn,
        )
    except InteractionError as error:
        raise AvdSelectionError(str(error)) from error


def running_avds(adb: str, emulator: str) -> dict[str, str]:
    """Mappa i nomi degli AVD installati ai seriali ADB attualmente pronti."""
    available = set(list_available_avds(emulator))
    try:
        devices = subprocess.run(
            [adb, "devices"], text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, check=False,
        )
    except OSError as error:
        raise AvdSelectionError(f"Impossibile interrogare ADB: {error}") from error
    if devices.returncode != 0:
        raise AvdSelectionError(
            f"adb devices non riuscito (exit {devices.returncode}): {devices.stdout.strip()}"
        )
    result: dict[str, str] = {}
    for line in devices.stdout.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 2 or not fields[0].startswith("emulator-") or fields[1] != "device":
            continue
        serial = fields[0]
        try:
            named = subprocess.run(
                [adb, "-s", serial, "emu", "avd", "name"],
                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
            )
        except OSError:
            continue
        name = named.stdout.splitlines()[0].strip() if named.stdout.splitlines() else ""
        if named.returncode == 0 and name in available:
            result[name] = serial
    return result


def choose_running_avd(
    adb: str,
    emulator: str,
    *,
    requested_serial: str | None = None,
    requested_avd_name: str | None = None,
    interactive: bool | None = None,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], object] = print,
) -> str:
    """Seleziona un AVD già collegato; non accetta dispositivi fisici."""
    running = running_avds(adb, emulator)
    if requested_serial and requested_avd_name:
        raise AvdSelectionError("Specificare il seriale oppure il nome AVD, non entrambi.")
    if requested_serial:
        for serial in running.values():
            if serial == requested_serial:
                return serial
        raise AvdSelectionError(
            f"Il seriale {requested_serial!r} non corrisponde a un AVD installato e pronto. "
            f"AVD collegati: {', '.join(running) or 'nessuno'}."
        )
    if requested_avd_name:
        if requested_avd_name not in running:
            raise AvdSelectionError(
                f"L'AVD {requested_avd_name!r} non risulta installato e pronto su ADB. "
                f"AVD collegati: {', '.join(running) or 'nessuno'}."
            )
        return running[requested_avd_name]
    if not running:
        raise AvdSelectionError(
            "Nessun AVD è attualmente avviato. Il chiamante deve selezionare un profilo "
            "installato e avviarlo tramite il lifecycle."
        )
    if len(running) == 1:
        name, serial = next(iter(running.items()))
        output_fn(f"Un solo AVD già avviato: {name} ({serial}); selezione automatica.")
        return serial
    try:
        selected = choose_value(
            "Più AVD sono già avviati: scegliere quello su cui eseguire il test.",
            list(running),
            interactive=interactive_mode(interactive),
            input_fn=input_fn,
            output_fn=output_fn,
        )
    except InteractionError as error:
        raise AvdSelectionError(str(error)) from error
    return running[selected]


def avd_name_for_serial(adb: str, emulator: str, serial: str) -> str:
    """Verifica che il seriale appartenga a un AVD installato e già avviato."""
    for name, active_serial in running_avds(adb, emulator).items():
        if active_serial == serial:
            return name
    raise AvdSelectionError(
        f"Il seriale {serial!r} non identifica un AVD installato e pronto su ADB."
    )
