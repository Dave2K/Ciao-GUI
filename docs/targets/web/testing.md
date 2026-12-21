# Testing — Web

**Host:** Kubuntu, Windows o macOS. **Target:** frontend Leptos/WebAssembly; backend locale Google Drive verificato separatamente.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Test backend Web | `python3 scripts/test/test-suite.py --step web-tests` | Test Rust di `ciao-gui-web-server` |
| Check WebAssembly | `python3 scripts/test/test-suite.py --step wasm` | Compilazione frontend per wasm32 |
| UI E2E Playwright | `python3 scripts/test/test-suite.py --step web-e2e` | Browser, navigazione, To Do, IndexedDB, import/export JSON |

Playwright UI E2E è verificato su Kubuntu/Linux e su Windows. **Windows: PASS runtime** il 2026-12-21 sul commit `955ca07`, comando `python scripts/test/test-suite.py --step web-e2e`: 15 controlli PASS, durata 151,313 s, exit code 0. Report suite: `build/windows/test-reports/test-suite-web-e2e.json`; report specifico: `build/windows/test-reports/web-e2e-latest.json`; log Trunk: `build/windows/test-reports/web-e2e-trunk.log`. Il runner Windows usa `build/windows`, individua l'interprete Playwright del target e arresta l'albero dei processi Trunk tramite `taskkill`.

L'E2E Web è incluso nella suite aggregata Windows `python scripts/test/test-suite.py --target windows-desktop` e nella task VS Code `Ciao-GUI: Test Windows desktop (suite completa)`, insieme all'E2E Native Slint. La verifica aggregata deve essere eseguita sul clone aggiornato; i PASS singoli già registrati non equivalgono a un PASS della suite completa. Il comando aggregato `--target web` include il browser E2E soltanto su Linux. Il supporto macOS resta da adattare. Su iOS va valutato separatamente il comportamento in Safari, senza considerarlo coperto dal test Playwright desktop.

Il test browser non usa credenziali reali e non certifica OAuth/Google Drive. Il backend locale va verificato separatamente su ciascun host.

## Baseline registrate

- **21/12/2026:** UI E2E Web Playwright superato su Kubuntu, 15 controlli PASS.
- **21/12/2026:** UI E2E Web Playwright superato su Windows, 15 controlli PASS sul commit `955ca07`, 151,313 s, exit code 0. Lo step è ora parte della suite aggregata Windows `windows-desktop`; il relativo risultato aggregato resta da raccogliere.

Questi esiti non certificano il comportamento Web su macOS o Safari iOS e non verificano il backend locale Google Drive.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 — registrato il PASS runtime Playwright su Windows e documentata la sua inclusione nella suite aggregata Windows.
