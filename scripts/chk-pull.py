#!/usr/bin/env python3
"""Verifica il clone Ciao-GUI e sincronizza il branch richiesto in fast-forward."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

DEFAULT_BRANCH = "main"
EXPECTED_REPOSITORY = "Dave2K/Ciao-GUI"


class CheckPullError(RuntimeError):
    """Errore controllato durante la sincronizzazione Git."""


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if check and result.returncode:
        detail = result.stdout.strip()
        raise CheckPullError(detail or f"git {' '.join(args)} è terminato con codice {result.returncode}")
    return result


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sincronizza un branch remoto Ciao-GUI esclusivamente in fast-forward."
    )
    parser.add_argument("branch_positional", nargs="?", help="branch remoto da selezionare")
    parser.add_argument("-b", "--branch", dest="branch_option", help="branch remoto (forma compatibile)")
    args = parser.parse_args(argv)
    if args.branch_positional and args.branch_option:
        parser.error("specificare il branch una sola volta, come argomento posizionale oppure con --branch")
    args.branch = args.branch_option or args.branch_positional or DEFAULT_BRANCH
    return args


def clear_terminal() -> None:
    """Pulisce il terminale all'avvio, soltanto quando è interattivo."""
    if not sys.stdout.isatty():
        return
    try:
        subprocess.run(["clear"], check=False)
    except OSError:
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()


def pause_for_key_and_clear() -> None:
    """Su terminali interattivi attende un tasto e pulisce lo schermo."""
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        return
    try:
        import termios
        import tty

        descriptor = sys.stdin.fileno()
        terminal_settings = termios.tcgetattr(descriptor)
    except (ImportError, OSError, AttributeError):
        return

    print("\nPremi un tasto per continuare...", end="", flush=True)
    try:
        tty.setcbreak(descriptor)
        sys.stdin.read(1)
    finally:
        termios.tcsetattr(descriptor, termios.TCSADRAIN, terminal_settings)

    print()
    clear_terminal()


def run(branch: str, script_path: Path) -> int:
    script_dir = script_path.resolve().parent
    probe = git(script_dir, "rev-parse", "--show-toplevel", check=False)
    if probe.returncode:
        raise CheckPullError("La directory dello script non appartiene a un repository Git.")
    root = Path(probe.stdout.strip()).resolve()

    print("=========================================")
    print(" CIAO-GUI | CHECK-PULL")
    print("=========================================")
    print("\n=== CONTROLLO REPOSITORY ===")
    print(f"Root: {root}")

    remote = git(root, "remote", "get-url", "origin", check=False)
    if remote.returncode:
        raise CheckPullError("Remote 'origin' assente.")
    origin = remote.stdout.strip()
    accepted = {
        f"https://github.com/{EXPECTED_REPOSITORY}.git",
        f"https://github.com/{EXPECTED_REPOSITORY}",
        f"git@github.com:{EXPECTED_REPOSITORY}.git",
        f"ssh://git@github.com/{EXPECTED_REPOSITORY}.git",
    }
    if origin not in accepted:
        raise CheckPullError(f"Remote origin inatteso: {origin}")
    print(f"Remote origin: {origin}")

    print("\n=== BRANCH RICHIESTO ===")
    print(f"Branch: {branch}")
    valid = git(root, "check-ref-format", "--branch", branch, check=False)
    if valid.returncode:
        raise CheckPullError(f"Nome branch non valido: {branch}")

    print("\n=== CONTROLLO WORKING TREE ===")
    status = git(root, "status", "--porcelain=v1", "--untracked-files=all").stdout
    if status.strip():
        print(status, end="")
        raise CheckPullError("Working tree non pulita; nessun fetch o cambio branch eseguito.")
    print("Pulita")

    print("\n=== FETCH ===")
    git(root, "fetch", "origin")

    remote_ref = f"refs/remotes/origin/{branch}"
    if git(root, "show-ref", "--verify", "--quiet", remote_ref, check=False).returncode:
        raise CheckPullError(f"Branch origin/{branch} inesistente.")

    print("\n=== CAMBIO BRANCH ===")
    local_ref = f"refs/heads/{branch}"
    if git(root, "show-ref", "--verify", "--quiet", local_ref, check=False).returncode == 0:
        git(root, "switch", branch)
    else:
        git(root, "switch", "--track", "--create", branch, f"origin/{branch}")
    git(root, "branch", f"--set-upstream-to=origin/{branch}", branch)

    print("\n=== PULL FAST-FORWARD ===")
    git(root, "pull", "--ff-only", "origin", branch)

    print("\n=== VERIFICA RISULTATO ===")
    current = git(root, "branch", "--show-current").stdout.strip()
    if current != branch:
        raise CheckPullError(f"Branch corrente inatteso: {current}")
    local_head = git(root, "rev-parse", "HEAD").stdout.strip()
    remote_head = git(root, "rev-parse", remote_ref).stdout.strip()
    print(f"Branch:       {current}")
    print(f"HEAD locale:  {local_head}")
    print(f"HEAD remoto:  {remote_head}")
    if local_head != remote_head:
        raise CheckPullError(f"HEAD locale e origin/{branch} non coincidono.")
    status = git(root, "status", "--porcelain=v1", "--untracked-files=all").stdout
    if status.strip():
        print(status, end="")
        raise CheckPullError("Working tree non pulita dopo il pull.")

    print("\n=== ULTIMI COMMIT ===")
    print(git(root, "log", "-3", "--oneline", "--decorate").stdout, end="")
    print("\nCHECK-PULL COMPLETATO")
    pause_for_key_and_clear()
    return 0


def main(argv: list[str] | None = None) -> int:
    clear_terminal()
    args = parse_args(argv)
    try:
        return run(args.branch, Path(__file__))
    except CheckPullError as error:
        print(f"\nERRORE: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"\nERRORE: impossibile eseguire Git: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nOperazione interrotta dall'utente.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
