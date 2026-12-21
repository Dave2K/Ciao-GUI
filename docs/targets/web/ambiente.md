# Ambiente — Web

**Ruolo:** target Leptos/WebAssembly sviluppabile su Kubuntu, Windows e macOS. Il backend locale Google Drive ha requisiti e disponibilità distinti per host.

## Guide operative

- [Toolchain](toolchain.md)
- [Build e avvio](build.md)
- [Testing](testing.md)
- [Problemi](problemi.md)

## Regole

- Registrare host, browser, profilo, backend e scenario.
- Distinguere frontend WASM, backend locale e flusso OAuth/Drive.
- Playwright UI E2E è documentato e verificato su Kubuntu; non trasferire automaticamente l'esito agli altri host.
- Non esporre credenziali nel frontend o nei log.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).