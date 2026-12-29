# Problemi Linux

## LIN-001 — Updater Linux ignora alcune operazioni dichiarate in project.json

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / aggiornamento ambiente.
- **Gravità/Priorità:** S2/P1.
- **Problema:** l'updater legge correttamente gli elenchi APT da `project.json`, ma alcuni comandi operativi dichiarati nel manifest non sono la fonte effettiva usata dal codice. `ensure_rustup()` non usa `executables.rust.update.command`; `update_rust()` ricostruisce il comando stable e i componenti invece di usare le dichiarazioni del modulo; `update_vscode_package()` ignora `vscode.install.commands` e `vscode.update.commands`; `update_playwright()` ignora `playwright.install_commands` e ricostruisce la sequenza localmente.
- **Distinzione importante:** gli elenchi APT `packages` sono già letti da `project.json`. La policy comune di aggiornamento stable tramite il package manager resta applicabile; non va introdotto un pin di versione inesistente né modificato il comportamento APT soltanto perché l'installazione usa apt.
- **Correzione applicata:** `ensure_rustup()` esegue `rust.update.command`; `update_rust()` usa `toolchain`, i comandi `update.command(s)` e gli elenchi `components`/`targets` configurati, con la toolchain comune condivisa dai target Web/Android. `update_vscode_package()` ricava il pacchetto dai comandi APT configurati e seleziona l'intera sequenza `install.commands` o `update.commands`. `update_playwright()` esegue `install_commands` dal manifest invece di ricostruire la sequenza nel codice.
- **Distinzione preservata:** la lista APT `packages` era già letta da `project.json` e resta invariata; il comportamento latest-stable del package manager non viene trasformato in un pin di versione.
- **Verifica automatica:** test aggiornati per dimostrare l'esecuzione di comandi Rustup, Rust, VS Code e Playwright derivati da configurazione. Il job Linux Actions include aggiornamento e verifica runtime dell'ambiente; la CI completa è in attesa di esito sul nuovo SHA.
- **Stato residuo:** IN VERIFICA CI; non dichiarato risolto prima del PASS.
- **Cronologia:** 2026-12-29 — dispatch dell'updater e test aggiornati; correzioni dei mock Rust/VS Code dopo il log CI.

## LIN-002 — Aggiornamento Playwright Linux non idempotente

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / Web browser E2E.
- **Gravità/Priorità:** S2/P1.
- **Problema:** `update_playwright()` eseguiva l'intero elenco `install_commands` ad ogni invocazione: ricreava il virtualenv e aggiornava pip/Playwright anche se l'ambiente era già conforme.
- **Correzione richiesta:** mantenere il virtualenv quando l'interprete soddisfa il minimo dichiarato; aggiornare i soli pacchetti mancanti/obsoleti e installare browser/deps soltanto quando le revisioni richieste non sono presenti, usando i comandi dichiarati nel manifest.
- **Verifica richiesta:** test unitari per ambiente già conforme, virtualenv mancante/non valido, pacchetto mancante/obsoleto e browser mancante; job Linux updater latest-stable e CI.
- **Cronologia:** 2026-12-29 — problema individuato nell'updater e non ancora corretto.

## LIN-002 — Aggiornamento Playwright Linux non idempotente

- **Creato:** 2026-12-29.
- **Ultimo aggiornamento:** 2026-12-29.
- **Stato:** IN VERIFICA CI.
- **Target:** Linux / Web browser E2E.
- **Gravità/Priorità:** S2/P1.
- **Problema:** `update_playwright()` eseguiva l'intero elenco `install_commands` ad ogni invocazione: ricreava il virtualenv e aggiornava pip/Playwright anche se l'ambiente era già conforme.
- **Correzione applicata:** l'updater riutilizza il virtualenv conforme; lo crea o ricrea soltanto quando manca o non rispetta il minimo Python. Interroga gli inventari pip, aggiorna soltanto i pacchetti mancanti/obsoleti tramite i comandi configurati e installa le dipendenze/browser soltanto quando le revisioni non sono conformi. Il comando venv configurato usa `--clear` soltanto nel ramo di ricreazione.
- **Verifica automatica:** test aggiunti per ambiente conforme, pacchetto obsoleto e virtualenv/browser mancanti; il job Linux updater latest-stable e la suite Python CI verificano il comportamento.
- **Stato residuo:** IN VERIFICA CI sul nuovo SHA. La prima CI ha evidenziato un numero di risposte mock insufficiente per il test Rust e un confronto errato del token `dpkg-query`; aggiornati mock e formato `-f=`.
- **Cronologia:** 2026-12-29 — correzione codice applicata; test specifici in preparazione prima della CI.
