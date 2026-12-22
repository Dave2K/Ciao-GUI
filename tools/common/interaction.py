"""Primitive condivise per le richieste interattive degli script."""

from __future__ import annotations

import sys
from collections.abc import Callable, Mapping, Sequence
from typing import TextIO


class InteractionError(ValueError):
    """Configurazione incompleta in modalità non interattiva."""


def interactive_mode(
    requested: bool | None,
    *,
    stdin: TextIO | None = None,
) -> bool:
    """Risolve la modalità: override esplicito, altrimenti terminale interattivo."""
    if requested is not None:
        return requested
    stream = stdin if stdin is not None else sys.stdin
    return bool(stream.isatty())


def require_value(
    value: str | None,
    label: str,
    *,
    interactive: bool,
    input_fn: Callable[[str], str] = input,
) -> str:
    """Restituisce il valore fornito o lo richiede; non inventa un default."""
    if value is not None and value.strip():
        return value.strip()
    if not interactive:
        raise InteractionError(
            f"Parametro obbligatorio mancante: {label}. "
            "Fornirlo esplicitamente oppure avviare lo script in modalità interattiva."
        )
    while True:
        answer = input_fn(f"{label}: ").strip()
        if answer:
            return answer
        print("Il valore è obbligatorio.")


def choose_value(
    label: str,
    choices: Mapping[str, str] | Sequence[str],
    *,
    value: str | None = None,
    interactive: bool,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], object] = print,
) -> str:
    """Convalida una scelta fornita oppure la richiede senza preselezioni implicite."""
    labels = dict(choices) if isinstance(choices, Mapping) else {
        str(index): item for index, item in enumerate(choices, start=1)
    }
    allowed = list(labels.values())
    if value is not None:
        if value not in allowed:
            raise InteractionError(
                f"Valore non valido per {label}: {value!r}. "
                f"Valori ammessi: {', '.join(allowed)}."
            )
        return value
    if not interactive:
        raise InteractionError(
            f"Scelta obbligatoria mancante: {label}. "
            "Fornirla esplicitamente oppure avviare lo script in modalità interattiva."
        )
    output_fn(label)
    for key, description in labels.items():
        output_fn(f"  {key}) {description}")
    while True:
        answer = input_fn("Selezione: ").strip()
        selected = labels.get(answer)
        if selected is not None:
            return selected
        if answer in allowed:
            return answer
        output_fn(f"Scelta non valida. Inserire una delle opzioni: {', '.join(labels)}.")


def confirm_value(
    label: str,
    *,
    value: bool | None = None,
    interactive: bool,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], object] = print,
) -> bool:
    """Convalida una conferma fornita oppure la richiede esplicitamente."""
    if value is not None:
        return value
    if not interactive:
        raise InteractionError(
            f"Conferma obbligatoria mancante: {label}. "
            "Fornirla esplicitamente oppure avviare lo script in modalità interattiva."
        )
    while True:
        answer = input_fn(f"{label} [s/n]: ").strip().casefold()
        if answer in ("s", "si", "sì", "y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        output_fn("Rispondere s oppure n.")
