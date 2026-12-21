# Testing — Web

**Host:** Kubuntu, Windows o macOS. **Target:** frontend Leptos/WebAssembly; backend locale Google Drive verificato separatamente.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Test backend Web | `python3 scripts/test/test-suite.py --step web-tests` | Test Rust di `ciao-gui-web-server` |
| Check WebAssembly | `python3 scripts/test/test-suite.py --step wasm` | Compilazione frontend per wasm32 |
| UI E2E Playwright | `python3 scripts/test/test-suite.py --step web-e2e` | Browser, navigazione, To Do, IndexedDB, import/export JSON |

Playwright UI E2E è documentato e verificato su Kubuntu/Linux; il comando aggregato `--target web` lo include soltanto su Linux. Su Windows e macOS vengono eseguiti test backend e check WASM.

Il test browser non usa credenziali reali e non certifica OAuth/Google Drive. Il backend locale va verificato separatamente su ciascun host.

## Baseline registrate

- **21/12/2026:** UI E2E Web Playwright superato su Kubuntu, 15 controlli PASS.
- Questo esito non certifica il comportamento Web su Windows o macOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14.
- **Ultimo aggiornamento:** 2026-12-21 17:29 — baseline Web registrata per il solo host Kubuntu.
