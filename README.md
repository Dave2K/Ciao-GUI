# Ciao-GUI

Una semplice applicazione Rust che chiede il nome dell'utente e mostra un messaggio di saluto.

Il progetto sperimenta un'architettura con **logica applicativa condivisa in Rust** e due interfacce grafiche specializzate:

- **Applicazioni native:** Slint, per Linux, Windows, macOS, Android e iOS.
- **Applicazione Web:** Leptos, compilato in WebAssembly per essere eseguito nel browser.

## Funzionalità

L'interfaccia propone un campo in cui inserire il nome e un pulsante **Saluta**. Premendolo, viene mostrato il messaggio:

```text
Ciao Davide!
```

La funzione che genera il messaggio è implementata una sola volta nel crate condiviso `ciao-core`. Le interfacce Slint e Leptos la richiamano entrambe.

Se il campo è vuoto o contiene soltanto spazi, viene mostrato l'invito a inserire il nome.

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

Gli script possono essere eseguiti dalla root del repository oppure indicando il loro percorso da un'altra directory. Tutti i menu usano la stessa modalità: inserisci il numero dell'opzione e premi **Invio**. Per la compilazione: `1) Debug`, `2) Release`.

| Piattaforma | Comando |
|---|---|
| Linux desktop | `bash scripts/linux-build-run.sh` |
| macOS desktop | `bash scripts/macos-build-run.sh` |
| Windows desktop | `powershell -ExecutionPolicy Bypass -File scripts/windows-build-run.ps1` |
| iPhone/iPad | `bash scripts/iphone-build-run.sh` |
| Android | `bash scripts/android-build-run.sh` |

Gli script per **iPhone/iPad** e **Android** chiedono se utilizzare un simulatore/emulatore oppure un dispositivo reale. Se sono collegati più dispositivi, consentono di scegliere quello da utilizzare.

### Avvio con F5 in VS Code (Linux)

Prima del primo avvio del debugger su Ubuntu/Kubuntu 26.04 o 26.10, eseguire una sola volta:

```sh
bash scripts/linux-setup-codelldb.sh
```

Lo script configura anche `.cargo/config.toml` locale per indirizzare le compilazioni Cargo predefinite di Linux desktop (incluso rust-analyzer e i comandi `cargo` lanciati direttamente) in `~/source/linux/Ciao-GUI`, evitando che la cartella `target` cresca dentro il repository condiviso. Se trova una vecchia `target` nella root del repository, la sposta senza cancellarla in `~/source/linux/Ciao-GUI-target-archivio-...` (area dedicata agli artefatti Linux di questo progetto) tramite rinomina sullo stesso filesystem. Il file `.cargo/config.toml` è escluso da Git perché contiene il percorso locale della macchina.

Lo script installa inoltre `lldb-server` 23 dal repository ufficiale LLVM, verifica l'impronta della chiave di firma e imposta il server nella configurazione locale di questo workspace VS Code. Per Ubuntu 26.10, poiché apt.llvm.org non pubblica ancora un feed Stonking, usa il feed Resolute (26.04) esclusivamente per LLDB 23; APT non è autorizzato a rimuovere pacchetti e lo script si ferma se `/etc/lldb/lldbinit` è già gestito da un altro pacchetto. La configurazione locale viene esclusa da Git: non modifica i file condivisi e non interferisce con Windows o macOS. Questa soluzione aggira una regressione segnalata nel server LLDB 22, per la quale il processo può restare bloccato dopo la ripresa del debugger: https://github.com/vadimcn/codelldb/issues/1424. Al termine, ricaricare la finestra di VS Code e usare F5.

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

Compare lo stesso menu numerico: `1) Debug`, `2) Release`. Debug avvia `trunk serve --open`; Release genera i file ottimizzati con `trunk build --release`.

I file statici generati vengono scritti in `apps/web/dist/`.

## Test della logica condivisa

Dalla cartella principale del repository:

```sh
cargo test -p ciao-core
```

I test verificano il saluto, la rimozione degli spazi superflui e il comportamento quando il nome non è stato inserito.

## Script build-run e requisiti delle piattaforme

### Linux, macOS e Windows

