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

PowerShell 5.1 è sufficiente per gli script Windows del repository. Non installare Android Studio/NDK o Xcode nella VM Windows: Android è previsto su Kubuntu e iOS su macOS.

Il target WebAssembly e Trunk sono descritti in [Web toolchain](../web/toolchain.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti Windows estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
