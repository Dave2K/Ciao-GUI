# Ciao-GUI

Applicazione desktop scritta in Rust con interfaccia Slint. Il workspace separa la logica condivisa (`ciao-core`) dall'applicazione nativa (`ciao-gui-native`) e dall'applicazione Web.

## Struttura

```text
Ciao-GUI/
├── Cargo.toml                    # Workspace Cargo con tutti i pacchetti
├── crates/
│   ├── ciao-core/src/lib.rs       # Modelli e regole condivise, senza testi UI
│   └── ciao-i18n/src/lib.rs       # Catalogo dei messaggi e lingua predefinita
├── apps/
│   ├── native/
│   │   ├── build.rs                 # Compila i file Slint durante la build
│   │   ├── src/
│   │   │   ├── main.rs              # Avvio del programma nativo
│   │   │   ├── lib.rs               # Eventi UI e logica Rust della partita
│   │   │   └── logging.rs           # Log ed errori
│   │   └── ui/
│   │       ├── main.slint           # Finestra, navigazione e stato condiviso
│   │       ├── components/          # Controlli Slint riutilizzabili
│   │       └── pages/               # Una schermata per file
│   └── web/                         # Applicazione Web Leptos
├── scripts/                         # Script di avvio e preparazione per OS
└── .vscode/                         # Task VS Code per build e avvio Release
```

## Percorso consigliato per leggere il codice

Per seguire un'operazione completa, parti dall'interfaccia e continua verso la logica:

1. `apps/native/ui/main.slint` crea la finestra, conserva lo stato condiviso e decide quale schermata mostrare.
2. `apps/native/ui/pages/ciao_page.slint` e `guess_page.slint` descrivono i contenuti e trasformano le azioni dell'utente in callback.
3. `apps/native/src/lib.rs` registra le callback Slint e collega l'interfaccia nativa alla logica condivisa.
4. `crates/ciao-core/src/lib.rs` espone gli esiti strutturati di `prepare_greeting`, le regole `GuessGame` e il modello To Do condiviso; i test verificano il comportamento e lo schema JSON.
5. `crates/ciao-i18n/src/lib.rs` converte gli esiti e gli errori strutturati nei messaggi dell'interfaccia. Al momento contiene soltanto il catalogo italiano, centralizzato per Native e Web.

I componenti visivi riutilizzabili sono in `apps/native/ui/components/`: `dark_text_field.slint` disegna i campi di testo e `sidebar_item.slint` disegna le voci del menu.

### Come funziona il collegamento Slint–Rust

In Slint una proprietà `in` arriva dal componente genitore ed è usata in sola lettura; `in-out` può essere letta e aggiornata dal componente. L'operatore `<=>` collega due proprietà: quando cambia il testo nel campo, cambia anche la proprietà conservata in `MainWindow`.

Le `callback` fanno il percorso opposto: la schermata le attiva, `MainWindow` le inoltra e Rust si registra con `window.on_greet(...)` o `window.on_submit_guess(...)`. Rust aggiorna poi proprietà come `greeting` e `game_message`, che Slint ridisegna automaticamente.

Nel gioco Web e Native usano entrambe `GuessGame::submit_guess()` in `ciao-core`. Il crate condiviso valida l'input, confronta il numero e conta i tentativi, restituendo un `GuessOutcome` strutturato. Ogni interfaccia fornisce il generatore casuale; `ciao-i18n` traduce gli esiti del saluto e del gioco nel testo da mostrare. Anche il To Do usa errori di dominio strutturati (`TodoError`), tradotti dallo stesso catalogo condiviso. La lingua predefinita è italiano (`it-IT`): non sono state aggiunte altre traduzioni né un selettore di lingua.

### Concetti Rust usati nel programma

