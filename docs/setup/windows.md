# Setup Windows

Questa guida prepara la VM Windows per compilare e verificare **Native desktop Windows**. Non servono Android SDK o Xcode su Windows. Per la sola CI/build da terminale, VS Code non è obbligatorio.

## 1. Prerequisiti obbligatori

### Visual Studio C++ Build Tools

Rust sul target Windows MSVC necessita del linker, delle librerie e degli import libraries Microsoft. Installare una delle seguenti opzioni:

- **Visual Studio Community** (opzione consigliata per uso individuale e se si userà anche l'IDE), oppure
- **Visual Studio Build Tools**, se la licenza Visual Studio applicabile al tuo caso ne consente l'uso.

Nel Visual Studio Installer selezionare il workload **Desktop development with C++**. Verificare che siano inclusi:
- MSVC C++ x64/x86 build tools (per la VM x64: toolset MSVC corrente, ad esempio v143 se si usa VS 2022);
- Windows 10/11 SDK recente.

Per Rust non è necessario installare workload .NET, UWP, C++/CLI o carichi di lavoro non pertinenti. La selezione del workload C++ standard installa i componenti necessari. Riferimenti ufficiali: [Microsoft — Rust su Windows](https://learn.microsoft.com/en-us/windows/dev-environment/rust/setup) e [rustup — prerequisiti MSVC](https://rust-lang.github.io/rustup/installation/windows-msvc.html).

### Rust

Dopo aver installato MSVC, installare Rustup da [rust-lang.org/install](https://rust-lang.org/install) oppure con WinGet:

```powershell
winget install --id Rustlang.Rustup
rustup default stable
rustup component add rustfmt clippy
rustup target add x86_64-pc-windows-msvc
```

Per la VM Windows x64, il target host atteso è `x86_64-pc-windows-msvc`. Se la VM usa un'altra architettura, non copiare il target x64: verificare prima `rustc -vV`.

## 2. Componenti facoltativi ma consigliati

- **PowerShell 7.6+**: necessario per eseguire `scripts/prepare-build.ps1`, che dichiara `#requires -Version 7.6`. Installazione/aggiornamento tramite WinGet: `winget install --id Microsoft.PowerShell --source winget`. Lo script di avvio `windowsOS-run.ps1` non contiene questo requisito specifico.
- **Visual Studio Code** con le raccomandazioni del workspace: Rust Analyzer, Slint e CodeLLDB. CodeLLDB serve per il debug F5; non è necessario per la semplice compilazione o per il run Debug senza debugger.
- Git per operazioni Git locali, se non già disponibile.

Le estensioni consigliate si trovano in `.vscode/extensions.json`; in VS Code aprire la vista Extensions e installare le Workspace Recommendations.

## 3. Condivisione SMB e percorso di build

Aprire il repository dalla share SMB prevista, non da un clone locale. Le task VS Code Windows attuali indirizzano gli artefatti a:

```text
W:\repos\Ciao-GUI-build\windows
```

Verificare che l'unità `W:` sia mappata alla radice condivisa `repos` e che la cartella di build sia scrivibile. Non usare VirtIOFS e non creare una seconda radice locale di build. La struttura condivisa è descritta in [Build e test locali](../testing/local-ci.md#directory-degli-artefatti).

## 4. Verifica dell'installazione

Aprire un nuovo **Developer PowerShell for Visual Studio** (o un terminale nel quale l'ambiente MSVC sia inizializzato) e controllare:

```powershell
rustc --version
rustc -vV
cargo --version
rustup show
rustup target list --installed
cl
link
pwsh --version
```

Il campo `host` di `rustc -vV` deve essere `x86_64-pc-windows-msvc` nella VM x64. `cl` e `link` devono essere risolti dall'ambiente MSVC. Se non lo sono, aprire Developer PowerShell o riparare l'installazione del workload C++ prima di compilare.

## 5. Build e avvio

Dalla root del repository:

```powershell
pwsh -NoProfile -File .\scripts\windowsOS-run.ps1
```

Lo script chiede Debug o Release e compila/avvia senza collegare un debugger. In VS Code sono disponibili le task `Ciao-GUI: run desktop Debug` e `Ciao-GUI: run desktop Release`. La configurazione F5 usa CodeLLDB; prima di giudicare un blocco nell'ispezione delle variabili consultare [Problemi noti — CodeLLDB](../troubleshooting/README.md#codelldb-e-formatter-rust).

## 6. Verifica CI locale Windows

Dalla root del repository, con MSVC e Rust configurati e la share SMB mappata su `W:`:

```powershell
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI-build\windows'
cargo test --locked --workspace
cargo build --locked --release -p ciao-gui-native
cargo build --locked -p ciao-gui-native
```

Questi comandi verificano rispettivamente la suite comune, la build Native Release e la build Native Debug. La destinazione è la sottocartella Windows della radice condivisa, non la cache Cargo predefinita. Per verificare anche l'avvio effettivo usare gli script/task run: una build riuscita non equivale a uno smoke test.
