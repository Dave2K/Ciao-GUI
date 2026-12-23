"""Caricamento e validazione condivisi dei file params.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable


class ConfigError(ValueError):
    """Configurazione JSON assente, non valida o incompleta."""


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ConfigError(f"Chiave JSON duplicata: {key!r}.")
        result[key] = value
    return result


def resolve_params_path(script_dir: Path, path: str | Path | None = None) -> Path:
    """Risolve il JSON indicato oppure params.json accanto allo strumento."""
    candidate = Path(path).expanduser() if path is not None else script_dir / "params.json"
    if not candidate.is_absolute():
        candidate = Path.cwd() / candidate
    return candidate.resolve()


def load_params(
    script_dir: Path,
    path: str | Path | None = None,
    *,
    allowed_keys: Iterable[str] | None = None,
    required_keys: Iterable[str] = (),
) -> dict[str, Any]:
    """Carica un oggetto JSON e controlla chiavi ammesse e obbligatorie."""
    params_path = resolve_params_path(script_dir, path)
    if not params_path.is_file():
        raise ConfigError(
            f"File params.json non trovato: {params_path}. "
            "Creare il file accanto allo strumento oppure indicare -path."
        )
    try:
        with params_path.open("r", encoding="utf-8-sig") as stream:
            data = json.load(stream, object_pairs_hook=_unique_object)
    except ConfigError:
        raise
    except json.JSONDecodeError as error:
        raise ConfigError(
            f"JSON non valido in {params_path}, riga {error.lineno}, "
            f"colonna {error.colno}: {error.msg}."
        ) from error
    except (OSError, UnicodeError) as error:
        raise ConfigError(f"Impossibile leggere {params_path}: {error}") from error

    if not isinstance(data, dict):
        raise ConfigError(f"La radice di {params_path} deve essere un oggetto JSON.")

    if allowed_keys is not None:
        allowed = set(allowed_keys)
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise ConfigError(
                f"Chiavi non riconosciute in {params_path}: {', '.join(unknown)}."
            )

    missing = sorted(set(required_keys) - set(data))
    if missing:
        raise ConfigError(
            f"Parametri obbligatori mancanti in {params_path}: {', '.join(missing)}."
        )
    return data


def parse_params_path(argv: list[str] | None = None) -> str | None:
    """Analizza esclusivamente -path; ogni altro argomento viene rifiutato."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument(
        "-path",
        dest="params_path",
        metavar="FILE",
        help="percorso del file params.json (default: nella cartella dello strumento)",
    )
    return parser.parse_args(argv).params_path


def validate_choice(params: dict[str, Any], key: str, choices: Iterable[str]) -> str:
    """Valida una stringa appartenente a un insieme esplicito di valori."""
    value = params.get(key)
    allowed = tuple(choices)
    if not isinstance(value, str) or value not in allowed:
        raise ConfigError(
            f"Parametro {key!r} non valido: {value!r}. Valori ammessi: {', '.join(allowed)}."
        )
    return value


def validate_boolean(params: dict[str, Any], key: str) -> bool:
    """Valida un parametro booleano senza conversioni permissive."""
    value = params.get(key)
    if not isinstance(value, bool):
        raise ConfigError(f"Il parametro {key!r} deve essere true oppure false.")
    return value


def validate_number(
    params: dict[str, Any],
    key: str,
    *,
    minimum: float | None = None,
    allow_zero: bool = False,
) -> float:
    """Valida un numero finito e i suoi limiti."""
    value = params.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"Il parametro {key!r} deve essere numerico.")
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise ConfigError(f"Il parametro {key!r} deve essere finito.")
    if minimum is not None and (number < minimum or (number == minimum and not allow_zero)):
        operator = "maggiore o uguale" if allow_zero else "maggiore"
        raise ConfigError(f"Il parametro {key!r} deve essere {operator} a {minimum:g}.")
    return number
