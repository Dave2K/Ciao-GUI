# Ciao-GUI

Applicazione desktop scritta in Rust con interfaccia Slint. Il workspace separa la logica condivisa (`ciao-core`) dall'applicazione nativa (`ciao-gui-native`) e dall'applicazione Web.

## Struttura

```text
Ciao-GUI/
├── Cargo.toml
├── Cargo.lock
├── crates/
│   └── ciao-core/       # Logica condivisa e test
├── apps/
│   ├── native/          # Applicazione desktop Slint
│   │   ├── build.rs
│   │   ├── src/
│   │   └── ui/
│   └── web/             # Interfaccia Web Leptos
├── scripts/             # Script di preparazione e supporto
└── .vscode/             # Build task e debugger desktop
```

## Directory di compilazione

I sorgenti restano nel repository. Tutti gli artefatti Cargo desktop vengono scritti nella cartella sorella `Ciao-GUI-build`, separati per sistema operativo e destinazione:

```text
repos/
├── Ciao-GUI/
└── Ciao-GUI-build/
    ├── linux/
    │   └── desktop/
    ├── macos/
    │   └── desktop/
    └── windows/
        └── desktop/
```

La directory effettiva usata da Cargo è configurata localmente in `.cargo/config.toml`. Questo file è escluso da Git perché contiene un percorso specifico della macchina virtuale o del computer.

Preparazione (una sola volta per ciascun ambiente):

- Linux e macOS: `bash scripts/prepare-build.sh`
- Windows: `pwsh -NoProfile -File .\scripts\prepare-build.ps1`

Gli script creano le directory e impostano `.cargo/config.toml` sulla cartella `<piattaforma>/desktop`. Se `CARGO_TARGET_DIR` è già definita nell'ambiente, viene rispettata.

## Debug desktop in VS Code

Sono disponibili due configurazioni F5. Entrambe compilano in modalità Debug prima dell'avvio e mantengono gli artefatti separati per piattaforma.

### Linux desktop

Requisiti:

- Rust e Cargo;
- GDB (`gdb`);
- estensione VS Code **C/C++** (`ms-vscode.cpptools`).

In VS Code selezionare **Ciao-GUI Linux desktop (GDB Debug)** e premere F5. La task `Ciao-GUI: build Linux desktop Debug` esegue:

```sh
cargo build --package ciao-gui-native --bin ciao-gui-native
```

L'eseguibile viene generato in `../Ciao-GUI-build/linux/desktop/debug/`.

### macOS desktop

Requisiti:

- Xcode Command Line Tools;
- Rust e Cargo;
- estensione VS Code **CodeLLDB** (`vadimcn.vscode-lldb`).

In VS Code selezionare **Ciao-GUI macOS desktop (CodeLLDB Debug)** e premere F5. La task `Ciao-GUI: build macOS desktop Debug` compila il binario nella directory `../Ciao-GUI-build/macos/desktop/debug/` e poi CodeLLDB avvia il debugger.

### Windows desktop

La directory di compilazione è predisposta dallo script `prepare-build.ps1`. La configurazione F5 per Windows verrà aggiunta quando sarà definito e verificato il debugger da usare su quell'ambiente.

## Test della logica condivisa

Dalla root del repository:

```sh
cargo test -p ciao-core
```

## Android

È presente lo script `scripts/android-build-run.sh` per la compilazione e l'installazione di prova su emulatore o dispositivo Android. Richiede Android SDK, Android NDK, JDK 17 e `cargo-apk2`. La configurazione Android è indipendente dalle directory Debug desktop.
