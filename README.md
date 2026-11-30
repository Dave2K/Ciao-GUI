# Ciao-GUI

Un'applicazione Rust con due schermate selezionabili: **Ciao**, che chiede il nome e mostra un saluto, e **Indovina un numero**, un gioco a tentativi.

Il progetto sperimenta un'architettura con **logica applicativa condivisa in Rust** e due interfacce grafiche specializzate:

- **Applicazioni native:** Slint, per Linux, Windows, macOS, Android e iOS.
- **Applicazione Web:** Leptos, compilato in WebAssembly per essere eseguito nel browser.

## Funzionalità

La schermata predefinita **Ciao** propone un campo in cui inserire il nome e un pulsante **Saluta**. Premendolo, viene mostrato il messaggio:

```text
Ciao Davide!
```

La funzione che genera il messaggio è implementata una sola volta nel crate condiviso `ciao-core`. Le interfacce Slint e Leptos la richiamano entrambe.

Se il campo è vuoto o contiene soltanto spazi, viene mostrato l'invito a inserire il nome.

Dal menu a discesa si può passare a **Indovina un numero**: il programma sceglie un numero casuale da 1 a 100, indica se il tentativo è troppo piccolo o troppo grande e avvia automaticamente una nuova partita dopo ogni vittoria.

## Log diagnostici dell'applicazione nativa

L'applicazione nativa registra gli eventi con i livelli INFO, DEBUG, WARN ed ERROR. Ogni riga include un timestamp Unix con precisione al millisecondo.

I messaggi vengono inviati contemporaneamente al terminale e a un file nuovo per ogni avvio. Su Linux desktop, con la configurazione Cargo del repository, i file si trovano in:

`Ciao-GUI-build/linux/desktop/logs/`

Il percorso predefinito è calcolato a partire dalla posizione dell'eseguibile. La variabile d'ambiente `CIAO_GUI_LOG_DIR` permette di scegliere una directory diversa.

I log registrano l'avvio, la creazione della finestra, gli eventi dell'interfaccia, gli errori e i panic con backtrace. Il testo inserito dall'utente non viene registrato.

## Struttura del progetto

```text
Ciao-GUI/
├── Cargo.toml
├── README.md
├── scripts/             # Script di supporto per l'ambiente di sviluppo
├── crates/
│   └── ciao-core/       # Logica Rust condivisa e relativi test
└── apps/
    ├── native/          # Interfaccia Slint per le applicazioni native
    │   ├── build.rs
    │   ├── src/
    │   └── ui/
    └── web/             # Interfaccia Web realizzata con Leptos
        ├── index.html
        ├── style.css
        └── src/
```

## Sviluppo dell'applicazione nativa con Slint

L'interfaccia nativa è condivisa tra Linux, macOS, Windows, Android e iOS. Per ogni sistema operativo il repository fornisce un unico script con convenzione **build-run**: verifica l'ambiente, compila e avvia l'applicazione.

Gli script possono essere eseguiti dalla root del repository oppure indicando il loro percorso da un'altra directory. Per ora la compilazione usa direttamente la modalità Release, senza menu Debug/Release.

| Piattaforma | Comando |
|---|---|
| Linux desktop | `bash scripts/linux-build-run.sh` |
| macOS desktop | `bash scripts/macos-build-run.sh` |
| Windows desktop | `pwsh -NoProfile -File .\scripts\windows-build-run.ps1` |
| iPhone/iPad | `bash scripts/iphone-build-run.sh` |
| Android | `bash scripts/android-build-run.sh` |

Gli script per **iPhone/iPad** e **Android** chiedono se utilizzare un simulatore/emulatore oppure un dispositivo reale. Se sono collegati più dispositivi, consentono di scegliere quello da utilizzare.

### Preparazione delle directory di build

I sorgenti restano nel repository condiviso; le compilazioni vengono scritte nella cartella sorella `Ciao-GUI-build`, suddivisa per sistema operativo. Prima del primo utilizzo di Cargo/rust-analyzer su Windows o macOS, eseguire una volta lo script corrispondente:

- Linux e macOS: `bash scripts/prepare-build.sh`
- Windows: `pwsh -NoProfile -File .\scripts\prepare-build.ps1`

Gli script creano la struttura `Ciao-GUI-build/{linux,windows,macos}` e generano `.cargo/config.toml` locale con il percorso della piattaforma corrente. Il file `.cargo/config.toml` è escluso da Git: contiene un percorso specifico della macchina e non viene condiviso tra le VM.

