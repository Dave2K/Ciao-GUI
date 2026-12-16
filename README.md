# Ciao-GUI

Ciao-GUI è un'applicazione multipiattaforma sviluppata in Rust. Il progetto comprende un'interfaccia nativa basata su Slint e un'interfaccia Web basata su Leptos/WebAssembly. La logica di dominio, i messaggi e i dati condivisi sono organizzati in crate separati per ridurre la duplicazione e mantenere coerenti le funzionalità tra le piattaforme.

Questo README è il punto d'ingresso del progetto: descrive cosa contiene il repository, le sue parti principali, il modello generale di sviluppo e dove trovare le informazioni operative. I dettagli completi e le procedure specifiche sono raccolti nella directory [`docs/`](docs/README.md).

## Obiettivi e piattaforme

Il progetto è organizzato per poter sviluppare e verificare le applicazioni nei rispettivi ambienti:

| Piattaforma | Implementazione | Ambiente di build previsto |
|---|---|---|
| Linux desktop | Native / Slint | Kubuntu |
| Windows desktop | Native / Slint | VM Windows |
| macOS desktop | Native / Slint | VM macOS |
| Android | Native / Slint | Kubuntu con Android SDK/NDK |
| iOS | Native / Slint | macOS con Xcode |
| Web | Leptos / WebAssembly | Ambiente con Rust, target WASM e Trunk |

Le VM Windows e macOS sono ambienti di compilazione e test, non destinazioni per spostare stabilmente il progetto o i suoi artefatti fuori dall'area di lavoro condivisa. La configurazione concreta dei volumi e dei percorsi è descritta nella documentazione di gestione dei file.

## Funzionalità applicative

Le funzionalità presenti nel progetto comprendono:

- **Ciao**: raccolta e normalizzazione del nome e presentazione del saluto.
- **Indovinello**: gioco numerico con validazione dell'input, conteggio dei tentativi e avvio di una nuova partita dopo la vittoria.
- **To Do**: gruppi e attività, completamento/riapertura, eliminazione, importazione ed esportazione di un archivio JSON.
- **Localizzazione**: catalogo centralizzato dei messaggi; la lingua attualmente configurata è italiano (`it-IT`).

La persistenza To Do è locale alla piattaforma: directory dati dell'applicazione nelle versioni native e IndexedDB nel browser. I dati non vengono sincronizzati automaticamente tra dispositivi. I dettagli del formato e dei comportamenti sono documentati in [`docs/application/`](docs/README.md#applicazione-e-dati).

## Architettura del repository

La radice è un workspace Cargo (resolver 2, Rust edition 2024). I membri dichiarati nel `Cargo.toml` sono:

| Percorso | Package | Responsabilità |
|---|---|---|
| `crates/ciao-core` | `ciao-core` | Modelli, regole di dominio, validazione e gestione dei dati condivisi; non contiene testi specifici dell'interfaccia. |
| `crates/ciao-i18n` | `ciao-i18n` | Catalogo dei messaggi e lingua predefinita, condivisi tra Native e Web. |
| `apps/native` | `ciao-gui-native` | Applicazione nativa Slint per desktop e dispositivi mobili. |
| `apps/web` | `ciao-gui-web` | Applicazione Web Leptos con rendering CSR e target WebAssembly. |

La root contiene inoltre:

- `crates/robius-android-env`: patch locale del crate usato per adattare l'accesso all'ambiente Android.
- `apps/shared`: risorse condivise utilizzate dalle interfacce.
- `scripts/`: procedure di build, avvio e preparazione delle directory.
- `.vscode/`: task, configurazioni di debug e raccomandazioni per le estensioni.
- `.cargo/config.toml`: destinazione Cargo predefinita esterna al repository.

