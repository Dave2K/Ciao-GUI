#!/usr/bin/env python3
"""Crea un rapporto locale per un errore incontrato durante il test manuale di Ciao-GUI.

Non invia dati in rete, non legge credenziali e non modifica sorgenti o archivi
dell'applicazione. Il rapporto resta sotto build/<host>/test-reports/.
"""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
HOST = {"Linux": "linux", "Darwin": "macos", "Windows": "windows"}.get(
    platform.system(), platform.system().lower()
)


def ask(label: str) -> str:
    try:
        return input(f"{label}: ").strip()
    except EOFError:
        return ""


def command_output(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, timeout=5, check=False,
        )
        return result.stdout.strip() if result.returncode == 0 else "non disponibile"
    except (OSError, subprocess.TimeoutExpired):
        return "non disponibile"


def latest_suite_report() -> dict[str, Any] | None:
    report_dir = ROOT / "build" / HOST / "test-reports"
    candidates = sorted(report_dir.glob("test-suite-*.json"), key=lambda p: p.stat().st_mtime)
    if not candidates:
        return None
    try:
        return json.loads(candidates[-1].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def main() -> int:
    print("Raccolta segnalazione Ciao-GUI")
    print("Non inserire password, token, Client Secret o dati personali.\n")
    component = ask("Piattaforma/componente (Native, Web, Android; versione/ambiente se nota)")
    area = ask("Schermata o funzione")
    steps = ask("Passaggi eseguiti per riprodurre il problema")
    expected = ask("Comportamento atteso")
    actual = ask("Comportamento osservato / messaggio di errore")
    frequency = ask("Frequenza (sempre, intermittente, una volta)")
    extra = ask("Altre informazioni non sensibili")

    report_dir = ROOT / "build" / HOST / "test-reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().astimezone()
    output = report_dir / f"incident-{timestamp:%Y%m%d-%H%M%S}.md"

    suite = latest_suite_report()
    suite_summary = "Nessun report suite precedente trovato."
    if suite:
        summary = suite.get("summary", {})
        suite_summary = (
            f"Step: {suite.get('step', 'n/d')} — "
            + ", ".join(f"{key}={value}" for key, value in summary.items())
            + f" — timestamp UTC: {suite.get('timestamp_utc', 'n/d')}"
        )

    lines = [
        "# Segnalazione errore Ciao-GUI",
        "",
        f"- Data: {timestamp.isoformat(timespec='seconds')}",
        f"- Host rilevato: {HOST}",
        f"- Sistema: {platform.platform()}",
        f"- Python: {platform.python_version()}",
        f"- Rust: {command_output(['rustc', '--version'])}",
        f"- Cargo: {command_output(['cargo', '--version'])}",
        f"- Commit locale (se disponibile): {command_output(['git', 'rev-parse', '--short', 'HEAD'])}",
        f"- Ultimo report suite: {suite_summary}",
        "",
        "## Segnalazione",
        f"- Piattaforma/componente: {component or 'non indicato'}",
        f"- Schermata/funzione: {area or 'non indicata'}",
        f"- Frequenza: {frequency or 'non indicata'}",
        "",
        "### Passaggi per riprodurre",
        steps or "Non indicati.",
        "",
        "### Comportamento atteso",
        expected or "Non indicato.",
        "",
        "### Comportamento osservato",
        actual or "Non indicato.",
        "",
        "### Altre informazioni",
        extra or "Nessuna.",
        "",
        "## Nota",
        "Rapporto generato localmente. Nessun log grezzo, archivio, credenziale o dato applicativo è stato copiato.",
        "Prima di condividere il file, controllare che il testo inserito non contenga dati riservati.",
        "",
    ]
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nRapporto creato: {output.relative_to(ROOT).as_posix()}")
    print("Condividi questo file nella conversazione per avviare diagnosi e test di regressione.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
