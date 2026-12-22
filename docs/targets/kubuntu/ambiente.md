# Ambiente — Kubuntu

**Ruolo:** host Linux principale per Native desktop, Android e sviluppo/test Web. La VM Windows e la VM macOS sono host distinti per i rispettivi target.

La root del clone locale non va duplicata qui: è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Linux](build.md)
- [Testing Native Linux](testing.md)
- [Android](../android/README.md)
- [Web](../web/README.md)

## Verifica e aggiornamento ambiente

La task unica `30 UPDATE - Verifica e aggiorna ambiente` integra direttamente negli script di aggiornamento i controlli diagnostici iniziali e finali. I controlli iniziali segnalano lo stato prima delle correzioni; al termine la verifica finale determina l'esito della procedura. Non esistono script o task autonomi `check-environment`. La procedura installa i componenti mancanti, aggiorna quelli obsoleti e lascia invariati quelli già conformi. Su Linux include l'intera toolchain Android: JDK 17, SDK Command-line Tools, Platform-Tools/ADB, Emulator, SDK Platform 37.0 Beta, Build-Tools 37.0.0, NDK r30, System Image richiesta dal profilo AVD, target Rust ARM64/x86_64 e Gradle 9.3.1. Per i pacchetti SDK confronta l'inventario installato con le versioni disponibili prima di scaricare; run-androidOS.sh si limita a verificare Gradle e non installa strumenti. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali del sistema operativo restano separati.

**Baseline precedente alla nuova gestione completa Android (22/12/2026, 03:52 CET):** `bash scripts/setup/update-environment.sh` completato su Kubuntu. Il controllo finale ha riportato **34 OK, 1 avviso, 0 errori**. Python 3.14.8, Playwright Python 1.66.1 con tre revisioni/componenti browser, Rust stable 1.100.1, Trunk 0.22.2, le cinque estensioni VS Code raccomandate, Android CLI, SDK Platform 37.0, Build-Tools 37.0.0, NDK r30, JDK 17 e i target Rust Android ARM64/x86_64 risultano conformi. Le estensioni `openai.chatgpt` e `rust-lang.rust-analyzer` sono state aggiornate; le altre tre erano già aggiornate. L'unico avviso è `geoclue.service` in stato `failed`, presente anche nella verifica iniziale e non bloccante. La procedura è terminata senza errori. Questa esecuzione precede l'estensione della gestione Android descritta sopra e non ne verifica ancora il nuovo codice.

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.
