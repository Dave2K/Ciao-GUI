# Testing — Web

**Host:** Kubuntu/Linux e Windows. **Target:** frontend Leptos/WebAssembly; backend locale Google Drive verificato separatamente.

## Step automatici

| Step | Comando | Copertura |
|---|---|---|
| Backend Web | `python3 scripts/test/test-suite.py --step web-tests` | Test Rust di `ciao-gui-web-server` |
| Check WebAssembly | `python3 scripts/test/test-suite.py --step wasm` | Compilazione frontend per `wasm32-unknown-unknown` |
| Browser E2E | `python3 scripts/test/test-suite.py --step web-e2e` | Avvio Trunk, Chromium headless, navigazione, To Do, IndexedDB e import/export JSON |

La CI Linux esegue tutti e tre gli step su un runner Ubuntu GitHub-hosted: installa Trunk, crea il virtualenv Playwright dichiarato in `project.json`, installa Chromium e lancia il browser E2E. Il PASS è riferito a Ubuntu e non certifica l'avvio del launcher interattivo in una sessione Kubuntu, Windows o macOS.

Su Linux la suite usa esclusivamente l'interprete nel percorso `execution.environment.platform.linux.targets.web.modules.python.playwright.virtualenv`. Se il virtualenv configurato non esiste, lo step è BLOCKED; non viene usato implicitamente il Python globale. Il test passa lo stesso `-c FILE` al processo figlio e risolve Cargo target, distribuzione E2E, log e report tramite `execution.build_layout`.

## Windows

Il runner Windows usa l'interprete Python configurato dall'ambiente e il layout `build/windows`. La precedente prova runtime Playwright su Windows (15 controlli PASS, commit `955ca07`) è una baseline storica, non certifica la versione corrente dei consumer.

## Limiti

- Il browser E2E non usa credenziali reali e non certifica OAuth o Google Drive.
- Il backend locale va verificato separatamente su ciascun host.
- Il supporto macOS resta da adattare; Safari iOS non è coperto dal test Playwright desktop.
- Non ripetere su Kubuntu test E2E già superati dalla CI sullo stesso commit con copertura equivalente; restano le verifiche del launcher e della sessione grafica specifica dell'host.

## Report

Il log Trunk E2E è scritto in `web/logs/e2e`; il report JSON e il log della suite sono nella directory `test-reports` dichiarata per l'host in `execution.build_layout`.

**Ultimo aggiornamento:** 2026-12-27 — documentata la copertura Web E2E GitHub-hosted e l'uso del virtualenv e dei percorsi configurati.
