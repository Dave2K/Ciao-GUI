# Toolchain e dipendenze

**Verifica documentale:** 16 dicembre 2026. Le versioni e i requisiti qui riportati sono stati confrontati con i manifest del repository e con la documentazione ufficiale. Le istruzioni non costituiscono ancora un collaudo su installazioni pulite dei tre sistemi.

## Fonti di verità e versioni

Le fonti da consultare in caso di modifica sono:

- `Cargo.toml`, i manifest dei singoli package e `Cargo.lock` per Rust e le dipendenze applicative;
- `apps/web/Trunk.toml` e `apps/web/Trunk.debug.toml` per Trunk;
- `apps/native/ios/project.yml` per Xcode e il deployment target iOS;
- gli script in `scripts/` per i controlli effettivamente applicati durante le build.

| Componente | Vincolo o stato nel progetto |
|---|---|
| Rust | MSRV dichiarata: 1.95; Edition 2024. Il repository non contiene un `rust-toolchain.toml` che fissi una versione esatta. |
| Rust stable | 1.100.1 è la stable corrente alla data di questa verifica; è una versione consigliata, non un pin del repository. |
| Slint / slint-build | 1.19.1 esatto |
| Leptos | 0.8.22 esatto |
| Trunk | 0.22.2 esatto; configurato e controllato dagli script Web |
| cargo-apk2 | 1.5.0 esatto; lo script Android controlla la versione |
| Java per Android | JDK 17; vincolo imposto dallo script Ciao-GUI |
| Android SDK | target API 37, min API 26 |
| Android NDK | r30, revisione 30.0.16248370 come scelta stabile predefinita dello script; è possibile indicare esplicitamente un'altra installazione |
| Xcode | Deve essere compatibile con il macOS guest e con la versione iOS dei dispositivi da installare/debuggare |
| XcodeGen | Obbligatorio per generare il progetto iOS da `project.yml`; la versione non è ancora bloccata dallo script |

Il campo `rust-version = "1.95"` è il minimo dichiarato dal workspace, non la versione da installare obbligatoriamente. Usare la toolchain stable corrente evita di restare fermi al minimo. La versione effettiva non è però identica tra i tre sistemi se vengono aggiornati in momenti diversi.

Non installare separatamente un SDK Slint o Leptos: Cargo scarica le librerie dichiarate nei manifest. L'estensione Slint di VS Code è uno strumento editor, non il compilatore.

