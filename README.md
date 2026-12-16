# Ciao-GUI

Applicazione multipiattaforma sperimentale scritta in Rust. **Ciao-GUI è il progetto pilota (“scuola”)**: serve a sperimentare architettura, interfacce, toolchain, build, debugging, test e distribuzione su più sistemi operativi, individuando in anticipo problemi e soluzioni da riutilizzare in un progetto multipiattaforma molto più grande. Non è il prodotto finale di quel progetto più ampio. Il workspace separa la logica condivisa (`ciao-core`), la localizzazione (`ciao-i18n`), l'applicazione nativa Slint (`ciao-gui-native`) e l'applicazione Web Leptos (`ciao-gui-web`).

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
└── .vscode/                         # Task VS Code per build e avvio Debug/Release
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

Gli artefatti di compilazione vengono salvati fuori dal repository, nella cartella condivisa `Ciao-GUI-build`, accessibile da Kubuntu, Windows e macOS tramite SMB. **Tutti i sistemi e tutti i target usano questa stessa cartella di build condivisa**: non si creano directory di build locali separate per ciascuna macchina o VM. All'interno della radice condivisa restano sottodirectory distinte per target, secondo questa struttura:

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
    ├── ios/
    │   ├── cargo/
    │   └── xcode/
    └── ci/
        ├── cargo/               # cache dedicata alla CI Linux locale
        └── web-dist/            # pacchetto Web prodotto da Trunk
