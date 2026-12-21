# Toolchain — Windows

## Prerequisiti

1. Git for Windows.
2. Visual Studio Build Tools o Visual Studio con workload **Desktop development with C++** e Windows SDK.
3. Rust tramite rustup con toolchain MSVC (normalmente `x86_64-pc-windows-msvc`).

Aprire un nuovo terminale PowerShell e verificare che siano disponibili `rustc`, `cargo`, `cl.exe` e `link.exe` da un ambiente configurato per MSVC.

```powershell
rustup update stable
rustup default stable
rustup component add rustfmt clippy
```

PowerShell 5.1 è sufficiente per gli script Windows del repository. Per predisporre i futuri test browser Web, l'ambiente include Python 3.11 o superiore, il pacchetto Python **Playwright** e il browser **Chromium**. La task VS Code **30 UPDATE - Verifica e aggiorna ambiente** installa/aggiorna Playwright e Chromium nel profilo dell'utente che avvia la procedura; il controllo ambiente verifica entrambi.

Questi prerequisiti non implicano che l'E2E Web sia già eseguibile su Windows: l'adattamento del test e della suite è un'attività separata, descritta in [Testing — Windows desktop](testing.md).

Non installare Android Studio/NDK o Xcode nella VM Windows: Android è previsto su Kubuntu e iOS su macOS.

Il target WebAssembly e Trunk sono descritti in [Web toolchain](../web/toolchain.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti Windows estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 — prerequisiti Playwright e Chromium integrati nella preparazione Windows.