Riferimenti ufficiali:
- [Rust release announcements](https://blog.rust-lang.org/releases/)
- [Cargo: campo rust-version](https://doc.rust-lang.org/cargo/reference/rust-version.html)
- [Slint: requisiti per iniziare](https://docs.slint.dev/latest/docs/slint/guide/getting-started/)
- [Trunk: configurazione](https://trunk-rs.github.io/trunk/guide/configuration/index.html)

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

Lo script Android controlla il target corrispondente al dispositivo scelto e termina con un errore esplicito se manca.

### Web

Installare la versione esatta richiesta:

~~~bash
cargo install trunk --version 0.22.2 --locked
trunk --version
rustup target add wasm32-unknown-unknown
~~~

Le configurazioni Trunk dichiarano `trunk-version = "=0.22.2"` e `build.locked = true`. La prima impone la versione di Trunk; la seconda impedisce che la build aggiorni `Cargo.lock`.

Non è necessario installare manualmente `wasm-bindgen-cli`: Trunk può ricavare la versione coerente con le dipendenze Cargo dal lockfile.

### Android

La compilazione e l'installazione Android del progetto sono previste su Kubuntu/Linux.

Installare Android Studio oppure gli Android SDK Command-line Tools e, tramite SDK Manager, questi componenti:

- Android SDK Platform 37 (attualmente nel canale Preview);
- Android SDK Build-Tools 37.0.0 stabile; la versione 35.0.0 o successiva è necessaria per l'allineamento APK a 16 KB supportato da cargo-apk2;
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

Accettare le licenze SDK. API 37 è attualmente Preview: la build resta quindi legata a un SDK non ancora stabile. Creare in Device Manager un emulatore con AVD name `Medium_Phone_API_37.0`, oppure impostare `ANDROID_AVD_NAME` al nome dell'AVD realmente creato.

Installare cargo-apk2 alla versione esatta:

~~~bash
cargo install --locked cargo-apk2 --version 1.5.0
cargo apk2 --version
~~~

Lo script verifica che sia installata la versione 1.5.0; la sola presenza del comando non è sufficiente.

Configurare l'ambiente in `~/.profile` o `~/.bashrc` (adattare il percorso del JDK se diverso):

~~~bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export ANDROID_JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
~~~

Lo script usa NDK r30 come predefinito per evitare di selezionare automaticamente una beta/preview con numero di versione più alto. Se si vuole usare un'altra versione già installata, impostare esplicitamente `ANDROID_NDK_ROOT` o `NDK_HOME`.

Il JDK 17 è un vincolo attuale dello script Ciao-GUI: lo script controlla sia `java` sia `javac` e rifiuta versioni diverse. Non va interpretato come requisito universale di Android Studio o di ogni progetto Slint.

Per la build Release locale, se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script può creare `~/.android/debug.keystore` per la firma di sviluppo. Non è una chiave per distribuire l'app sul Play Store.

Riferimenti:
- [Slint Android](https://docs.slint.dev/latest/docs/slint/guide/platforms/mobile/android/)
- [Slint API Android: variabili d'ambiente e cargo-apk2](https://docs.slint.dev/latest/docs/rust/slint/android/)
- [cargo-apk2](https://github.com/slint-ui/cargo-apk2)
- [Android NDK: release supportate](https://github.com/android/ndk/wiki)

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

Riferimento: [Slint Windows](https://docs.slint.dev/latest/docs/slint/guide/platforms/desktop/windows/general/).

## macOS VM: desktop, Web e iOS

### Xcode e compatibilità iOS

Serve l'applicazione Xcode completa, non soltanto Command Line Tools: le procedure usano `xcodebuild`, `xcrun`, Simulator e gli strumenti di gestione dei dispositivi.

Il progetto dichiara deployment target iOS **15.0**. La versione di Xcode va scelta anche in base alla versione iOS del dispositivo fisico:

- **Xcode 26.6** è una scelta compatibile con macOS Tahoe 26.2–26.x e supporta dispositivi iOS 15 o successivi.
- **Xcode 27.2** richiede macOS Tahoe 26.6 o successivo, ma la tabella Apple indica supporto dei dispositivi da iOS 17 in poi. Il deployment target iOS 15, da solo, non garantisce quindi che Xcode 27.2 possa installare/debuggare un dispositivo iOS 15.

Per mantenere la compatibilità con dispositivi fisici iOS 15, usare Xcode 26.6. Verificare sempre la tabella Apple prima di aggiornare Xcode.

Dopo l'installazione:

~~~bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
xcodebuild -version
xcode-select -p
xcrun simctl list devices available
~~~

Aprire Xcode almeno una volta e completare l'installazione dei componenti e dei runtime Simulator richiesti.

Riferimento ufficiale: [Apple — Xcode SDKs and system requirements](https://developer.apple.com/xcode/system-requirements/).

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
brew install xcodegen python
xcodegen --version
python3 --version
openssl version
~~~

XcodeGen genera `Ciao-GUI.xcodeproj` da `apps/native/ios/project.yml`; il progetto generato non è la fonte di configurazione. Lo script rigenera il progetto prima della build. Alla data di verifica Homebrew distribuisce XcodeGen 2.49.1, ma il repository non ne controlla ancora la versione.

Per installare in Release su dispositivi iOS 15 o 16 è inoltre necessario `ios-deploy`:

~~~bash
brew install ios-deploy
~~~

Per dispositivi iOS 17 e successivi lo script usa `xcrun devicectl`. La firma su iPhone/iPad fisico richiede un Team selezionato in Xcode; il simulatore non richiede una firma personale.

Riferimenti:
- [XcodeGen Project Spec](https://yonaskolb.github.io/XcodeGen/Docs/ProjectSpec.html)
- [Homebrew: XcodeGen](https://formulae.brew.sh/formula/xcodegen)

## VS Code

Installare VS Code e le estensioni consigliate nel file `.vscode/extensions.json`:

- `rust-lang.rust-analyzer`;
- `Slint.slint`;
- `vadimcn.vscode-lldb`;
- `ms-vscode.wasm-dwarf-debugging`.

Per il debug Web è necessario un browser Chromium supportato da `pwa-chrome` (la configurazione corrente usa Chrome). L'estensione DWARF serve per i breakpoint nel WebAssembly Debug; non sostituisce Trunk o il target Rust `wasm32`.

## Verifiche finali

Su ogni sistema:

~~~bash
rustc --version
cargo --version
rustup show
cargo metadata --locked --no-deps --format-version 1
~~~

Su Kubuntu verificare inoltre `adb`, `emulator`, `java -version`, `javac -version` e `cargo apk2 --version`; su macOS `xcodebuild`, `xcrun`, `xcodegen`, `python3` e `openssl`; su Windows `cl.exe` e `link.exe` da un terminale configurato per MSVC.

La presenza degli strumenti non dimostra da sola che la build sia riuscita: consultare le guide di piattaforma per i test di compilazione e installazione. Le procedure qui descritte non sono ancora state collaudate su installazioni pulite.
