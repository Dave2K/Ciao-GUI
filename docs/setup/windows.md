# Setup Windows

## Prerequisiti

- Windows 10/11 a 64 bit.
- Rust stable tramite rustup, con target MSVC host.
- Visual Studio Build Tools / Visual Studio con workload **Desktop development with C++**, MSVC toolset e Windows SDK compatibile.
- PowerShell 7.6 o successivo per gli script di preparazione documentati.
- VS Code con Rust Analyzer e Slint; CodeLLDB è raccomandato per il debug desktop.

Installare i componenti C++ usando il Visual Studio Installer e verificare che il prompt/ambiente MSVC sia disponibile. Non sostituire il toolchain MSVC con GNU senza una decisione tecnica e una build verificata.

## Verifica

```powershell
rustc --version
cargo --version
rustup show
cl
pwsh --version
```

Se `cl` non è riconosciuto, aprire un terminale configurato da Visual Studio (Developer PowerShell) o verificare l'installazione del workload C++.

## Build e avvio

Dalla root del repository:

```powershell
pwsh -NoProfile -File .\scripts\windowsOS-run.ps1
```

Lo script chiede Debug o Release. Il debug VS Code usa CodeLLDB; vedere [Problemi noti](../troubleshooting/README.md#codelldb-e-formatter-rust) prima di interpretare un blocco nell'ispezione delle variabili come errore di compilazione.
