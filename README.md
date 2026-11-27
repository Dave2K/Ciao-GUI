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

La stessa applicazione Slint costituisce la base per le versioni mobili. La preparazione dei progetti, la compilazione, l'esecuzione sui dispositivi e la creazione dei pacchetti mobili saranno configurate in una fase successiva.

In generale:

- **Android:** richiede Android SDK, NDK e il target Rust Android appropriato.
- **iOS:** richiede Xcode, i target Rust iOS e la configurazione di packaging e firma.

## Estensioni VS Code consigliate

Il repository suggerisce queste estensioni:

- **rust-analyzer:** supporto al linguaggio Rust.
- **Slint:** supporto ai file `.slint`, inclusa l'anteprima grafica.

## Licenza Slint

Prima di distribuire applicazioni proprietarie basate su Slint, verificare le condizioni e le opzioni di licenza aggiornate sul sito ufficiale: https://slint.dev/pricing/
