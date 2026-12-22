# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Allineamento degli script

**Stato: APERTO — verifica runtime residua.** Le task VS Code mantengono gli stessi obiettivi condivisi. `scripts/setup/update-environment.sh` è stato aggiornato per allineare a Windows la diagnostica e la gestione dei componenti comuni (root repository/Git, prerequisiti APT, Python, Playwright e revisioni browser, Rust, Trunk ed estensioni VS Code), mantenendo la gestione specifica Linux di Android SDK/NDK e dei target Rust Android ARM64/x86_64. L'allineamento non è chiuso finché lo script aggiornato non supera la verifica sintattica e l'esecuzione completa su Kubuntu. Non confondere questa attività con l'allineamento della copertura UI E2E, tracciato separatamente in [Testing](testing.md).

Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-22.