- **Workspace e crate:** `Cargo.toml` alla radice elenca i pacchetti; `ciao-core`, `ciao-gui-native` e `ciao-gui-web` sono crate distinti.
- **Funzioni e prestiti:** `prepare_greeting(&str)` normalizza il nome e restituisce un `GreetingOutcome`; `ciao-i18n` lo converte nel testo dell'interfaccia.
- **Closure e `move`:** le callback conservano lo stato necessario tra un evento e l'altro; `GuessGame` mantiene lo stato della partita nel crate condiviso.
- **`Option` e handle deboli:** `window.as_weak().upgrade()` controlla se la finestra esiste ancora prima di aggiornarla.
- **`Result`:** `run()` può terminare correttamente o restituire un errore del backend grafico.
- **Enum e `match`:** `GuessOutcome` rappresenta input non valido, numero fuori intervallo, tentativo troppo alto o basso e vittoria.

I commenti in italiano nei file sorgente spiegano i passaggi e il motivo delle scelte principali. Il README offre la mappa d'insieme; i commenti locali aiutano a capire ogni componente mentre lo si legge.

## Directory di compilazione

Gli artefatti di compilazione vengono salvati fuori dal repository, nella cartella sorella `Ciao-GUI-build`. La struttura prevista è:

```text
repos/
├── Ciao-GUI/
└── Ciao-GUI-build/
    ├── cargo/                 # destinazione predefinita per Cargo diretto
    ├── linux/
    ├── macos/
    ├── windows/
    ├── web/
    ├── android/
    └── ios/
        ├── cargo/
        └── xcode/
```

Gli script desktop e le attività VS Code impostano `CARGO_TARGET_DIR` direttamente nella cartella del sistema operativo (`linux`, `macos` o `windows`). Web usa `web` sia per gli artefatti Cargo sia per l'output finale di Trunk; Android usa `android`; iOS separa gli artefatti Cargo (`ios/cargo`) dai dati DerivedData di Xcode (`ios/xcode`).

Il file `.cargo/config.toml` definisce `../Ciao-GUI-build/cargo` come destinazione predefinita per i comandi Cargo lanciati direttamente dalla root. Questa è una destinazione comune di ripiego: per mantenere separate anche le build desktop avviate manualmente, usa gli script di avvio, le attività VS Code oppure imposta esplicitamente `CARGO_TARGET_DIR` sulla cartella della piattaforma. Rust Analyzer usa la destinazione predefinita di Cargo, salvo una configurazione specifica dell'editor.

Gli script `prepare-build.sh` e `prepare-build.ps1` creano in anticipo l'intera struttura. Non è obbligatorio eseguirli: gli strumenti creano le cartelle necessarie durante la compilazione. Gli script di avvio rispettano un eventuale `CARGO_TARGET_DIR` già definito nell'ambiente; per Android è possibile cambiare anche la radice con `CIAO_BUILD_ROOT`.

## Build e debug con VS Code

### Desktop: debug con CodeLLDB

La configurazione **Ciao-GUI: Debug desktop (CodeLLDB)** è condivisa da Linux, Windows e macOS. Apri **Esegui e debug**, selezionala e premi **F5**. VS Code esegue prima la task `Ciao-GUI: build desktop Debug`, poi avvia il binario con CodeLLDB e i simboli Rust.

Il percorso del binario viene adattato automaticamente al sistema operativo:

- Linux: `../Ciao-GUI-build/linux/debug/ciao-gui-native`
- Windows: `../Ciao-GUI-build/windows/debug/ciao-gui-native.exe`
- macOS: `../Ciao-GUI-build/macos/debug/ciao-gui-native`

Le build Debug e Release restano separate. Per avviare direttamente l'app senza debugger usa **Terminale > Esegui attività > Ciao-GUI: run desktop Debug** oppure `Ciao-GUI: run desktop Release`. Per compilare senza avviare, scegli `Ciao-GUI: build desktop Debug` o `Ciao-GUI: build desktop Release`. La configurazione **Esegui e debug > Ciao-GUI: Debug desktop (CodeLLDB)** resta disponibile per usare i breakpoint. La task `Ciao-GUI: test ciao-core` esegue i test della logica condivisa.

### Web: debug Rust/WebAssembly in Chrome

Installa l'estensione VS Code **WebAssembly DWARF Debugging** (`ms-vscode.wasm-dwarf-debugging`), consigliata dal workspace. La configurazione `Ciao-GUI: Debug Web (Chrome + DWARF)` avvia automaticamente la task Trunk in background e apre Chrome su [http://127.0.0.1:8080](http://127.0.0.1:8080).