Gli script desktop chiedono la modalità nel menu: Debug usa `cargo run`, Release usa `cargo run --release`:

- Linux: `scripts/linux-build-run.sh`
- macOS: `scripts/macos-build-run.sh`
- Windows: `scripts/windows-build-run.ps1`

È necessario avere Rust e Cargo installati e configurati per la piattaforma.

### Android

La versione Android usa `NativeActivity` e `cargo-apk2`; non richiede un progetto Gradle separato per il client Rust.

Requisiti:

- Android SDK e Platform Tools (`adb`);
- Android NDK r30 o superiore;
- JDK 17;
- ImageMagick;
- `cargo-apk2` (`cargo install --locked cargo-apk2 --version 1.5.0`);
- target Rust corrispondente all'ABI del dispositivo.

Lo script `scripts/android-build-run.sh` chiede prima la modalità (`1) Debug`, `2) Release`) e poi la destinazione (`1) Emulatore`, `2) Dispositivo USB`). Installa l'APK prodotto nella modalità selezionata, senza confonderlo con un APK di una build precedente. Dopo l'avvio controlla che l'Activity resti in primo piano e, in caso contrario, mostra automaticamente logcat e lo storico delle uscite Android. Per l'installazione locale, la Release usa per impostazione predefinita `~/.android/debug.keystore`; per distribuire l'app occorre configurare un keystore Release dedicato tramite `CARGO_APK_RELEASE_KEYSTORE` e `CARGO_APK_RELEASE_KEYSTORE_PASSWORD`. Rileva l'ABI e seleziona il target Rust corrispondente (ARM64, x86_64, ARMv7 o x86). Per l'emulatore predefinito usa `Medium_Phone_API_37.0`.

Le variabili `ANDROID_HOME`, `ANDROID_NDK_ROOT`, `JAVA_HOME`, `ANDROID_AVD_NAME` e `ANDROID_BUILD_TOOLS_VERSION` permettono di personalizzare i percorsi e l'AVD.

### iPhone e iPad

La versione iOS utilizza Xcode, XcodeGen e il sistema di firma Apple per i dispositivi fisici.

Lo script `scripts/iphone-build-run.sh` chiede con menu numerici la modalità (`1) Debug`, `2) Release`) e poi la destinazione (`1) Simulatore`, `2) iPhone/iPad reale`). La scelta imposta la configurazione corrispondente di Xcode. Nel primo caso usa `simctl`; nel secondo firma la build con il certificato Apple Development configurato in Xcode e prova a installarla/avviarla tramite CoreDevice. Se il dispositivo non è gestibile da CoreDevice, prepara un IPA e indica l'installazione manuale da Xcode.

Il progetto Xcode già generato non viene rigenerato automaticamente: così si conserva la configurazione locale di firma. Se il progetto non esiste ancora, lo script lo genera da `apps/native/ios/project.yml`.

È possibile specificare direttamente il simulatore con `IOS_SIMULATOR_UDID` o il dispositivo con `IOS_DEVICE_NAME`. La configurazione della firma può essere indicata con `IOS_DEVELOPMENT_TEAM`.

### Destinazione degli artefatti

I sorgenti restano nel repository condiviso. Gli artefatti generati da Cargo e Xcode rimangono in directory locali, separate per piattaforma:

- **Linux desktop:** `~/source/linux/Ciao-GUI`\n- **Android:** `~/source/android/Ciao-GUI`
- **macOS e iOS:** `~/source/macos/Ciao-GUI`
- **Windows:** `%USERPROFILE%\source\windows\Ciao-GUI`

La variabile `CARGO_TARGET_DIR` può essere usata per personalizzare la directory degli artefatti. Non aggiungere al repository le cartelle di build locali.

Gli output Web generati (`apps/web/dist/`) non devono essere inclusi nel repository.

## Estensioni VS Code consigliate

Il repository suggerisce queste estensioni:

- **rust-analyzer:** supporto al linguaggio Rust.
- **Slint:** supporto ai file `.slint`, inclusa l'anteprima grafica.

## Licenza Slint

Prima di distribuire applicazioni proprietarie basate su Slint, verificare le condizioni e le opzioni di licenza aggiornate sul sito ufficiale: https://slint.dev/pricing/
