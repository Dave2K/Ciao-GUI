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

Dalla cartella principale del repository, la versione desktop può essere compilata e avviata con:

```sh
cargo run -p ciao-gui-native
```

### Avvio con F5 in VS Code (Linux)

Il repository include una configurazione di debug per la versione desktop Linux. Installare le estensioni consigliate (`rust-analyzer`, `Slint` e `CodeLLDB`), aprire il progetto in VS Code e premere **F5** scegliendo **Ciao-GUI (Linux desktop)**.

F5 esegue `cargo run -p ciao-gui-native`: compila il programma se necessario e avvia la finestra, con supporto ai breakpoint Rust. Gli artefatti sono salvati in `~/source/linux/Ciao-GUI`.

Questa configurazione F5 riguarda la versione desktop Linux. Per compilare, installare e avviare l'app Android si continua a usare `cargo apk2 run` come descritto nella sezione Android.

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

Avviare il server di sviluppo:

```sh
cd apps/web
trunk serve --open
```

Per generare la versione Web da pubblicare:

```sh
trunk build --release
```

I file statici generati vengono scritti in `apps/web/dist/`.

## Test della logica condivisa

Dalla cartella principale del repository:

```sh
cargo test -p ciao-core
```

I test verificano il saluto, la rimozione degli spazi superflui e il comportamento quando il nome non è stato inserito.

## Separazione delle compilazioni per sistema operativo

I sorgenti restano nel repository condiviso. Gli artefatti generati da Cargo devono essere salvati fuori dal repository, in una cartella locale del sistema che effettua la compilazione.

Destinazioni previste:

- **Linux:** `~/source/linux/Ciao-GUI`
- **Windows:** `%USERPROFILE%\source\windows\Ciao-GUI`
- **macOS:** `~/source/macos/Ciao-GUI`

La variabile d'ambiente `CARGO_TARGET_DIR` permette di impostare la directory degli artefatti. La configurazione specifica di ciascun sistema deve rimanere locale e non essere aggiunta al repository.

Anche gli output Web generati (`apps/web/dist/`) non devono essere inclusi nel repository.

## Android e iOS

La stessa applicazione Slint costituisce la base per le versioni mobili. La configurazione Android usa `NativeActivity` e `cargo-apk2`: non richiede un progetto Gradle separato per il nostro client Rust.

### Requisiti Android

- Android SDK e Platform Tools (`adb`).
- Android NDK r30 o superiore.
- JDK 17 per la conversione DEX con la versione di D8 inclusa nel Build Tools installato.
- Target Rust corrispondente all'architettura scelta.

Per il nostro emulatore x86_64 sono già previsti i target `x86_64-linux-android` e, per i dispositivi ARM64, `aarch64-linux-android`.

Configurare l'ambiente (adattare il percorso del NDK alla versione installata):

```sh
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
```

Installare una volta il programma di packaging:

```sh
cargo install --locked cargo-apk2
```

### Compilare, installare e avviare Android

Dalla cartella principale del repository, usare lo script del progetto:

```sh
bash scripts/android-build-install.sh
```

Lo script:
1. verifica SDK, NDK, JDK 17, target Rust e presenza della foto dell'interfaccia;
2. compila l'APK con `cargo apk2 build --target x86_64-linux-android --lib`;
3. controlla lo smartphone virtuale `Medium_Phone_API_37.0` e attende che Android abbia completato l'avvio;
4. installa o aggiorna l'APK;
5. richiama `scripts/android-run.sh` per riattivare lo schermo e aprire Ciao-GUI.

Gli artefatti Cargo vengono salvati fuori dal repository in `~/source/linux/Ciao-GUI`. Non occorre copiare ogni volta comandi lunghi nel terminale.

### Riaprire l'app senza ricompilare

Quando l'APK è già installato e non ci sono nuove modifiche da compilare, dalla cartella principale eseguire:

```sh
bash scripts/android-run.sh
```

Questo script avvia lo smartphone virtuale se necessario, attende il completamento dell'avvio di Android, riattiva lo schermo e porta Ciao-GUI in primo piano. Non compila e non reinstalla l'applicazione.

Per compilare per un dispositivo Android ARM64, modificare il target nello script da `x86_64-linux-android` a `aarch64-linux-android` e utilizzare un dispositivo ARM64.

### iOS

La versione iOS utilizzerà la stessa interfaccia Slint e la stessa logica Rust. La preparazione dei target Rust iOS, del packaging e della firma sarà configurata successivamente con Xcode sul Mac.

## Estensioni VS Code consigliate

Il repository suggerisce queste estensioni:

- **rust-analyzer:** supporto al linguaggio Rust.
- **Slint:** supporto ai file `.slint`, inclusa l'anteprima grafica.

## Licenza Slint

Prima di distribuire applicazioni proprietarie basate su Slint, verificare le condizioni e le opzioni di licenza aggiornate sul sito ufficiale: https://slint.dev/pricing/