I simboli DWARF devono arrivare fino al modulo WebAssembly finale. Per non appesantire le build Release, la configurazione Debug usa `apps/web/Trunk.debug.toml` e `index.debug.html`: il tag Rust di quest'ultimo usa `data-keep-debug` e disabilita `wasm-opt` con `data-wasm-opt="0"`. La pagina normale `index.html`, usata dalle build standard e Release, resta senza queste opzioni. Il debugger JavaScript integrato in VS Code si collega a Chrome; l'estensione DWARF gli permette di risalire dal codice WebAssembly alle righe Rust. Non usare CodeLLDB per questo target.

Apri `apps/web/src/main.rs`, imposta un breakpoint dentro il gestore `on:submit` del form Ciao e avvia **Esegui e debug > Ciao-GUI: Debug Web (Chrome + DWARF)** con **F5**. Dopo il caricamento della pagina, inserisci un nome e premi **Saluta**: il gestore deve fermarsi sulla riga Rust. I breakpoint WebAssembly possono essere risolti in modo asincrono; se il primo arresto viene perso, ricarica la pagina o riavvia la sessione dopo che il modulo è stato caricato.

La task Trunk rimane attiva in background; per arrestare il server usa **Terminale > Termina attività** oppure interrompi il terminale della task. Gli artefatti Cargo e l'output Trunk restano in `../Ciao-GUI-build/web`.

Per provare la versione ottimizzata senza simboli Debug, esegui **Terminale > Esegui attività > Ciao-GUI: serve Web Release**. Usa `index.html` e `trunk serve --release`; anche questa task resta attiva fino a Ctrl+C.

### Android

Esegui `Ciao-GUI: Android (script interattivo)` su Kubuntu o macOS. Quando lo script chiede il profilo, scegli **2) Debug**, poi seleziona emulatore o dispositivo. Lo script compila, installa e avvia l'APK Debug. La task non collega automaticamente un debugger VS Code al processo Android: per il debug nativo usa gli strumenti LLDB dell'ambiente Android.

Lo script Android attuale è Bash; su Windows la task segnala che va eseguita da Kubuntu o macOS.

### iOS

Su macOS esegui `Ciao-GUI: iOS Debug (script + Xcode)`. Seleziona **2) Debug** e poi simulatore o iPhone. Lo script prepara la build Debug e apre il progetto Xcode; avvia l'app da Xcode con lo scheme `Ciao-GUI` per usare LLDB e i breakpoint Rust. Il debug iOS resta quindi gestito da Xcode, non da CodeLLDB in VS Code.

Tutte le task che compilano impostano `CARGO_TARGET_DIR` sulla cartella esterna del target, così Windows, macOS, Linux, Web, Android e iOS non condividono accidentalmente gli stessi artefatti. I comandi Cargo lanciati direttamente dalla root continuano invece a usare la destinazione predefinita `../Ciao-GUI-build/cargo`:

```sh
cargo build --release --package ciao-gui-native --bin ciao-gui-native
cargo run --release --package ciao-gui-native --bin ciao-gui-native
```

## Script di avvio per sistema operativo

Ogni script `targetOS-run` propone la scelta tra Release e Debug (Release è la scelta predefinita):

- Linux: `bash scripts/linuxOS-run.sh`
- macOS: `bash scripts/macOS-run.sh`
- Windows PowerShell: `pwsh -NoProfile -File .\scripts\windowsOS-run.ps1`
- Android: `bash scripts/androidOS-run.sh`
- iOS (simulatore o iPhone): `bash scripts/iOS-run.sh`
- Web: `bash scripts/webOS-run.sh`

Gli script desktop compilano e avviano l'app con Cargo. Android installa e avvia l'APK sul dispositivo o emulatore scelto. iOS genera il progetto Xcode con XcodeGen, compila il profilo selezionato e installa l'app sul simulatore o sull'iPhone scelto. Lo script Web compila con Trunk e avvia il server locale sulla porta 8080. GDB e CodeLLDB non vengono avviati dagli script.

## Test della logica condivisa