```

Gli script desktop e le attività VS Code impostano `CARGO_TARGET_DIR` nella sottocartella della piattaforma all'interno della stessa `Ciao-GUI-build` condivisa (`linux`, `macos` o `windows`). Web usa `web` sia per gli artefatti Cargo sia per l'output finale di Trunk; Android usa `android`; iOS separa gli artefatti Cargo (`ios/cargo`) dai dati DerivedData di Xcode (`ios/xcode`). La CI locale Linux usa una zona isolata `ci/cargo` e `ci/web-dist`, per non sovrapporsi alle normali build di sviluppo. Sono tutte sottodirectory della radice condivisa, non directory locali indipendenti.

Il file `.cargo/config.toml` definisce `../Ciao-GUI-build/cargo` come destinazione predefinita per i comandi Cargo lanciati direttamente dalla root. Questa è una destinazione comune di ripiego; per indirizzare una build manuale a un target specifico, usa gli script di avvio, le attività VS Code oppure imposta esplicitamente `CARGO_TARGET_DIR` sulla relativa sottocartella di `Ciao-GUI-build`. Rust Analyzer usa la destinazione predefinita di Cargo, salvo una configurazione specifica dell'editor.

Gli script `prepare-build.sh` e `prepare-build.ps1` creano in anticipo l'intera struttura. Non è obbligatorio eseguirli: gli strumenti creano le cartelle necessarie durante la compilazione. Gli script di avvio rispettano un eventuale `CARGO_TARGET_DIR` già definito nell'ambiente; per Android è possibile cambiare anche la radice con `CIAO_BUILD_ROOT`.

## Build e debug con VS Code

### Desktop: debug con CodeLLDB e ispezione delle variabili Rust

La configurazione **Ciao-GUI: Debug desktop (CodeLLDB)** usa l'estensione `vadimcn.vscode-lldb` (`"type": "lldb"`) e la task `Ciao-GUI: build desktop Debug` come `preLaunchTask`. L'impostazione `"sourceLanguages": ["rust"]` abilita i formatter Rust forniti dal toolchain ed è intenzionale: **non rimuoverla come correzione permanente**, perché si perderebbe la visualizzazione arricchita dei tipi Rust.

Il problema riprodotto nell'ambiente Kubuntu non consiste nel mancato avvio di F5 o nel mancato raggiungimento del breakpoint: CodeLLDB avvia la sessione e il processo può fermarsi sul breakpoint. Il blocco si manifesta durante la successiva richiesta di visualizzazione/ispezione delle variabili (pannello **Variables**): i formatter Rust/LLDB possono entrare in un'elaborazione senza termine, lasciare i valori in caricamento e consumare CPU e memoria. Perciò distinguere sempre:
- **avvio della sessione e raggiungimento del breakpoint**;
- **ispezione dello stack e delle variabili**, che va verificata separatamente e che presenta il problema noto.

La diagnosi è coerente con più difetti upstream, ma non è dimostrato che una singola segnalazione spieghi ogni riproduzione nell'ambiente Kubuntu:
- [CodeLLDB #1420](https://github.com/vadimcn/codelldb/issues/1420) documenta su Linux, anche con CodeLLDB 1.12.3 e `sourceLanguages: ["rust"]`, variabili locali bloccate sul caricamento e consumo anomalo di memoria.
- [LLVM #233456](https://github.com/llvm/llvm-project/issues/233456) descrive un errore LLDB nell'interpretazione di discriminanti DWARF di alcuni enum Rust: un `None` può essere mostrato come `Some` con dati non validi.
- [Rust #164588](https://github.com/rust-lang/rust/issues/164588) descrive formatter `&str` che leggono lunghezze non valide senza un limite. La protezione è stata integrata nel ramo principale di Rust con [PR #165113](https://github.com/rust-lang/rust/pull/165113), ma nella verifica del 16 dicembre 2026 non risultava ancora presente nel sorgente della release stabile 1.100.1.
- [CodeLLDB PR #1413](https://github.com/vadimcn/codelldb/pull/1413) propone un timeout per ogni valutazione di variabile, ma risultava ancora aperta e non integrata alla data della verifica.

Alla data del **16 dicembre 2026**, la release CodeLLDB più recente individuata è **1.12.3**, che include LLDB **22.1.8**; il relativo changelog non dichiara una correzione generale per questi blocchi dei formatter Rust. Non considerare quindi risolto il problema solo aggiornando a questa release. Le issue upstream sono riferimenti diagnostici, non la prova definitiva della causa radice nel singolo ambiente.

Il percorso del binario viene adattato automaticamente al sistema operativo:

- Linux: `../Ciao-GUI-build/linux/debug/ciao-gui-native`
- Windows: `../Ciao-GUI-build/windows/debug/ciao-gui-native.exe`
- macOS: `../Ciao-GUI-build/macos/debug/ciao-gui-native`

Le build Debug e Release restano separate. Per avviare direttamente l'app senza debugger usa **Terminale > Esegui attività > Ciao-GUI: run desktop Debug** oppure **Ciao-GUI: run desktop Release**. Per la sola compilazione Debug, senza avvio, è disponibile `Ciao-GUI: build desktop Debug`. Queste task non collegano CodeLLDB e servono a verificare l'avvio dell'app compilata nel profilo scelto. La configurazione CodeLLDB resta invece disponibile da **Esegui e debug** e mantiene i formatter Rust attivi.

La rimozione temporanea di `sourceLanguages: ["rust"]` può essere usata soltanto come prova diagnostica per isolare il percorso dei formatter; non è la configurazione di riferimento e non costituisce una soluzione, perché rinuncia alla visualizzazione Rust. La configurazione desktop è predisposta per Linux, Windows e macOS; il problema dei formatter è stato riprodotto su Kubuntu, mentre il comportamento runtime sugli altri sistemi deve essere verificato separatamente. La task `Ciao-GUI: test ciao-core` esegue i test della logica condivisa.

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

Tutte le task che compilano impostano `CARGO_TARGET_DIR` sulla sottocartella del target dentro la stessa `Ciao-GUI-build` condivisa, così Linux, Windows, macOS, Web, Android e iOS usano percorsi distinti all'interno della radice comune. I comandi Cargo lanciati direttamente dalla root continuano invece a usare la destinazione predefinita `../Ciao-GUI-build/cargo`:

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

In VS Code esegui l'attività `Ciao-GUI: test workspace (unit + integration + doctest)`. Il comando equivalente è `cargo test --locked --workspace`: include test unitari, d'integrazione e doctest di tutti i crate. L'attività precedente `Ciao-GUI: test ciao-core` resta disponibile per eseguire i test di quel singolo crate. Le destinazioni di build restano esterne al repository.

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


---

# Stato del progetto pilota “scuola”

> Questa sezione è il registro tecnico di riferimento del progetto. Deve permettere a un nuovo collaboratore (o a una futura sessione di assistenza senza memoria delle conversazioni precedenti) di capire perché esiste il repository, cosa contiene, cosa è stato verificato e da dove riprendere.

## 1. Scopo e perimetro

Ciao-GUI è stato creato deliberatamente come **progetto pilota**. Le schermate e le funzioni dimostrative (saluto, gioco e To Do) sono il mezzo per esercitare casi tecnici reali, non il fine commerciale o funzionale del lavoro.

Gli obiettivi dell'esperimento sono:

- verificare una base Rust organizzata in workspace e crate con responsabilità separate;
- condividere dominio e regole tra interfacce diverse senza duplicarle;
- mantenere interfacce Native e Web distinte, ma coerenti;
- costruire per Linux, Windows, macOS, WebAssembly, Android e iOS;
- verificare procedure ripetibili di build, avvio, debug e test da VS Code e dagli strumenti specifici di ciascuna piattaforma;
- mantenere un'unica radice condivisa `Ciao-GUI-build` per gli artefatti di tutti i sistemi, con sottocartelle distinte per target;
- provare persistenza locale e import/export di dati;
- automatizzare i controlli in GitHub Actions;
- documentare gli ostacoli incontrati (toolchain, debugger, filesystem condivisi, SDK, firma e deployment) e le relative soluzioni.

**Il risultato da portare nel progetto multipiattaforma più grande è soprattutto l'esperienza tecnica e l'architettura verificata.** Il progetto più grande non è specificato in questo repository: non dedurne requisiti, dominio o funzionalità non documentati. Ciao-GUI non contiene automaticamente il prodotto, i dati o le specifiche di quel progetto.

## 2. Funzionalità applicative già presenti

### Schermata Ciao

- L'utente inserisce un nome e attiva il saluto.
- La logica di preparazione del saluto è in `ciao-core`, indipendente dall'interfaccia.
- L'esito è strutturato (`GreetingOutcome`) e il testo viene prodotto da `ciao-i18n`.

### Gioco Indovinello

- Gioco numerico con valore da indovinare nell'intervallo 1–100.
- Gestisce input non valido, valore fuori intervallo, tentativo troppo basso, troppo alto e risposta corretta.
- `GuessGame` conserva lo stato e il conteggio dei tentativi in `ciao-core`.
- Il generatore casuale è fornito dal livello applicativo, così il dominio condiviso non dipende da una specifica piattaforma.
- Native e Web usano lo stesso motore di gioco; i messaggi sono localizzati tramite `ciao-i18n`.

### To Do

- Schermata disponibile nelle interfacce Native e Web.
- Archivio organizzato in gruppi e attività.
- Creazione di gruppi e attività; selezione; completamento/riapertura delle attività; eliminazione con richiesta di conferma.
- Controllo di nomi di gruppo duplicati e testo attività duplicato all'interno dello stesso gruppo.
- Le attività completate rimangono visibili e barrate.
- Importazione ed esportazione di un archivio JSON versionato; il contenuto importato viene validato prima della sostituzione dell'archivio corrente.
- La persistenza è locale al dispositivo/browser: non esiste sincronizzazione automatica tra dispositivi né un backend cloud.
- Web usa IndexedDB; le versioni native usano le directory private/dati dell'applicazione descritte nella sezione “Schermata To Do e archiviazione locale”.
- Le interfacce Native usano il selettore documenti del sistema operativo; Web usa il selettore file del browser e il download del JSON.

Nella Web UI sono presenti viste desktop e mobile. Le azioni condivise sono centralizzate in `apps/web/src/todo/commands.rs`; le differenze di interazione restano intenzionali: nella vista desktop selezionare un gruppo lo lascia aperto, mentre nella vista mobile il tocco sul gruppo ne alterna apertura e chiusura.

## 3. Architettura e responsabilità

Il workspace radice contiene quattro membri principali:

| Componente | Responsabilità |
|---|---|
| `crates/ciao-core` | Modelli, regole e risultati del dominio; nessun testo UI e nessuna dipendenza dall'interfaccia grafica. |
| `crates/ciao-i18n` | Conversione di esiti/errori strutturati in messaggi localizzati. |
| `apps/native` (`ciao-gui-native`) | Interfaccia Slint e integrazione con le API specifiche di desktop, Android e iOS. |
| `apps/web` (`ciao-gui-web`) | Interfaccia Web Leptos compilata in WebAssembly e confezionata con Trunk. |

Principi architetturali sperimentati:

1. Il dominio non conosce Slint, Leptos, browser o sistema operativo.
2. Le interfacce traducono gli eventi dell'utente in chiamate al dominio e visualizzano risultati strutturati.
3. I testi non sono incorporati nelle regole di business: sono centralizzati in `ciao-i18n`.
4. Le funzionalità condivise devono avere un'unica implementazione, mentre le differenze di UX specifiche della piattaforma restano nelle rispettive viste.
5. Il contratto pubblico del core viene verificato anche da test d'integrazione esterni al modulo sorgente.

La lingua implementata al momento è soltanto italiano (`it-IT`), predefinito. Non esiste ancora un selettore lingua né un catalogo di traduzioni aggiuntive.

## 4. Piattaforme e modalità di esecuzione

Il progetto include percorsi di build per:

- **Linux desktop** – applicazione Native Slint.
- **Windows desktop** – applicazione Native Slint.
- **macOS desktop** – applicazione Native Slint.
- **Web** – client Leptos/WebAssembly servito e confezionato con Trunk.
- **Android** – APK nativo tramite Rust, Android SDK/NDK e `cargo-apk2`.
- **iOS** – progetto Xcode generato con XcodeGen, build per simulatore e dispositivo.

Le piattaforme mobili riutilizzano il crate Native e il dominio comune; non sono due implementazioni separate delle regole applicative.

### Debugger per piattaforma

- **Linux/Windows/macOS desktop:** VS Code + CodeLLDB, configurazione `Ciao-GUI: Debug desktop (CodeLLDB)`, con simboli Rust Debug e `sourceLanguages: ["rust"]`. La configurazione è predisposta per tutti e tre i sistemi; il blocco dei formatter è stato riprodotto su Kubuntu e gli altri ambienti vanno verificati separatamente.
- **WebAssembly:** Chrome + debugger JavaScript di VS Code + estensione WebAssembly DWARF Debugging. La configurazione Debug usa `Trunk.debug.toml` e `index.debug.html` per conservare i simboli DWARF e disabilitare `wasm-opt`; la pagina standard/Release rimane ottimizzata.
- **Android:** lo script prepara, installa e avvia l'app; il collegamento del debugger al processo Android è un passaggio separato e usa gli strumenti LLDB dell'ambiente Android.
- **iOS:** Xcode/LLDB gestisce avvio e breakpoint; VS Code richiama lo script che prepara la build e apre il progetto Xcode.

Non si deve assumere che un solo debugger funzioni per tutti i target: desktop, WebAssembly, Android e iOS hanno flussi distinti.

## 5. Build e organizzazione degli artefatti

Gli output sono intenzionalmente fuori dal repository, nella directory sorella `Ciao-GUI-build`. Le destinazioni previste, tutte sotto la stessa radice condivisa `Ciao-GUI-build`, sono:

- `linux/`, `windows/`, `macos/` per Native desktop;
- `web/` per Cargo WebAssembly e output Trunk;
- `android/` per Android;
- `ios/cargo/` e `ios/xcode/` per Cargo e DerivedData Xcode;
- `cargo/` come destinazione Cargo predefinita per comandi manuali non instradati a una piattaforma.

Le task VS Code e gli script impostano `CARGO_TARGET_DIR` sulla sottocartella del target dentro `Ciao-GUI-build`. La radice è condivisa tra i sistemi tramite SMB, mentre le sottocartelle mantengono separati gli artefatti specifici di ciascun target. Non committare directory di build/cache nel repository.

Il workspace Cargo usa resolver 2, Rust edition 2024 e dichiara `rust-version = "1.95"`. Il profilo dev conserva simboli DWARF (`debug = 2`, `strip = "none"`) necessari al debugging iOS. La toolchain di sviluppo usata nelle sessioni recenti è Rust stable 1.100.0.

## 6. Script e task VS Code

Gli script di piattaforma sono nella directory `scripts/`:

- `linuxOS-run.sh`
- `macOS-run.sh`
- `windowsOS-run.ps1`
- `webOS-run.sh`
- `androidOS-run.sh`
- `iOS-run.sh`
- `prepare-build.sh` e `prepare-build.ps1` per predisporre le directory di build.

Gli script interattivi desktop consentono di scegliere Debug o Release; gli script Web, Android e iOS gestiscono il flusso specifico del target. Per requisiti e prerequisiti aggiornati fare riferimento alle sezioni specifiche sopra e agli script stessi: non copiare comandi di installazione non più verificati.

Le task principali definite in `.vscode/tasks.json` includono:

- build desktop Debug (usata come `preLaunchTask` dalla configurazione CodeLLDB);
- run desktop Debug e Release;
- server Web Debug e Release;
- Android (script interattivo);
- iOS Debug e Release;
- test del solo `ciao-core`;
- test completo del workspace;
- check Native;
- check WebAssembly;
- task aggregata `Ciao-GUI: verifica modularizzazione`, che esegue in sequenza test workspace, check Native e check WebAssembly.

La configurazione F5 desktop usa CodeLLDB. La configurazione Web Debug avvia Trunk in background e Chrome. Per Android e iOS le task delegano agli script e agli strumenti nativi della piattaforma.

## 7. Problemi reali incontrati e lezioni apprese

### Condivisione di rete SMB e filesystem

VirtIOFS è disabilitato e non va proposto né usato per questo progetto. Nel nostro ambiente è stato accantonato dopo problemi durante l'accesso a più file aperti contemporaneamente (in particolare nel normale lavoro di sviluppo/build, con molti file gestiti da processi diversi). Non riproporlo come alternativa senza una richiesta esplicita dell'utente: il problema è già stato riscontrato e la scelta operativa è stata presa. La modalità di lavoro prevista è la condivisione di rete **SMB**, già utilizzata con macOS e adottata anche per Windows: repository `Ciao-GUI` e cartella `Ciao-GUI-build` vengono raggiunti attraverso la share, senza mantenere cloni locali del repository o directory locali di compilazione come percorso operativo standard.

Tutti i sistemi compilano nella stessa radice condivisa `Ciao-GUI-build`, usando le sottocartelle specifiche del target (`linux`, `windows`, `macos`, `web`, `android`, `ios/cargo` e `ios/xcode`). Non creare una seconda radice di build locale su Windows o macOS e non configurare `CARGO_TARGET_DIR` fuori da questa struttura. Evitare build simultanee che scrivano nella medesima sottocartella/target; target distinti mantengono invece i propri artefatti separati. Se si verificano errori di I/O, prima verificare il percorso SMB e il `CARGO_TARGET_DIR` effettivo, senza cancellare indiscriminatamente le cache Cargo.

### Problemi CodeLLDB

Il problema CodeLLDB osservato su Kubuntu riguarda l'ispezione delle variabili Rust dopo l'arresto sul breakpoint, non il semplice avvio della sessione o il raggiungimento del breakpoint. La configurazione F5 mantiene intenzionalmente `sourceLanguages: ["rust"]` per caricare i formatter Rust. Le segnalazioni [CodeLLDB #1420](https://github.com/vadimcn/codelldb/issues/1420), [LLVM #233456](https://github.com/llvm/llvm-project/issues/233456) e [Rust #164588](https://github.com/rust-lang/rust/issues/164588) descrivono sintomi e cause upstream compatibili, ma non identificano con certezza la causa radice di ogni blocco locale. [CodeLLDB PR #1413](https://github.com/vadimcn/codelldb/pull/1413) propone una protezione aggiuntiva ma non risultava integrata il 16 dicembre 2026. Non rimuovere permanentemente `sourceLanguages` per nascondere il problema: si perderebbero i formatter Rust. Prima di dichiarare risolto il debugging, verificare separatamente avvio, raggiungimento dei breakpoint, stack e ispezione delle variabili sulla piattaforma interessata.

### WebAssembly

Il debug WebAssembly richiede simboli DWARF presenti nel modulo distribuito. Per questo la configurazione Debug è separata da quella Release. Un breakpoint Rust Web può risolversi in modo asincrono dopo il caricamento del modulo: se il primo arresto non viene agganciato, attendere il caricamento e ricaricare la pagina o riavviare la sessione. CodeLLDB non è il debugger da usare per il target WebAssembly.

### iOS

La generazione del progetto Xcode è automatizzata tramite XcodeGen. La build CI verifica sia il target simulatore sia quello dispositivo senza firma. Il deployment/debug su un iPhone reale richiede invece configurazione Xcode, pairing/autorizzazione, Team ID e provisioning/signing appropriati; iOS 15/16 e iOS 17+ possono richiedere percorsi di installazione differenti. Questi passaggi sono descritti nella sezione iOS e non sono sostituiti dalla sola build CI.

### Android

La CI compila un APK Release usando Android SDK/NDK e una chiave temporanea generata durante il job. Questo verifica la compilazione, non la pubblicazione su store né la firma di produzione. Il flusso locale richiede SDK, NDK, JDK 17 e `cargo-apk2`.

## 8. Test automatici e copertura

Nel branch documentato dalla PR #5 la suite Rust del workspace comprende:

- **14 test unitari:** 3 per il gioco, 4 per l'archivio To Do, 4 per la localizzazione e 3 per le decisioni dei comandi To Do Web;
- **14 test d'integrazione:** contratto dell'API pubblica di `ciao-core`, in `crates/ciao-core/tests/public_api.rs`;
- **3 doctest:** esempi documentati in `ciao-core` e `ciao-i18n`.

Totale: **31 test** eseguiti da `cargo test --locked --workspace`.

Questa suite verifica dominio, validazione, serializzazione/contratto pubblico, localizzazione e alcune decisioni dei comandi Web. **Non equivale a test end-to-end delle interfacce.** Al momento non risultano test automatici browser E2E della Web UI né test automatici d'interazione della UI Native. I flussi interattivi su browser, desktop, Android e iOS richiedono quindi prove manuali dedicate.

## 9. CI GitHub Actions

Il workflow `.github/workflows/ci.yml` viene eseguito su pull request e sui push a `main`. Controlla:

1. Linux: test workspace, build Native Release, build WebAssembly Release e packaging Web con Trunk;
2. Windows: build Native Release;
3. macOS: build Native Release;
4. Android: build APK Release;
5. iOS: build Release per simulatore e dispositivo.

**Ultima CI verde verificata:** run ID `49678140346`, sul commit `00454ab8b0c14be801dd05bbc597c4710452ce3e`; tutti e cinque i job hanno completato gli step previsti con esito `success`. Questo risultato vale per quel commit, non per i successivi.

**Mancata assegnazione dei runner GitHub Actions — osservata ripetutamente il 16 dicembre 2026:**

- Run `49685083682`, commit `6537fec0b365cd5b65d8ff6abd53644c30e6165a`: cinque job falliti in circa due secondi.
- Run `49686394480`, commit `1c16396d5239ffbf83ebad6a94ec9b3b9e435481`: cinque job falliti in circa quattro secondi.
- In entrambi i run, tutti i job riportano `runner_id: 0`, nome runner vuoto e `steps: []`: nessun comando CI risulta essere stato eseguito. Il run intermedio `49686345008` sul commit `0f062fc0...` è stato cancellato mentre veniva avviata una nuova esecuzione.

Questi esiti **non dimostrano un errore di compilazione/test né un difetto introdotto dal codice**: l'esecuzione non risulta arrivata a un runner. La causa precisa dell'allocazione mancata non è stata accertata; non attribuirla automaticamente a billing, impostazioni dell'account o codice. Verificare GitHub Actions e ottenere un run completo sul commit corrente prima di considerare verde la PR.

La CI non esegue test UI end-to-end e non verifica installazione, firma di produzione o funzionamento su dispositivi fisici. Il controllo locale Linux descritto qui sotto offre una verifica indipendente del job Linux/WebAssembly, ma non sostituisce i job degli altri sistemi.

### Riprodurre localmente il job Linux + WebAssembly su Kubuntu

Il file `scripts/ci-local.sh` riproduce in locale i passaggi del job **Release builds (Linux + WebAssembly)** di `.github/workflows/ci.yml`, nell'ordine:

1. `cargo test --locked --workspace`;
2. `cargo build --locked --release -p ciao-gui-native`;
3. `cargo build --locked --release -p ciao-gui-web --target wasm32-unknown-unknown`;
4. `trunk build --release` dalla directory `apps/web`.

Prima di eseguirlo servono Rust stable tramite rustup, il target `wasm32-unknown-unknown`, `pkg-config`, i pacchetti di sviluppo Linux usati dal workflow e **Trunk 0.22.2**. Lo script controlla la presenza degli strumenti, del target e della versione Trunk; **non installa pacchetti, non cambia la toolchain e non cancella cache**.

Pacchetti Linux richiesti dal workflow (installali solo se mancanti):

```bash
sudo apt-get update
sudo apt-get install --yes \
  pkg-config \
  libfontconfig1-dev \
  libfreetype6-dev \
  libgl1-mesa-dev \
  libegl1-mesa-dev \
  libvulkan-dev \
  libwayland-dev \
  libx11-dev \
  libx11-xcb-dev \
  libxcb1-dev \
  libxcb-render0-dev \
  libxcb-shape0-dev \
  libxcb-xfixes0-dev \
  libxcursor-dev \
  libxrandr-dev \
  libxi-dev \
  libxinerama-dev \
  libxkbcommon-dev \
  libxkbcommon-x11-dev