Su Linux, `scripts/linux-setup-codelldb.sh` richiama automaticamente `prepare-build.sh`, quindi non occorre eseguirlo separatamente prima della configurazione del debugger.

### Avvio con F5 in VS Code (Linux)

Prima del primo avvio del debugger su Ubuntu/Kubuntu 26.04 o 26.10, eseguire:

```sh
bash scripts/linux-setup-codelldb.sh
```

Lo script configura Cargo per usare `../Ciao-GUI-build/linux`, installa `lldb-server` 23 dal repository ufficiale LLVM, verifica l'impronta della chiave di firma e imposta il server nella configurazione locale di questo workspace VS Code. Se trova ancora una vecchia cartella `target` nella root del repository, si ferma e chiede di rimuoverla: non la sposta né la cancella automaticamente. Per Ubuntu 26.10, poiché apt.llvm.org non pubblica ancora un feed Stonking, usa il feed Resolute (26.04) esclusivamente per LLDB 23; APT non è autorizzato a rimuovere pacchetti e lo script si ferma se `/etc/lldb/lldbinit` è già gestito da un altro pacchetto. La configurazione locale viene esclusa da Git: non modifica i file condivisi e non interferisce con Windows o macOS. Questa soluzione aggira una regressione segnalata nel server LLDB 22, per la quale il processo può restare bloccato dopo la ripresa del debugger: https://github.com/vadimcn/codelldb/issues/1424. Al termine, ricaricare la finestra di VS Code e usare F5.

### Anteprima grafica in VS Code

L'estensione **Slint for Visual Studio Code** offre una Live Preview dei file `.slint`: mentre si modifica l'interfaccia, l'anteprima si aggiorna automaticamente, senza dover ricompilare e riavviare l'applicazione.

Per usarla:

1. Aprire il progetto in VS Code.
2. Aprire il file `apps/native/ui/main.slint`.
3. Aprire la Command Palette (`Ctrl+Shift+P` su Windows/Linux, `Cmd+Shift+P` su macOS).
4. Eseguire il comando **Slint: Show Preview**.

L'estensione fornisce anche evidenziazione della sintassi, completamento e diagnostica per i file Slint.

È disponibile anche **SlintPad**, un editor online per provare la sintassi Slint senza configurare un progetto locale: https://slintpad.com/

## Sviluppo dell'applicazione Web con Leptos

La versione Web usa Leptos in modalità client-side rendering (CSR) e viene compilata in WebAssembly.

Installare una volta il target WebAssembly:

```sh
rustup target add wasm32-unknown-unknown
```

Installare Trunk:

```sh
cargo install trunk
```

Eseguire lo script dedicato:

```sh
bash scripts/web-build-run.sh
```

Lo script Web mantiene per ora il menu Debug/Release: Debug avvia `trunk serve --open`; Release genera i file ottimizzati con `trunk build --release`. La semplificazione alla sola Release verrà applicata anche a questo script quando passeremo al target Web.

I file statici generati vengono scritti in `Ciao-GUI-build/linux/web-dist/`, fuori dal repository condiviso.

## Test della logica condivisa

Dalla cartella principale del repository:

```sh
cargo test -p ciao-core
```

I test verificano il saluto, la rimozione degli spazi superflui e il comportamento quando il nome non è stato inserito.

## Script build-run e requisiti delle piattaforme

### Linux, macOS e Windows

Lo script Linux compila direttamente la Release con `cargo build --release` e avvia l'eseguibile risultante. Gli script per gli altri sistemi verranno uniformati progressivamente alla stessa convenzione. Gli output vengono salvati nella directory della piattaforma, senza creare `target/` nel repository:

- Linux: `scripts/linux-build-run.sh`
- macOS: `scripts/macos-build-run.sh`
- Windows: `scripts/windows-build-run.ps1`

È necessario avere Rust e Cargo installati e configurati per la piattaforma. Su Windows è richiesto PowerShell 7.6 o superiore (`pwsh`); Windows PowerShell 5.1 non è supportato dagli script del progetto. Installazione con WinGet:

```powershell
winget install --id Microsoft.PowerShell --source winget
```

PowerShell 7 viene installato accanto a Windows PowerShell 5.1. In VS Code selezionare PowerShell 7 come profilo predefinito del terminale integrato.

### Android

La versione Android usa `NativeActivity` e `cargo-apk2`; non richiede un progetto Gradle separato per il client Rust.

Requisiti:

- Android SDK e Platform Tools (`adb`);
- Android NDK r30 o superiore;
- JDK 17;
- `cargo-apk2` (`cargo install --locked cargo-apk2 --version 1.5.0`);
- target Rust corrispondente all'ABI del dispositivo.