In VS Code esegui l'attività `Ciao-GUI: test ciao-core`; usa la stessa destinazione esterna delle build desktop.

## Android

Lo script `scripts/androidOS-run.sh` richiede Android SDK, Android NDK, JDK 17 e `cargo-apk2`.

## iOS

Lo script `scripts/iOS-run.sh` richiede macOS, Xcode e Python 3. Permette di scegliere tra un simulatore e un iPhone fisico collegato. Rileva gli iPhone con `xcrun xcdevice list`, così include anche i dispositivi legacy che non compaiono come disponibili in `devicectl`. In Debug apre il progetto Xcode con lo scheme condiviso `Ciao-GUI` e lascia a Xcode/LLDB l'avvio dell'app; seleziona il dispositivo e premi **Run** per usare i breakpoint. Il profilo Rust Debug conserva i simboli DWARF. In Release, per installare e avviare l'app su iOS 15 o 16 serve `ios-deploy` (`brew install ios-deploy`); da iOS 17 in poi usa `devicectl`. Se XcodeGen non è installato, lo script riutilizza il progetto Xcode già generato e aggiorna comunque lo scheme Debug.

Per un iPhone reale, collegalo e sbloccalo. In Xcode apri **Window > Devices and Simulators**, seleziona l'iPhone e completa l'abbinamento e l'autorizzazione fino a quando il dispositivo risulta disponibile. Attiva Modalità sviluppatore solo se Xcode la richiede. Xcode deve avere un account Apple configurato; lo script usa il Team ID predefinito `2VLQ828PGJ` (modificabile con `DEVELOPMENT_TEAM`). Per iOS 15/16 riutilizza il provisioning profile già creato da Xcode GUI, se presente; per iOS 17 e successivi usa la firma automatica di Xcode. Durante la compilazione viene installato anche il target Rust `aarch64-apple-ios` se manca.

Su Mac Intel il renderer iOS usa Skia. Se non è disponibile un binario Skia precompilato, Cargo lo compila dai sorgenti: in quel caso servono anche Clang, Python 3 e Ninja (`ninja --version` deve funzionare nel Terminale e nella fase di build Xcode).

## Web

Lo script `scripts/webOS-run.sh` richiede Trunk e il target Rust `wasm32-unknown-unknown`. Se mancano, installali con `cargo install trunk --locked` e `rustup target add wasm32-unknown-unknown`. Lo script chiede il profilo, avvia `trunk serve` e mantiene attiva la compilazione automatica; l'app è disponibile su `http://127.0.0.1:8080`. L'interfaccia Web riproduce le schermate desktop Ciao e Indovinello, compresi il menu laterale, la palette scura e la foto di presentazione. Trunk documenta il comando `serve` come server con compilazione e aggiornamento automatici nella [guida ufficiale](https://trunk-rs.github.io/trunk/guide/commands/).


## Schermata To Do e archiviazione locale

La schermata **To Do** è disponibile dal menu laterale nelle versioni native e Web. I gruppi contengono attività che possono essere completate o riaperte; le attività completate restano visibili e barrate.

L'archivio viene salvato automaticamente e resta privato del singolo dispositivo:

- **Linux:** directory dati locale dell'utente, normalmente `~/.local/share/ciao-gui/todo.json`.
- **Windows:** directory dati locale dell'applicazione sotto `%LOCALAPPDATA%/Dave2K/Ciao-GUI/data/todo.json`.
- **macOS:** directory dati dell'applicazione in `~/Library/Application Support`.
- **Android e iOS:** directory privata dell'applicazione.
- **Web:** IndexedDB del browser, separato per sito e browser.

I pulsanti **Importa** ed **Esporta** trasferiscono l'archivio nel formato JSON versionato. L'importazione sostituisce l'archivio presente sul dispositivo dopo una richiesta di conferma; il file viene validato prima di essere salvato. Le versioni native utilizzano il selettore documenti del sistema operativo, anche su Android e iOS. La Web UI utilizza il selettore file del browser e scarica `todo.json`.

I dati To Do non vengono salvati nel repository Git e non vengono sincronizzati automaticamente tra dispositivi.
