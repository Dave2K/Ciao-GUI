# Workspace Cargo e dipendenze

**Ambito:** struttura dei package e relazioni di dipendenza presenti nei manifest.  
**Riferimento:** sorgenti del ramo \`main\`, snapshot del codice \`9e9e4d4348a2e05c4e6e81d5cc980479338fd764\`.

## Workspace principale

La root \`Cargo.toml\` definisce un workspace Cargo con \`resolver = "2"\` e cinque membri:

| Percorso | Package Cargo | Tipo | Responsabilità |
|---|---|---|---|
| \`sources/crates/ciao-core\` | \`ciao-core\` | Libreria Rust | Regole di dominio, modelli, validazione e serializzazione To Do |
| \`sources/crates/ciao-i18n\` | \`ciao-i18n\` | Libreria Rust | Conversione degli esiti e degli errori del dominio in messaggi localizzati |
| \`sources/apps/native\` | \`ciao-gui-native\` | Libreria \`rlib\`/\`cdylib\` e binario | Applicazione nativa Slint per desktop, Android e iOS |
| \`sources/apps/web\` | \`ciao-gui-web\` | Applicazione Rust per WebAssembly | Interfaccia Leptos eseguita nel browser |
| \`sources/apps/web-server\` | \`ciao-gui-web-server\` | Binario Rust | Backend HTTP locale per OAuth e trasferimenti Google Drive Web |

I membri ereditano dalla sezione \`[workspace.package]\` versione, edition e MSRV. I valori correnti sono versione \`0.1.0\`, Rust Edition 2024 e \`rust-version = "1.95"\`. La versione minima dichiarata non è un pin della toolchain: il repository non fissa una versione Rust esatta con \`rust-toolchain.toml\`.

Il file \`Cargo.lock\` nella root contiene la risoluzione delle dipendenze del workspace. Le build documentate usano Cargo con lockfile bloccato.

## Grafo delle dipendenze interne

Le dipendenze Cargo fra i package del workspace sono intenzionalmente unidirezionali:

~~~mermaid
flowchart TD
    Native["sources/apps/native<br/>ciao-gui-native"]
    Web["sources/apps/web<br/>ciao-gui-web"]
    WebServer["sources/apps/web-server<br/>ciao-gui-web-server"]
    I18n["sources/crates/ciao-i18n<br/>ciao-i18n"]
    Core["sources/crates/ciao-core<br/>ciao-core"]

    Native --> Core
    Native --> I18n
    Web --> Core
    Web --> I18n
    WebServer --> Core
    I18n --> Core
~~~

- Le applicazioni Native e Web usano direttamente il dominio e il catalogo messaggi.
- Il backend Web usa `ciao-core` per validare e deserializzare l'archivio ricevuto da Google Drive; non dipende dai componenti UI.
- Il browser comunica con il backend via HTTP su loopback; questo collegamento runtime non è una dipendenza Cargo.
- \`ciao-i18n\` dipende da \`ciao-core\` perché traduce i tipi strutturati definiti dal dominio.
- \`ciao-core\` non dipende dalle applicazioni e non importa Slint, Leptos o API di persistenza specifiche di una piattaforma.
- Non esiste una dipendenza del dominio dalle interfacce.

## Package e dipendenze principali

### \`ciao-core\`

Manifest: \`sources/crates/ciao-core/Cargo.toml\`.

Dipendenze:
- \`serde\` con derive, per i modelli serializzabili;
- \`serde_json\`, per importazione ed esportazione JSON;
- \`js-sys\` soltanto per \`wasm32\`, perché la generazione degli identificativi nel browser usa l'orologio e la casualità forniti da JavaScript.

Il crate espone un'API pubblica attraverso \`src/lib.rs\`; i moduli interni sono \`greeting\`, \`guess\` e \`todo\`. I test unitari del crate sono inclusi dal modulo \`tests\`.

### \`ciao-i18n\`

Manifest: \`sources/crates/ciao-i18n/Cargo.toml\`.

Dipende soltanto da \`ciao-core\`. Espone il tipo \`Locale\` e le funzioni che producono i messaggi per Ciao, Indovinello e gli errori To Do. Il catalogo implementato al momento è italiano (\`it-IT\`).

### \`ciao-gui-native\`

Manifest: \`sources/apps/native/Cargo.toml\`.

Dipendenze applicative principali:
- \`ciao-core\` e \`ciao-i18n\`;
- \`slint\` e \`slint-build\`, con versione esatta definita dal manifest;
- \`rand\`, per generare il numero segreto del gioco;
- \`robius-directories\`, per individuare la directory dati locale;
- \`robius-file-picker\`, per importare ed esportare file tramite il selettore della piattaforma.

Le dipendenze grafiche sono selezionate con sezioni \`[target.'cfg(...)'.dependencies]\`: backend e renderer cambiano in base al sistema operativo. Il package produce una libreria \`rlib\`/\`cdylib\` e un eseguibile desktop.

Il build script \`sources/apps/native/build.rs\` richiama \`slint_build::compile(".")\`, che legge la configurazione Slint in \`slint-project.json\` e compila i file \`.slint\`. Lo stesso script inserisce nel binario il timestamp della build.

### \`ciao-gui-web\`

Manifest: \`sources/apps/web/Cargo.toml\`.

Dipendenze principali:
- \`ciao-core\` e \`ciao-i18n\`;
- \`leptos\` con feature \`csr\` per il rendering lato client;
- \`js-sys\`, \`wasm-bindgen\`, \`wasm-bindgen-futures\` e \`web-sys\` per le API browser;
- \`rexie\` e \`serde-wasm-bindgen\` per la persistenza IndexedDB e la conversione dei dati.

Il build script \`sources/apps/web/build.rs\` inserisce il timestamp di compilazione. Trunk usa \`Trunk.toml\` per Release e \`Trunk.debug.toml\` per Debug; entrambe bloccano le dipendenze Cargo (`locked = true`) e richiedono una versione compatibile di Trunk pari o superiore a `0.22.2` (`trunk-version = ">=0.22.2"`), senza fissare una versione esatta.

### `ciao-gui-web-server`

Manifest: `sources/apps/web-server/Cargo.toml`.

È un binario separato dal frontend WebAssembly. Espone il backend HTTP locale su loopback per configurazione OAuth, scambio del codice, conservazione del refresh token nel portachiavi del sistema e trasferimento del file JSON Google Drive. Usa `ciao-core` per validare e deserializzare l'archivio importato. Client Secret e refresh token restano lato backend e non vengono incorporati nel bundle WASM.

Gli script Web avviano automaticamente il backend su Kubuntu/Linux e Windows; lo script macOS al momento avvia soltanto Trunk. Il frontend usa l'indirizzo loopback `127.0.0.1:8081`: questa differenza è un limite operativo documentato nel registro dei problemi.
## Package Android esterno al workspace

\`sources/crates/robius-android-env\` contiene il package \`robius-android-env\`, ma **non è un membro del workspace principale**.

La sua \`Cargo.toml\` dichiara un proprio blocco \`[workspace]\`. La root del progetto lo seleziona tramite:

~~~toml
[patch.crates-io]
robius-android-env = { path = "sources/crates/robius-android-env" }
~~~

Il manifest Native dichiara la dipendenza Android \`robius-android-env = "=0.2.0"\`. La patch locale sostituisce la risoluzione del package da crates.io con il codice presente nel repository. L'adattamento fornisce al file picker Robius la \`Activity\` Android corrente, mentre il contesto inizializzato da android-activity 0.6 è un oggetto \`Application\`.

Non aggiungere automaticamente questo package all'elenco dei membri del workspace: la separazione è esplicita nei manifest correnti.

## Build e generazione degli artefatti

| Componente | Configurazione | Effetto |
|---|---|---|
| Cargo workspace | \`Cargo.toml\` e \`Cargo.lock\` | Risoluzione coordinata dei package Rust |
| Native / Slint | \`sources/apps/native/build.rs\`, \`slint-project.json\`, \`ui/\` | Compilazione dichiarativa della UI in codice Rust |
| Web / Leptos | \`sources/apps/web/build.rs\`, \`Trunk.toml\`, \`index.html\` | Compilazione Rust in WebAssembly e assemblaggio degli asset statici |
| Web backend | `sources/apps/web-server/src/main.rs` | Binario host per OAuth e API Google Drive su loopback; non viene incorporato nel bundle WASM |
| iOS | \`sources/apps/native/ios/project.yml\` | Generazione del progetto Xcode tramite XcodeGen, secondo gli script iOS |
| Android | `sources/apps/native/android/` e `scripts/run/run-androidOS.py` | Gradle genera l'APK; Cargo compila la libreria Slint/Rust inclusa sotto `jniLibs` |

Gli output generati e le cache non fanno parte del grafo dei package: sono collocati nella directory locale `build/` alla root del repository, esclusa da Git. La loro organizzazione è descritta in [Gestione degli artefatti](../comuni/artefatti-build.md).

## Regole per le modifiche

1. Prima di aggiungere una dipendenza, stabilire quale livello deve possederla. Le API specifiche di Slint, Leptos, sistema operativo o persistenza non devono essere introdotte in \`ciao-core\`.
2. Una regola usata da entrambe le interfacce va valutata per \`ciao-core\`; una stringa mostrata all'utente va valutata per \`ciao-i18n\`.
3. Le dipendenze specifiche di una piattaforma vanno mantenute nelle sezioni Cargo \`target\` appropriate.
4. Dopo ogni modifica dei manifest, aggiornare \`Cargo.lock\` con Cargo e verificare la risoluzione con \`cargo metadata --locked\`.
5. Aggiornare questo documento quando cambiano membri, package, dipendenze interne o patch locali.


**Ultimo aggiornamento:** 2026-12-21 17:29 — riferimenti aggiornati alla struttura documentale per ambito e target.
