# Testing — Web

**Host:** Kubuntu, Windows o macOS. **Target:** frontend Leptos/WebAssembly; backend locale Google Drive verificato separatamente.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Test backend Web | `python3 scripts/test/test-suite.py --step web-tests` | Test Rust di `ciao-gui-web-server` |
| Check WebAssembly | `python3 scripts/test/test-suite.py --step wasm` | Compilazione frontend per wasm32 |
| UI E2E Playwright | `python3 scripts/test/test-suite.py --step web-e2e` | Browser, navigazione, To Do, IndexedDB, import/export JSON |

Playwright è attualmente supportato solo su Kubuntu/Linux e richiede l'ambiente predisposto dallo script di aggiornamento. Il comando aggregato `--target web` lo include soltanto su Linux. Su Windows e macOS il target Web esegue test backend e check WASM.

Il test E2E browser non usa credenziali reali e non certifica OAuth/Google Drive. Il backend locale va verificato separatamente su ciascun host.

## Stato noto

- 2026-12-21: UI E2E Web Playwright verificato su Kubuntu, 15 controlli PASS.
- Questo esito non certifica il comportamento Web su Windows o macOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — estratti comandi e stato Web dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

I criteri di stato e il formato delle evidenze sono in [Testing comune](../../comuni/testing.md). Problemi specifici sono in [problemi.md](problemi.md).