Eseguire lo script:

```sh
bash scripts/android-build-run.sh
```

Lo script compila esclusivamente in **Release**, chiede se utilizzare un emulatore oppure un dispositivo USB, rileva l'ABI Android e seleziona il target Rust corrispondente (ARM64, x86_64, ARMv7 o x86). Se non trova un emulatore già avviato, avvia quello indicato da `ANDROID_AVD_NAME` oppure, in assenza della variabile, `Medium_Phone_API_37.0`. Installa l'APK appena compilato e avvia l'Activity dell'app.

Per la firma locale Release usa `~/.android/debug.keystore`; se non esiste, lo script lo genera con la chiave di sviluppo standard. È possibile indicare un keystore diverso tramite `CARGO_APK_RELEASE_KEYSTORE` e `CARGO_APK_RELEASE_KEYSTORE_PASSWORD`. Questa firma è destinata ai test locali: per distribuire l'app occorre usare una chiave Release dedicata e conservarne le credenziali fuori dal repository.

Percorsi personalizzabili:

- `ANDROID_HOME` / `ANDROID_SDK_ROOT`: Android SDK (predefinito `~/Android/Sdk`);
- `ANDROID_NDK_ROOT` / `NDK_HOME`: Android NDK;
- `JAVA_HOME`: JDK;
- `ANDROID_AVD_NAME`: nome dell'emulatore da avviare;
- `CIAO_BUILD_ROOT`: directory radice degli artefatti (predefinita `~/source/_build_targets/Ciao-GUI`);
- `CARGO_TARGET_DIR`: directory Cargo Android (predefinita `$CIAO_BUILD_ROOT/android`).

### iPhone e iPad

La versione iOS utilizza Xcode, XcodeGen e il sistema di firma Apple per i dispositivi fisici.

Lo script `scripts/iphone-build-run.sh` chiede con menu numerici la modalità (`1) Debug`, `2) Release`) e poi la destinazione (`1) Simulatore`, `2) iPhone/iPad reale`). La scelta imposta la configurazione corrispondente di Xcode. Nel primo caso usa `simctl`; nel secondo firma la build con il certificato Apple Development configurato in Xcode e prova a installarla/avviarla tramite CoreDevice. Se il dispositivo non è gestibile da CoreDevice, prepara un IPA e indica l'installazione manuale da Xcode.

Il progetto Xcode già generato non viene rigenerato automaticamente: così si conserva la configurazione locale di firma. Se il progetto non esiste ancora, lo script lo genera da `apps/native/ios/project.yml`.

È possibile specificare direttamente il simulatore con `IOS_SIMULATOR_UDID` o il dispositivo con `IOS_DEVICE_NAME`. La configurazione della firma può essere indicata con `IOS_DEVELOPMENT_TEAM`.

### Destinazione degli artefatti

La struttura è la stessa su tutte le VM, accanto al repository:

```text
My_Workspace/repos/
├── Ciao-GUI/
└── Ciao-GUI-build/
    ├── linux/
    ├── windows/
    └── macos/
```

- **Linux desktop:** `Ciao-GUI-build/linux/`
- **Android:** `~/source/_build_targets/Ciao-GUI/android/`
- **Windows desktop:** `Ciao-GUI-build/windows/`
- **macOS desktop e iOS:** `Ciao-GUI-build/macos/`

Cargo organizza all'interno di ciascuna directory gli artefatti per target Rust e profilo (`debug` e `release`). Android usa una radice separata in `_build_targets`, come richiesto per tenere distinti i prodotti di compilazione dai sorgenti; il percorso è personalizzabile con `CIAO_BUILD_ROOT` o `CARGO_TARGET_DIR`. Gli script iOS riutilizzano la directory macOS. DerivedData, log e pacchetti Xcode restano sotto `Ciao-GUI-build/macos/`. L'output Web di Trunk è `Ciao-GUI-build/linux/web-dist/`.

La variabile `CARGO_TARGET_DIR` può essere usata per personalizzare la directory degli artefatti. Non aggiungere al repository le cartelle di build locali.

## Estensioni VS Code consigliate

Il repository suggerisce queste estensioni:

- **rust-analyzer:** supporto al linguaggio Rust.
- **Slint:** supporto ai file `.slint`, inclusa l'anteprima grafica.

## Licenza Slint

Prima di distribuire applicazioni proprietarie basate su Slint, verificare le condizioni e le opzioni di licenza aggiornate sul sito ufficiale: https://slint.dev/pricing/
