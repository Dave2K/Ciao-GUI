# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Allineamento degli script

**Stato: IMPLEMENTATO; verifica locale della nuova copertura Android in attesa.** `scripts/setup/update-environment.sh` è allineato funzionalmente al riferimento Windows per diagnostica iniziale/finale e gestione dei componenti comuni (root repository/Git, prerequisiti APT, Python, Playwright e revisioni browser, Rust, Trunk ed estensioni VS Code). Mantiene le differenze tecniche Linux per APT, virtualenv Playwright e gestione completa della toolchain Android (SDK, Platform-Tools, Emulator, System Image, Build-Tools, NDK, JDK 17, target Rust e Gradle). I nuovi controlli di versione e download selettivi sono stati integrati nel codice; la nuova versione deve ancora essere eseguita su Kubuntu per confermare il risultato. L'esecuzione completa su Kubuntu del 22/12/2026 ha terminato correttamente: controllo finale **34 OK, 1 avviso, 0 errori**. L'avviso residuo riguarda `geoclue.service` in stato `failed`, già presente nella diagnostica iniziale e non bloccante per la procedura. La verifica vale per Kubuntu; l'allineamento macOS resta separato. Non confondere questa attività con l'allineamento della copertura UI E2E, tracciato separatamente in [Testing](testing.md).

Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-22.
