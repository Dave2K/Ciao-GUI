# Toolchain e dipendenze

**Verifica documentale:** 16 dicembre 2026. Le versioni e i requisiti qui riportati sono stati confrontati con i manifest del repository e con la documentazione ufficiale. Le istruzioni non costituiscono ancora un collaudo su installazioni pulite dei tre sistemi.

Per l'ordine completo di ripristino dopo una formattazione vedere [Ripristino completo dell'ambiente](recovery-from-zero.md); prima della formattazione vedere [Backup e recupero dei dati locali](../operations/backup-and-recovery.md).

## Fonti di verità e versioni

Le fonti da consultare in caso di modifica sono:

- `Cargo.toml`, i manifest dei singoli package e `Cargo.lock` per Rust e le dipendenze applicative;
- `sources/apps/web/Trunk.toml` e `sources/apps/web/Trunk.debug.toml` per Trunk;
- `sources/apps/native/ios/project.yml` per Xcode e il deployment target iOS;
- gli script in `scripts/` per i controlli effettivamente applicati durante le build.

| Componente | Vincolo o stato nel progetto |
|---|---|
| Rust | MSRV dichiarata: 1.95; Edition 2024. Il repository non contiene un `rust-toolchain.toml` che fissi una versione esatta. |
| Rust stable | 1.100.1 è la stable corrente alla data di questa verifica; è una versione consigliata, non un pin del repository. |
| Slint / slint-build | 1.19.1 esatto |
| Leptos | 0.8.22 esatto nel repository; 0.8.23 è disponibile come aggiornamento stabile successivo, non ancora adottato |
| Trunk | 0.22.2 esatto; configurato e controllato dagli script Web |
| Android Gradle Plugin | 9.1.1; supporta compileSdk/targetSdk 37 |
| Gradle | 9.3.1; distribuzione ufficiale scaricata e verificata dallo script Android |
| Google Play Services Auth | 22.0.0; dipendenza Gradle per AuthorizationClient |
| Java per Android | JDK 17; richiesto da AGP 9.1.1 e verificato dallo script Ciao-GUI |
| Android SDK | target API 37 (Android 17; SDK package currently shown in the Preview section), min API 26 |
| Android Build-Tools | 37.0.0; installata dall'updater e verificata dal controllo ambiente, coerente con la guida Android 17 SDK |
| Android NDK | r30, revisione 30.0.16248370: LTS ufficiale corrente; r31 è Beta |
| Xcode | Deve essere compatibile con il macOS guest e con la versione iOS dei dispositivi da installare/debuggare |
| XcodeGen | Obbligatorio per generare il progetto iOS da `project.yml`; la versione non è ancora bloccata dallo script |

Il campo `rust-version = "1.95"` è il minimo dichiarato dal workspace, non la versione da installare obbligatoriamente. Alla data del 16 dicembre 2026 la stable pubblicata è Rust **1.100.1**. Installare la stable tramite rustup è una scelta consigliata, ma non è una versione fissata dal repository. La versione effettiva può differire tra i tre sistemi se vengono aggiornati in momenti diversi. Il campo `rust-version` documenta la MSRV e non blocca la toolchain a 1.95.

Non installare separatamente un SDK Slint o Leptos: Cargo scarica le librerie dichiarate nei manifest. Slint 1.19.1 è l'ultima versione stabile pubblicata alla data di verifica ed è già quella fissata dal progetto. Leptos 0.8.23 è disponibile, ma il progetto resta su 0.8.22: l'aggiornamento va valutato con modifica del manifest, lockfile e test Web, non effettuato automaticamente. La serie Leptos 0.9 è ancora prerelease. L'estensione Slint di VS Code è uno strumento editor, non il compilatore.

