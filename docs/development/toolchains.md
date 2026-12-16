# Toolchain e dipendenze

## Versioni dichiarate dal progetto

La fonte per le dipendenze Rust è il workspace Cargo e Cargo.lock.

| Componente | Vincolo del progetto |
|---|---|
| Rust | rust-version 1.95 o superiore |
| Edition | 2024 |
| Slint / slint-build | 1.19.1 |
| Leptos | 0.8.22 |
| Trunk | 0.22.2 esatto, dichiarato in apps/web/Trunk.toml e Trunk.debug.toml |
| cargo-apk2 | 1.5.0 per lo script Android |
| Java per Android | JDK 17 |
| Android SDK | API target 37, min SDK 26 |
| XcodeGen | versione stabile installata tramite Homebrew; obbligatoria per il flusso iOS |

Non installare separatamente un SDK Slint o Leptos: Cargo scarica le librerie dichiarate nei manifest. L'estensione Slint di VS Code è uno strumento editor, non il compilatore.

## Kubuntu: desktop, Web e Android

### Pacchetti di sistema

~~~bash
sudo apt update
sudo apt install --no-install-recommends \
  build-essential pkg-config cmake ninja-build clang lld \
  git curl file python3 python3-pip \
  libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev \
  libwayland-dev libxkbcommon-dev wayland-protocols \
  libfontconfig1-dev libegl1-mesa-dev libgl1-mesa-dev \
  openjdk-17-jdk
~~~

I pacchetti X11 sono richiesti dal backend Winit quando si usa X11; il progetto deve poter essere eseguito nella sessione grafica disponibile (X11 o Wayland). Slint documenta i requisiti Linux del backend Winit nella propria guida ufficiale.

### Rust

Installare rustup dal sito ufficiale https://rust-lang.org/install e riaprire il terminale. Poi:

~~~bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
rustup target add aarch64-linux-android armv7-linux-androideabi
rustup target add x86_64-linux-android i686-linux-android
rustc --version
cargo --version
~~~

La versione di rustc deve soddisfare il minimo dichiarato nel Cargo.toml del workspace.

### Web

~~~bash
cargo install trunk --version 0.22.2 --locked
trunk --version
~~~

La versione deve essere 0.22.2; gli script si rifiutano di avviare un'altra versione perché il comportamento di Trunk può variare.

### Android

Installare Android Studio e, tramite SDK Manager, i componenti:

- Android SDK Platform 37;
- Android SDK Build-Tools compatibili con la piattaforma 37;
- Android SDK Platform-Tools (adb);
- Android Emulator;
- Android SDK Command-line Tools;
- NDK (Side by side).

Accettare le licenze SDK. Creare in Device Manager un emulatore con AVD name Medium_Phone_API_37.0, oppure impostare ANDROID_AVD_NAME al nome realmente creato.

Installare cargo-apk2:

~~~bash
cargo install --locked cargo-apk2 --version 1.5.0
cargo apk2 --help
~~~

Impostare l'ambiente in ~/.profile o ~/.bashrc (adattare il percorso NDK alla versione installata):

~~~bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/VERSIONE_INSTALLATA"
export ANDROID_JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
~~~

Lo script riconosce anche ANDROID_NDK_ROOT/NDK_HOME e può selezionare la versione NDK più alta installata se non viene indicata esplicitamente. Per build riproducibili è preferibile impostare ANDROID_NDK_ROOT a una versione scelta. Il JDK richiesto dallo script è esattamente 17.

## Windows VM: desktop e Web

1. Installare Git for Windows.
2. Installare Visual Studio Build Tools o Visual Studio con il workload **Desktop development with C++**. Devono essere presenti compilatore MSVC, linker e Windows SDK.
3. Installare Rust tramite rustup, scegliendo la toolchain MSVC predefinita.
4. Aprire un nuovo terminale PowerShell e verificare rustc e cargo.
5. Aggiungere il target WebAssembly e gli strumenti Rust:

~~~powershell
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
cargo install trunk --version 0.22.2 --locked
trunk --version
~~~

PowerShell 5.1 è sufficiente per gli script Windows del repository. Non occorre installare Android Studio, NDK o Xcode nella VM Windows: le build Android sono previste su Kubuntu e quelle iOS su macOS.

## macOS VM: desktop, Web e iOS

### Xcode

Installare la versione stabile completa di Xcode compatibile con il sistema guest e iOS SDK richiesti. Non basta il solo pacchetto Command Line Tools: il flusso richiede xcodebuild e xcrun, inclusi nell'app Xcode.

Dopo l'installazione:

~~~bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
xcodebuild -version
xcode-select -p
xcrun simctl list devices available
~~~

Aprire Xcode almeno una volta e completare l'installazione di componenti e runtime dei simulatori.

### Rust e strumenti

~~~bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
rustup target add aarch64-apple-ios x86_64-apple-ios
cargo install trunk --version 0.22.2 --locked
trunk --version
~~~

Il target x86_64-apple-ios serve al simulatore su un Mac Intel. aarch64-apple-ios serve al dispositivo iOS fisico. Su un Mac Apple Silicon, aggiungere anche aarch64-apple-ios-sim per il simulatore arm64.

Installare XcodeGen e Python 3:

~~~bash
brew install xcodegen python
xcodegen --version
python3 --version
openssl version
~~~

Per installare su un iPhone con iOS 15 o 16 in Release è inoltre necessario ios-deploy:

~~~bash
brew install ios-deploy
~~~

Per iOS 17 e successivi lo script usa xcrun devicectl. La firma su iPhone fisico richiede un Team selezionato in Xcode. Il simulatore non richiede una firma personale.

## VS Code

Installare VS Code e le estensioni consigliate nel file .vscode/extensions.json:

- rust-lang.rust-analyzer;
- Slint.slint;
- vadimcn.vscode-lldb;
- ms-vscode.wasm-dwarf-debugging.

Per il debug Web è necessario un browser Chromium supportato da pwa-chrome (la configurazione corrente usa Chrome). L'estensione DWARF serve per i breakpoint nel WebAssembly Debug; non sostituisce Trunk o il target Rust wasm32.

## Verifiche finali

~~~bash
rustc --version
cargo --version
rustup show
cargo metadata --locked --no-deps --format-version 1
~~~

Su Linux, verificare inoltre adb, emulator e java -version; su macOS verificare xcodebuild, xcrun, xcodegen, python3 e openssl; su Windows verificare cl.exe e link.exe da un terminale configurato per MSVC.

Consultare le guide di piattaforma per le verifiche di compilazione dopo l'installazione.
