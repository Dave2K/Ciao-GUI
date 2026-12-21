# Testing — Web

**Host:** Kubuntu, Windows o macOS. **Target:** frontend Leptos/WebAssembly; backend locale Google Drive verificato separatamente.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Test backend Web | `python3 scripts/test/test-suite.py --step web-tests` | Test Rust di `ciao-gui-web-server` |
| Check WebAssembly | `python3 scripts/test/test-suite.py --step wasm` | Compilazione frontend per wasm32 |
| UI E2E Playwright | `python3 scripts/test/test-suite.py --step web-e2e` | Browser, navigazione, To Do, IndexedDB, import/export JSON |

Playwright UI E2E è verificato su Kubuntu/Linux. Il runner del passo singolo è stato adattato anche a Windows (`python scripts/test/test-suite.py --step web-e2e`), con directory `build/windows` e arresto dell'albero Trunk specifico per Windows; il PASS runtime Windows deve ancora essere raccolto. Il comando aggregato `--target web` include il browser E2E soltanto su Linux; l'integrazione nel gruppo `windows-desktop` e nella task VS Code resta da completare dopo il collaudo. Il supporto macOS resta da adattare. Su iOS va valutato separatamente il comportamento in Safari, senza considerarlo coperto dal test Playwright desktop.

Il test browser non usa credenziali reali e non certifica OAuth/Google Drive. Il backend locale va verificato separatamente su ciascun host.

## Baseline registrate

- **21/12/2026:** UI E2E Web Playwright superato su Kubuntu, 15 controlli PASS.
- Questo esito non certifica il comportamento Web su Windows, macOS o Safari iOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 23:11 — adattato il runner E2E Playwright al passo singolo Windows; runtime ancora da verificare.