Riferimenti ufficiali:
- [Rust release announcements](https://blog.rust-lang.org/releases/)
- [Cargo: campo rust-version](https://doc.rust-lang.org/cargo/reference/rust-version.html)
- [Slint: requisiti per iniziare](https://docs.slint.dev/latest/docs/slint/guide/getting-started/)
- [Trunk: configurazione](https://trunk-rs.github.io/trunk/guide/configuration/index.html)
- [Leptos 0.8.23](https://docs.rs/crate/leptos/0.8.23)
- [Slint 1.19.1](https://docs.rs/crate/slint/1.19.1)

## Kubuntu: desktop, Web e Android

### Pacchetti Linux per la compilazione desktop

Il backend desktop Linux usa Winit con FemtoVG. Winit supporta X11 e Wayland; il file picker desktop usa `rfd` e il backend XDG Desktop Portal.

~~~bash
sudo apt update
sudo apt install --no-install-recommends \
  build-essential pkg-config git curl \
  libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev \
  libwayland-dev libxkbcommon-dev libfontconfig-dev
~~~

Questa lista copre le dipendenze di sviluppo individuate per i backend effettivamente selezionati. Non installare GTK3/GTK4 come dipendenza di compilazione: il file picker usa il percorso XDG Desktop Portal, non il backend GTK di `rfd`.

A runtime il desktop deve avere un backend XDG Desktop Portal compatibile. Su Kubuntu è normalmente fornito dall'integrazione KDE. Se il portale non è disponibile, `rfd` può usare strumenti esterni di fallback; verificare il comportamento del file picker dopo l'installazione.

Riferimenti:
- [Slint Winit: dipendenze Linux](https://docs.slint.dev/latest/docs/slint/guide/backends-and-renderers/backend_winit/)
- [robius-file-picker 0.3.1](https://docs.rs/robius-file-picker/0.3.1/robius_file_picker/)
- [rfd 0.17.2: backend Linux](https://docs.rs/rfd/0.17.2/rfd/)

### Rust

Installare Rust tramite [rustup](https://rust-lang.org/tools/install) e poi:

~~~bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
rustc --version
cargo --version
~~~

Per Android installare soltanto i target corrispondenti alle ABI che si intendono usare. La corrispondenza è:

| ABI Android | Target Rust |
|---|---|
| `arm64-v8a` | `aarch64-linux-android` |
| `armeabi-v7a` | `armv7-linux-androideabi` |
| `x86_64` | `x86_64-linux-android` |
| `x86` | `i686-linux-android` |

Esempio per dispositivo ARM64 e simulatore x86_64:

~~~bash
rustup target add aarch64-linux-android x86_64-linux-android
~~~

Lo script `update-environment.sh` predispone questi due target comuni: ARM64 per dispositivi fisici moderni e x86_64 per emulatori su host Intel/AMD. I target 32 bit sono opzionali e si aggiungono soltanto se servono:

~~~bash
rustup target add armv7-linux-androideabi i686-linux-android
~~~

Lo script Android controlla il target corrispondente al dispositivo scelto e termina con un errore esplicito se manca.

### Web

Installare la versione esatta richiesta:

~~~bash
cargo install trunk --version 0.22.2 --locked
trunk --version
rustup target add wasm32-unknown-unknown
~~~

Le configurazioni Trunk dichiarano `trunk-version = "=0.22.2"` e `build.locked = true`. Entrambe sono chiavi documentate ufficialmente: la prima controlla il requisito di versione di Trunk; la seconda richiede che `Cargo.lock` sia aggiornato e impedisce a Cargo di modificarlo durante la build.

Non è necessario installare manualmente `wasm-bindgen-cli`: Trunk può ricavare la versione coerente con le dipendenze Cargo dal lockfile.

### Android

La compilazione e l'installazione Android del progetto sono previste su Kubuntu/Linux.

Installare Android Studio oppure gli Android SDK Command-line Tools e, tramite SDK Manager, questi componenti:

- Android SDK Platform 37 (Android 17); la pagina ufficiale di setup la mostra nella sezione Preview del SDK Manager;
- Android SDK Build-Tools 37.0.0. La guida ufficiale Android 17 SDK indica la sezione Build-Tools 37 e raccomanda l'ultima versione 37.x.x; il repository installa e verifica esplicitamente 37.0.0;
- Android SDK Platform-Tools (`adb`);
- Android Emulator, se si userà un AVD;
- Android SDK Command-line Tools;
- Android NDK Side by side, revisione stabile **30.0.16248370**.

Installare anche il JDK 17. Su Kubuntu è disponibile tramite APT:

~~~bash
sudo apt install openjdk-17-jdk
~~~

In alternativa si può usare un JDK 17 incluso in Android Studio, impostando `ANDROID_JAVA_HOME` al suo percorso. Lo script controlla che `java` e `javac` siano entrambi della major 17.

NDK r30 è la scelta stabile predefinita adottata dal progetto. Ciao-GUI seleziona il renderer software su Android: il requisito NDK r30+ indicato dalla guida Slint per i binari precompilati di Skia non va confuso con un requisito specifico del renderer software. La scelta r30 offre comunque una base stabile e coerente con la documentazione Slint corrente.

Accettare le licenze SDK. Il progetto dichiara `target_sdk_version = 37` nel manifest Cargo Android. La pagina ufficiale di setup mostra Android Cinnamon Bun/API 37 nella sezione Preview del SDK Manager. Nel catalogo Android SDK CLI il pacchetto è identificato come `platforms/android-37.0` e viene installato dal canale Beta con:

```bash
android --sdk="$ANDROID_HOME" sdk install --beta platforms/android-37.0
```

La documentazione Android indica che `sdkmanager` è deprecato per la gestione dei pacchetti e raccomanda `android sdk`; gli script del repository privilegiano Android CLI e mantengono `sdkmanager` soltanto come fallback per installazioni precedenti e per l'accettazione delle licenze. Il canale Beta descrive la pubblicazione del pacchetto SDK, non lo stato di sviluppo del sistema operativo. Non abbassare il target a 36 senza una modifica deliberata al requisito applicativo. Creare in Device Manager un emulatore API 37 con AVD name `Medium_Phone_API_37.0`, oppure impostare `ANDROID_AVD_NAME` al nome dell'AVD realmente creato.

Non occorre installare cargo-apk2 per questa procedura. Lo script Android scarica la distribuzione ufficiale Gradle 9.3.1 in `build/android/cache/tools/gradle` e ne verifica il checksum SHA-256 prima dell'estrazione. Il progetto usa Android Gradle Plugin 9.1.1 e Google Play Services Auth 22.0.0 per `AuthorizationClient`; Gradle, cache e output restano fuori dal repository.

Configurare l'ambiente in `~/.profile` o `~/.bashrc` (adattare il percorso del JDK se diverso):

~~~bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export ANDROID_JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
~~~

Lo script usa NDK r30 come predefinito per evitare di selezionare automaticamente una beta/preview con numero di versione più alto. Se si vuole usare un'altra versione già installata, impostare esplicitamente `ANDROID_NDK_ROOT` o `NDK_HOME`.

Il JDK 17 è un vincolo implementato dallo script Ciao-GUI per questo packaging Android: lo script controlla sia `java` sia `javac` e rifiuta versioni diverse. Non va interpretato come requisito universale di Android Studio o di ogni progetto Slint. È possibile indicare un JDK alternativo tramite `ANDROID_JAVA_HOME`; lo script verifica quel percorso prima di richiedere gli eseguibili nel `PATH`.

Per la build Release locale, se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script usa o crea `build/android/cache/signing/debug.keystore` per la firma di sviluppo. Se trova il vecchio `~/.android/debug.keystore` e il nuovo file non esiste, ne copia il contenuto per mantenere la continuità della firma senza cancellare l'originale. La directory ha permessi 700 e il keystore 600. Non è una chiave per distribuire l'app sul Play Store.

Riferimenti:
- [Slint Android](https://docs.slint.dev/latest/docs/slint/guide/platforms/mobile/android/)
- [Slint: packaging Android con cargo-ndk e Gradle](https://docs.slint.dev/latest/docs/slint/guide/platforms/mobile/android/)
- [Android Gradle Plugin 9.1.1: compatibilità API 37 e Gradle 9.3.1](https://developer.android.com/build/releases/agp-9-1-0-release-notes)
- [Google Play Services: AuthorizationClient](https://developers.google.com/android/reference/com/google/android/gms/auth/api/identity/AuthorizationClient)
- [Android NDK: release supportate](https://github.com/android/ndk/wiki)
- [Android SDK Platform release notes](https://developer.android.com/tools/releases/platforms)
- [Android 17 SDK setup](https://developer.android.com/about/versions/17/setup-sdk)
- [Android CLI: gestione dei pacchetti SDK](https://developer.android.com/tools/agents/android-cli/commands/sdk)
- [Android CLI: installazione dei pacchetti](https://developer.android.com/tools/agents/android-cli/commands/sdk_install)
- [Android CLI: elenco dei pacchetti](https://developer.android.com/tools/agents/android-cli/commands/sdk_list)
- [sdkmanager: avviso di deprecazione](https://developer.android.com/tools/sdkmanager)
- [Android 17: rilascio](https://developer.android.com/blog/topics/android-17)
- [Android 17 release notes](https://developer.android.com/about/versions/17/release-notes)
- [Android 17 SDK setup](https://developer.android.com/about/versions/17/setup-sdk)
- [Android SDK Build-Tools release notes](https://developer.android.com/tools/releases/build-tools)
- [Android NDK downloads](https://developer.android.com/ndk/downloads)

## Windows VM: desktop e Web

1. Installare Git for Windows.
2. Installare Visual Studio Build Tools o Visual Studio con il workload **Desktop development with C++** e Windows SDK.
3. Installare Rust tramite rustup, usando la toolchain MSVC (normalmente `x86_64-pc-windows-msvc`).
4. Aprire un nuovo terminale PowerShell e verificare `rustc`, `cargo`, `cl.exe` e `link.exe` da un ambiente configurato per MSVC.
5. Aggiungere i componenti Rust e il target WebAssembly:

~~~powershell
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
cargo install trunk --version 0.22.2 --locked
trunk --version
~~~

PowerShell 5.1 è sufficiente per gli script Windows del repository. Non occorre installare Android Studio, NDK o Xcode nella VM Windows: le build Android sono previste su Kubuntu e quelle iOS su macOS.

Riferimenti: [Slint Windows](https://docs.slint.dev/latest/docs/slint/guide/platforms/desktop/windows/general/) e [Rustup — prerequisiti MSVC](https://rust-lang.github.io/rustup/installation/windows-msvc.html). La documentazione Rust spiega che il target MSVC richiede linker, librerie e Windows API import libraries forniti da Visual Studio; Microsoft indica il workload **Desktop development with C++** come installazione standard.

## macOS VM: desktop, Web e iOS

### Xcode e compatibilità iOS

Serve l'applicazione Xcode completa, non soltanto Command Line Tools: le procedure usano `xcodebuild`, `xcrun`, Simulator e gli strumenti di gestione dei dispositivi.

Il progetto dichiara deployment target iOS **15.0**. La versione di Xcode va scelta anche in base alla versione iOS del dispositivo fisico:

- **Xcode 26.6** richiede macOS Tahoe 26.2 o successivo e supporta il debug su dispositivi iOS 15 o successivi.
- **Xcode 27.3**, versione più recente elencata da Apple alla data di verifica, richiede macOS Tahoe 26.6 o successivo e supporta il debug su dispositivi iOS 17 o successivi. Il deployment target iOS 15 dichiarato dal progetto non garantisce che una versione Xcode più nuova possa installare/debuggare un dispositivo iOS 15.

Per mantenere la compatibilità con dispositivi fisici iOS 15, usare Xcode 26.6. Prima di ogni aggiornamento Xcode, verificare sia i requisiti macOS sia la colonna Device Support della tabella Apple.

Dopo l'installazione:

~~~bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
xcodebuild -version
xcode-select -p
xcrun simctl list devices available
~~~

Aprire Xcode almeno una volta e completare l'installazione dei componenti e dei runtime Simulator richiesti.

Riferimenti ufficiali: [Apple — Xcode SDKs and system requirements](https://developer.apple.com/xcode/system-requirements/) e [Xcode 26.6 Release Notes](https://developer.apple.com/documentation/xcode-release-notes/xcode-26_6-release-notes).

### Rust e strumenti

~~~bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
rustup target add aarch64-apple-ios
cargo install trunk --version 0.22.2 --locked
trunk --version
~~~

Target iOS da installare in base all'hardware:

| Destinazione | Target Rust |
|---|---|
| iPhone/iPad fisico | `aarch64-apple-ios` |
| Simulatore su Mac Intel | `x86_64-apple-ios` |
| Simulatore su Apple Silicon | `aarch64-apple-ios-sim` |

La VM macOS Intel usa il target `x86_64-apple-ios` per il simulatore. Su un Mac Apple Silicon aggiungere `aarch64-apple-ios-sim`.

### XcodeGen, Python e strumenti iOS

Installare Homebrew e poi:

~~~bash
brew install xcodegen
xcodegen --version
python3 --version
openssl version
~~~

XcodeGen genera `Ciao-GUI.xcodeproj` da `sources/apps/native/ios/project.yml`; il progetto generato non è la fonte di configurazione. Lo script rigenera il progetto prima della build. Alla data del 16 dicembre 2026 la formula Homebrew propone XcodeGen 2.49.1; il progetto non ne blocca ancora la versione. La formula richiede Xcode 15.3 o successivo per compilare. Il supporto ai pacchetti binari Homebrew elencato nella formula è per Apple Silicon: sulla VM Intel il pacchetto può essere compilato localmente da Homebrew.

Python 3 è un prerequisito separato: lo script di controllo verifica il comando python3 e la procedura iOS usa l'interprete disponibile nel PATH. Non è gestito dalla formula Homebrew python nello script di aggiornamento, evitando di imporre una compilazione di Python e delle sue dipendenze su macOS Intel.

Per installare in Release su dispositivi iOS 15 o 16 è inoltre necessario `ios-deploy`:

~~~bash
brew install ios-deploy
~~~

Per dispositivi iOS 17 e successivi lo script usa `xcrun devicectl`. La firma su iPhone/iPad fisico richiede un Team selezionato in Xcode; il simulatore non richiede una firma personale.

Riferimenti:
- [XcodeGen Project Spec](https://yonaskolb.github.io/XcodeGen/Docs/ProjectSpec.html)
- [Homebrew: XcodeGen](https://formulae.brew.sh/formula/xcodegen)
- [Slint macOS: prerequisiti e progetto Xcode](https://docs.slint.dev/latest/docs/slint/guide/platforms/desktop/macos/packaging/)

## VS Code

Installare VS Code e le estensioni consigliate nel file `.vscode/extensions.json`:

- `openai.chatgpt` (Codex ufficiale OpenAI);
- `rust-lang.rust-analyzer`;
- `Slint.slint`;
- `vadimcn.vscode-lldb`;
- `ms-vscode.wasm-dwarf-debugging`.

Per Codex, accedere all'estensione con il proprio account ChatGPT. Il client IDE è incluso nei piani ChatGPT, compresi Free e Go, con limiti d'uso variabili; Codex Cloud non è incluso nei piani Free e Go. Vedere la [guida ufficiale Codex per IDE](https://developers.openai.com/codex/ide) e la [disponibilità per piano](https://help.openai.com/it-it/articles/11369540-using-codex-with-your-chatgpt-plan).

Per il debug Web è necessario un browser Chromium supportato da `pwa-chrome` (la configurazione corrente usa Chrome). L'estensione DWARF serve per i breakpoint nel WebAssembly Debug; non sostituisce Trunk o il target Rust `wasm32`.

## Verifiche finali

Su ogni sistema:

~~~bash
rustc --version
cargo --version
rustup show
cargo metadata --locked --no-deps --format-version 1
~~~

Su Kubuntu verificare inoltre `adb`, `emulator`, `java -version` e `javac -version`; Gradle 9.3.1 viene predisposto automaticamente dallo script. Su macOS `xcodebuild`, `xcrun`, `xcodegen`, `python3` e `openssl`; su Windows `cl.exe` e `link.exe` da un terminale configurato per MSVC.

## Controllo dell'ambiente e aggiornamento

Il repository ora include due operazioni separate per ogni famiglia di sistemi:

| File | Host | Scopo |
|---|---|---|
| `scripts/check/check-environment.sh` | Kubuntu/Linux e macOS | Verifica prerequisiti, versioni, target, integrità dei pacchetti e filesystem dove previsto |
| `scripts/check/check-environment.ps1` | Windows | Verifica Windows, MSVC, SDK, toolchain e workspace |
| `scripts/setup/update-environment.sh` | Kubuntu/Linux e macOS | Aggiorna i componenti Ciao-GUI gestiti da APT/Homebrew, Rust, Trunk e SDK |
| `scripts/setup/update-environment.ps1` | Windows | Aggiorna Rust, Trunk, Git, estensioni VS Code e Visual Studio Build Tools |

Le corrispondenti task VS Code sono **Ciao-GUI: controllo ambiente** e **Ciao-GUI: aggiorna ambiente**. La descrizione completa di controlli, effetti e limiti è in [Script del repository](scripts.md).

### Controllo non distruttivo

Il controllo non installa, aggiorna, rimuove o ripara componenti.

- **Kubuntu/Linux:** controlla `dpkg --audit`, `apt-get check`, unità systemd fallite e integrità leggibile dei journal con `journalctl --verify`; verifica i pacchetti richiesti, gli aggiornamenti APT simulati per il solo elenco di pacchetti Ciao-GUI, Rust, target, Cargo metadata, Trunk e componenti Android.
- **macOS:** verifica il filesystem del volume di avvio con `diskutil verifyVolume /`, l'installazione Xcode selezionata, Python 3, i tool iOS, i target Rust e gli aggiornamenti Homebrew/Apple disponibili.
- **Windows:** se PowerShell è elevato, esegue `DISM /Online /Cleanup-Image /ScanHealth` e `sfc /verifyonly`, oltre a verificare MSVC, Windows SDK, Rust, Cargo, Trunk, Git e VS Code.

I controlli di filesystem e dei componenti Windows sono verifiche, non riparazioni. La verifica non copre ogni possibile problema hardware o ogni componente installato nel sistema operativo: controlla le aree rilevanti e i prerequisiti del progetto.

### Aggiornamento esplicito

Gli script di aggiornamento procedono senza conferma interattiva e intervengono soltanto sui componenti elencati dal proprio script host.

- **Kubuntu/Linux:** pacchetti APT necessari per desktop e JDK 17; Rust stable, componenti e target Web/Android; Trunk 0.22.2; pacchetti Android SDK/NDK nominati, compresa API 37 dal canale Beta/Preview, Build-Tools 37.0.0 e NDK r30; Gradle 9.3.1 predisposto dallo script Android.
- **macOS:** formule Homebrew XcodeGen e ios-deploy; Python 3 verificato separatamente; Rust stable, componenti e target Web/iOS; Trunk 0.22.2 ed estensioni VS Code raccomandate.
- **Windows:** Rust stable, componenti e target Web; Trunk 0.22.2; estensioni VS Code; Git tramite winget e Visual Studio Build Tools tramite Visual Studio Installer.

Questi script **non** eseguono l'aggiornamento generale di APT/Windows/macOS, non riparano il sistema e non aggiornano Xcode. L'operazione non è transazionale: se un passaggio fallisce, quelli precedenti potrebbero essere già stati completati. Ripetere il controllo per verificare lo stato e correggere il singolo componente.

Il manifest Android mantiene `target_sdk_version = 37`. Android 17 è GA, ma la pagina ufficiale di setup SDK mostra il pacchetto API 37 nella sezione Preview; lo script lo richiede con `--channel=1` e non lo sostituisce con API 36. Prima di un futuro aggiornamento del target Android, modificare consapevolmente il manifest e testare il comportamento dell'app.

**Collaudo:** gli script sono stati revisionati staticamente e integrati nelle task; i controlli ambiente sono già stati eseguiti sugli ambienti di sviluppo esistenti, ma non costituiscono una prova di installazione pulita. Dopo il completamento dell'applicazione è pianificato un collaudo completo su VM dedicate e ricreate da zero per Kubuntu/Linux, Windows e macOS. La campagna comprenderà installazione dei prerequisiti documentati, controllo/aggiornamento ambiente, build e avvio dei target host e test pertinenti; su Kubuntu sarà incluso Android con AVD e su macOS iOS con Xcode Simulator. Fino ad allora non dichiarare certificate le procedure di installazione da zero.
