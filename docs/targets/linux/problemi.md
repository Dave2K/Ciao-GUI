# Problemi Linux

## LIN-001 — Updater Linux ignora alcune operazioni dichiarate in project.json

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / aggiornamento ambiente.
- **Gravità/Priorità:** S2/P1.
- **Problema:** l'updater legge correttamente gli elenchi APT da `project.json`, ma alcuni comandi operativi dichiarati nel manifest non sono la fonte effettiva usata dal codice. `ensure_rustup()` non usa `executables.rust.update.command`; `update_rust()` ricostruisce il comando stable e i componenti invece di usare le dichiarazioni del modulo; `update_vscode_package()` ignora `vscode.install.commands` e `vscode.update.commands`; `update_playwright()` ignora `playwright.install_commands` e ricostruisce la sequenza localmente.
- **Distinzione importante:** gli elenchi APT `packages` sono già letti da `project.json`. La policy comune di aggiornamento stable tramite il package manager resta applicabile; non va introdotto un pin di versione inesistente né modificato il comportamento APT soltanto perché l'installazione usa apt.
- **Correzione applicata:** `ensure_rustup()` esegue `rust.update.command`; `update_rust()` usa `toolchain`, `update.command`, `items` e `targets` configurati, con la toolchain comune condivisa dai target Web/Android. `update_vscode_package()` ricava il pacchetto dai comandi APT configurati e seleziona l'intera sequenza `install.commands` o `update.commands`. `update_playwright()` esegue `install_commands` dal manifest invece di ricostruire la sequenza nel codice.
- **Distinzione preservata:** la lista APT `packages` era già letta da `project.json` e resta invariata; il comportamento latest-stable del package manager non viene trasformato in un pin di versione.
- **Verifica automatica:** test aggiornati per dimostrare l'esecuzione di comandi Rustup, Rust, VS Code e Playwright derivati da configurazione. Il job Linux Actions include aggiornamento e verifica runtime dell'ambiente; la CI completa è in attesa di esito sul nuovo SHA.
- **Stato residuo:** IN VERIFICA CI; non dichiarato risolto prima del PASS.
- **Cronologia:** 2026-12-29 — dispatch dell'updater e test aggiornati; in attesa di Actions.
