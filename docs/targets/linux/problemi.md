# Problemi Linux

## LIN-001 — Updater Linux ignora alcune operazioni dichiarate in project.json

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** DA SISTEMARE.
- **Target:** Linux / aggiornamento ambiente.
- **Gravità/Priorità:** S2/P1.
- **Problema:** l'updater legge correttamente gli elenchi APT da `project.json`, ma alcuni comandi operativi dichiarati nel manifest non sono la fonte effettiva usata dal codice. `ensure_rustup()` non usa `executables.rust.update.command`; `update_rust()` ricostruisce il comando stable e i componenti invece di usare le dichiarazioni del modulo; `update_vscode_package()` ignora `vscode.install.commands` e `vscode.update.commands`; `update_playwright()` ignora `playwright.install_commands` e ricostruisce la sequenza localmente.
- **Distinzione importante:** gli elenchi APT `packages` sono già letti da `project.json`. La policy comune di aggiornamento stable tramite il package manager resta applicabile; non va introdotto un pin di versione inesistente né modificato il comportamento APT soltanto perché l'installazione usa apt.
- **Correzione richiesta:** rendere effettive le dichiarazioni operative del manifest oppure eliminare dal manifest le copie di comandi che non sono fonte canonica. Usare i campi strutturati (comandi, componenti, package name, pacchetti e browser) senza ricostruire policy diverse nel codice. Coprire con manifest alternativi i casi in cui cambiano i comandi e i nomi.
- **Verifica richiesta:** test unitari che dimostrino l'uso delle dichiarazioni alternative per Rustup, VS Code e Playwright; test di selezione APT invariati; esecuzione updater runtime e `--check-only` nel job Linux GitHub Actions.
- **Cronologia:** 2026-12-29 — audit del codice e di `project.json` sul commit `cec1acffa799f4402c602726b912aa253f65fbf6`; nessuna correzione ancora applicata.
