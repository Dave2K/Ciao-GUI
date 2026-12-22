# Target macOS

**ID nuovi:** `MAC-###`  
**Host:** VM macOS. **Destinazioni:** Native macOS desktop, host di build iOS e Web.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)
- [Problemi](problemi.md)

## Allineamento degli script e delle task VS Code

**Stato: APERTO.** Allineare gli script macOS alla versione Windows, che costituisce il riferimento funzionale e organizzativo. L'attività comprende anche la revisione delle task VS Code del workspace macOS: verificarne copertura, comandi richiamati, dipendenze, etichette e coerenza con le task condivise, quindi allinearle agli obiettivi Windows mantenendo soltanto le differenze tecniche necessarie per macOS. Aggiornare contestualmente la documentazione delle procedure. Non confondere questa attività con l'allineamento della copertura UI E2E, tracciato separatamente in [Testing](testing.md).

Distinguere macOS desktop, iOS Simulator e iPhone reale.

**Ultimo aggiornamento:** 2026-12-22.