rustup target add --toolchain stable wasm32-unknown-unknown
cargo install trunk --locked --version 0.22.2
```

Allineare/installare Trunk solo quando la versione presente non è 0.22.2; in quel caso Cargo potrebbe richiedere `--force` per sostituire una versione già installata. Poi, dalla root del repository:

```bash
bash scripts/ci-local.sh
```

La script salva Cargo e il pacchetto Trunk in `Ciao-GUI-build/ci/cargo` e `Ciao-GUI-build/ci/web-dist`, separati dalle normali directory `linux/` e `web/`. Non avvia l'interfaccia e non esegue test interattivi. Evita di lanciare contemporaneamente più istanze della CI locale sulla stessa directory `ci/cargo`.

Questa riproduzione copre il job Linux + WebAssembly. Il job Android può essere riprodotto separatamente su Linux solo dopo aver predisposto JDK 17, Android SDK (platform 37 e build-tools 37.0.0), NDK 27.2.12479018, target Rust Android e `cargo-apk2`, seguendo gli stessi passaggi in `.github/workflows/ci.yml`. I job Windows richiedono un ambiente Windows; macOS e iOS richiedono macOS/Xcode. Non è possibile certificare questi target eseguendo soltanto la CI su Kubuntu.

## 10. Stato Git e punto esatto di ripresa

Stato verificato il **16 dicembre 2026**, immediatamente prima di questo aggiornamento:

- repository: `Dave2K/Ciao-GUI`;
- branch di lavoro: `refactor/web-todo-shared-actions`;
- PR: [#5 – Centralizza le azioni condivise del To Do Web](https://github.com/Dave2K/Ciao-GUI/pull/5);
- HEAD verificato prima di questo aggiornamento: `1c16396d5239ffbf83ebad6a94ec9b3b9e435481`;
- base `main`: `fc05b9e1baa3105de52cbd352b9f411667e11143`;
- PR aperta, in stato Draft, non integrata; ultimo controllo GitHub: `mergeable: true`, `mergeable_state: unstable`;
- la PR comprendeva 31 commit e 11 file modificati al momento della verifica;
- ultimo run CI verde: `49678140346`, sul commit `00454ab8b0c14be801dd05bbc597c4710452ce3e`;
- i run successivi `49685083682` e `49686394480` sono falliti prima dell'assegnazione dei runner, come descritto nella sezione CI;
- `main` resta ferma al commit `fc05b9e1baa3105de52cbd352b9f411667e11143`.

La PR #5 centralizza le azioni condivise di selezione, espansione e richiesta di eliminazione nella To Do Web e aggiunge test per le decisioni dei comandi. Non cambia il modello dati, lo schema JSON, la persistenza, l'import/export o il livello Native. Lo script `scripts/ci-local.sh` riproduce il job Linux + WebAssembly senza sostituire i job sugli altri sistemi.

**Vincolo operativo: non integrare la PR e non modificare `main` senza approvazione esplicita dell'utente.** Il checkout locale deve essere sincronizzato con `origin/refactor/web-todo-shared-actions` prima di eseguire le nuove verifiche; non assumere che il commit del checkout sia già aggiornato.

## 11. Attività ancora da completare

1. **Eseguire la CI Linux + WebAssembly locale** con `bash scripts/ci-local.sh` sul branch/commit aggiornato; conservare l'esito e i log utili nel registro di lavoro.
2. **Verifica interattiva a cura dell'utente:** provare la To Do Web nelle viste desktop e mobile, incluse creazione, selezione, completamento, eliminazione con conferma, duplicati e persistenza/import-export.
3. Completare la verifica manuale Debug/Release sui target disponibili: Linux, Windows, macOS, Web, Android, iOS Simulator ed eventualmente iPhone fisico. Registrare separatamente i target non disponibili.
4. Risolvere o chiarire l'errore di assegnazione runner GitHub Actions e ottenere una CI verde sul commit HEAD corrente. Il run verde sul commit `00454ab8...` non vale per i commit successivi.
5. Dopo i controlli, eseguire una revisione finale del diff e decidere se la PR può passare da Draft a Ready for review.
6. Solo dopo approvazione esplicita dell'utente, integrare la PR in `main`; dopo l'integrazione verificare il commit risultante e la relativa CI.
7. Prima di dichiarare una versione stabile: revisione dipendenze, documentazione, packaging, firma e strategia di release/tag.

Non considerare il progetto pronto per una release solo perché la CI di compilazione è verde.

## 12. Come riprendere il lavoro in una nuova sessione

Prima di intervenire sul repository:

1. leggere questo README e verificare con GitHub il branch, il commit HEAD, il commit base e lo stato della PR #5; non usare gli SHA storici come se fossero necessariamente correnti;
2. controllare l'ultima CI, distinguendo gli errori di compilazione/test dai job che non hanno mai ricevuto un runner;
3. leggere il diff reale della PR prima di proporre o applicare modifiche;
4. usare SMB per accedere al repository e alla cartella di build condivisa `Ciao-GUI-build` da Kubuntu, Windows e macOS; non proporre VirtIOFS, che è stato disabilitato dopo i problemi documentati;
5. usare `bash scripts/ci-local.sh` per riprodurre il job Linux + WebAssembly, dopo aver verificato i prerequisiti; non confondere questo controllo con la CI multipiattaforma completa;
6. non eseguire `cargo clean` o cancellare cache senza una diagnosi precisa; non eseguire build simultanee nella stessa sottodirectory di `Ciao-GUI-build`;
7. non modificare `main`, non integrare PR e non creare release/tag senza richiesta e approvazione esplicite;
8. mantenere nel README sintomi, cause dimostrate, workaround, stato e istruzioni per evitare di ripetere problemi già riscontrati; distinguere sempre fatti verificati da ipotesi e prove ancora da eseguire.

Il README è la memoria tecnica persistente del progetto, ma non sostituisce la verifica dei dati dinamici di GitHub e dell'ambiente effettivamente disponibile. Aggiornare le sezioni di stato quando una verifica viene eseguita, non prima.

Il README descrive lo stato al momento dell'ultimo aggiornamento, non sostituisce la verifica del repository e dei workflow correnti.