Per il dettaglio dei flussi tra interfaccia, crate di dominio e localizzazione consultare [Architettura](docs/README.md#architettura).

## Repository sorgente e directory di build

Il progetto distingue deliberatamente i sorgenti dagli artefatti generati:

- **`Ciao-GUI/`** è il repository Git: contiene codice, risorse, configurazioni, script e documentazione.
- **`Ciao-GUI-build/`** è una directory sorella esterna al repository: contiene output Cargo, distribuzioni Trunk, artefatti Android e dati di build Xcode.

La directory di build è esterna per evitare di versionare artefatti generati e per consentire agli ambienti di sviluppo di lavorare sui sorgenti condivisi mantenendo gli output nell'area di lavoro condivisa. Non è una seconda copia dei sorgenti e non deve essere trattata come un repository Git.

La configurazione attualmente presente nel repository imposta:

- Cargo diretto: `../Ciao-GUI-build/cargo` tramite `.cargo/config.toml`.
- Build desktop lanciate dalle task/script: `Ciao-GUI-build/linux`, `macos` o `windows`.
- Android: `Ciao-GUI-build/android`.
- iOS: `Ciao-GUI-build/ios/cargo` per Cargo e `Ciao-GUI-build/ios/xcode` per DerivedData.
- Web: al momento le task e lo script configurano la directory comune `Ciao-GUI-build/web` e la distribuzione Trunk in `web/dist`.

**Nota importante sul Web:** la configurazione presente nel repository non separa ancora gli artefatti Web per sistema operativo. È stata riscontrata un'interferenza durante build eseguite da ambienti diversi sulla stessa directory condivisa; su Windows è comparso un errore di accesso negato durante la scrittura di un artefatto Cargo WebAssembly e su macOS Trunk ha incontrato file AppleDouble `._*` durante l'applicazione della distribuzione. La separazione futura in sottodirectory per sistema operativo è una modifica pianificata, non ancora applicata. Non assumere che la cartella Web sia già stata pulita o riorganizzata.

Gli script `prepare-build.sh` e `prepare-build.ps1` creano le directory previste senza spostare i sorgenti. Non sono script di pulizia. Non cancellare manualmente directory della build mentre Cargo, Trunk o Xcode sono in esecuzione.

Per percorsi effettivi, volumi condivisi, variabili d'ambiente, regole di pulizia e cronologia dei problemi consultare [Gestione dei file e degli artefatti](docs/README.md#gestione-dei-file-e-degli-artefatti).

## Build, esecuzione e test

Le procedure automatizzate sono mantenute negli script e nelle task del workspace:

- Desktop: `scripts/linuxOS-run.sh`, `scripts/macOS-run.sh`, `scripts/windowsOS-run.ps1`.
- Web: `scripts/webOS-run.sh`, che avvia Trunk e il server locale sulla porta 8080.
- Android: `scripts/androidOS-run.sh`, che seleziona dispositivo/emulatore, compila, installa e avvia l'app.
- iOS: `scripts/iOS-run.sh`, che usa Xcode per compilare e installare su simulatore o iPhone; il flusso Debug affida l'avvio e i breakpoint a Xcode/LLDB.
- Preparazione directory: `scripts/prepare-build.sh` e `scripts/prepare-build.ps1`.

In VS Code, le task e le configurazioni di debug sono definite in `.vscode/tasks.json` e `.vscode/launch.json`. Tra le verifiche disponibili nel file attuale ci sono i test di `ciao-core`, il check Native e il check WebAssembly; la task aggregata di modularizzazione li esegue in sequenza. Queste definizioni vanno sempre verificate nel file prima di eseguire o documentare una procedura, perché possono cambiare.

Esempi di comandi Cargo dalla root:

```sh
cargo test -p ciao-core
cargo check -p ciao-gui-native
cargo check -p ciao-gui-web --target wasm32-unknown-unknown
```

I comandi diretti rispettano `.cargo/config.toml`, salvo override di `CARGO_TARGET_DIR`. Per compilazioni e avvii multipiattaforma preferire gli script o le task, che selezionano la directory di output prevista per il sistema.

Build, check, test e avvio sono operazioni diverse: un `cargo check` non produce necessariamente un eseguibile installabile e il superamento dei test di `ciao-core` non dimostra da solo il corretto funzionamento di tutte le interfacce. La matrice di verifica per piattaforma sarà descritta nella guida dedicata.

## Documentazione

La documentazione è progettata come riferimento autonomo per sviluppatori e strumenti AI: deve permettere di ricostruire architettura, percorsi, procedure, decisioni e problemi senza dipendere dalla memoria delle conversazioni.

L'indice [`docs/README.md`](docs/README.md) spiega lo scopo dei singoli documenti e organizza le guide per argomento:

- **Architettura**: struttura del workspace, crate, moduli, dipendenze e flussi applicativi.
- **Gestione dei file e degli artefatti**: rapporto tra repository e directory di build, volumi condivisi, percorsi per OS, output e regole di manutenzione.
- **Ambienti e strumenti**: Kubuntu, VM Windows e macOS, toolchain, SDK e prerequisiti.
- **Build e test**: script, task VS Code, Debug/Release, CI locali e matrice delle verifiche.
- **Piattaforme**: procedure e particolarità Linux, Windows, macOS, Android, iOS e Web.
- **Applicazione**: funzionalità, persistenza, formato dei dati e localizzazione.
- **Diagnostica**: errori osservati, cause dimostrate, ipotesi, soluzioni e problemi aperti.
- **Decisioni**: vincoli e motivazioni delle scelte progettuali.

I documenti specialistici verranno completati progressivamente. Finché una guida non è presente, il file sorgente o la configurazione effettiva resta il riferimento per il comportamento corrente.

## Regole di manutenzione

1. Il codice e le configurazioni del ramo di lavoro sono la fonte dello stato implementato; la documentazione non deve descrivere come completata una modifica soltanto pianificata.
2. Ogni modifica a script, task, percorsi, dipendenze, formati dati o comportamento applicativo richiede l'aggiornamento della documentazione interessata.
3. Distinguere sempre fatti verificati, configurazione presente, problemi osservati, cause confermate, ipotesi e interventi pianificati.
4. Non spostare build o cache su dischi locali per comodità senza una decisione esplicita: l'area di lavoro condivisa è parte del modello operativo del progetto.
5. Non cancellare artefatti o directory condivise senza aver verificato che nessun processo di build sia attivo e che il percorso da eliminare sia quello corretto.
6. Non introdurre branch, commit, push o modifiche automatiche al repository come parte di una semplice procedura di verifica senza che il flusso di lavoro lo richieda.

## Stato della documentazione

Questo README definisce la panoramica generale e l'indice documentale. Le guide specialistiche indicate in `docs/README.md` sono da completare e verificare rispetto ai file effettivi del repository e agli ambienti in uso.
