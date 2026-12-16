# Setup Windows

## Prerequisiti e installazione

1. Installare **Visual Studio 2022 o successivo** oppure i Build Tools, includendo il workload **Desktop development with C++**, MSVC toolset x64/x86 e Windows SDK. La guida ufficiale Rust/MSVC è [qui](https://rust-lang.github.io/rustup/installation/windows-msvc.html); Microsoft ha anche una [guida Rust per Windows](https://learn.microsoft.com/en-us/windows/dev-environment/rust/setup).
2. Installare Rustup da [rust-lang.org/install](https://rust-lang.org/install) oppure con WinGet:

```powershell
winget install Rustlang.Rustup
rustup default stable
rustup component add rustfmt clippy
```

3. Installare PowerShell 7.6+ per gli script di preparazione documentati.
4. Installare VS Code e le estensioni consigliate dal workspace.

## Verifica

Aprire un nuovo Developer PowerShell / terminale configurato da Visual Studio:

```powershell
rustc --version
cargo --version
rustup show
cl
pwsh --version
```

Se `cl` non è riconosciuto, verificare il workload C++ e usare un Developer PowerShell. Non sostituire il toolchain MSVC con GNU senza una decisione tecnica e una build verificata.

## Build e avvio

Dalla root del repository:

```powershell
pwsh -NoProfile -File .\scripts\windowsOS-run.ps1
```

Lo script chiede Debug o Release. Il debug VS Code usa CodeLLDB; vedere [Problemi noti](../troubleshooting/README.md#codelldb-e-formatter-rust) prima di interpretare un blocco nell'ispezione delle variabili come errore di compilazione.
