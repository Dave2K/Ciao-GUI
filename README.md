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

Dalla cartella principale del repository:

```sh
cargo run -p ciao-gui-native
```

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
- Java JDK (è utilizzabile quello incluso in Android Studio).
- Target Rust corrispondente all'architettura scelta.

Per il nostro emulatore x86_64 sono già previsti i target `x86_64-linux-android` e, per i dispositivi ARM64, `aarch64-linux-android`.

Impostare le variabili d'ambiente (adattare il percorso del NDK alla versione installata):

```sh
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export JAVA_HOME="/opt/android-studio/jbr"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
```

Installare il programma di packaging:

```sh
cargo install --locked cargo-apk2
```

Avviare l'emulatore Android da Android Studio oppure da terminale. Per il dispositivo x86_64 configurato su Kubuntu:

```sh
"$ANDROID_HOME/emulator/emulator" -avd Medium_Phone_API_37.0
```

Dalla cartella `apps/native`, costruire, installare e avviare l'applicazione sull'emulatore:

```sh
cargo apk2 run --target x86_64-linux-android --lib
```

Per uno smartphone Android ARM64, usare il target `aarch64-linux-android`.

Gli artefatti Cargo devono rimanere fuori dal repository, impostando `CARGO_TARGET_DIR` su una directory locale del sistema host.

### iOS

La versione iOS utilizzerà la stessa interfaccia Slint e la stessa logica Rust. La preparazione dei target Rust iOS, del packaging e della firma sarà configurata successivamente con Xcode sul Mac.

## Estensioni VS Code consigliate

Il repository suggerisce queste estensioni:

- **rust-analyzer:** supporto al linguaggio Rust.
- **Slint:** supporto ai file `.slint`, inclusa l'anteprima grafica.

## Licenza Slint

Prima di distribuire applicazioni proprietarie basate su Slint, verificare le condizioni e le opzioni di licenza aggiornate sul sito ufficiale: https://slint.dev/pricing/
