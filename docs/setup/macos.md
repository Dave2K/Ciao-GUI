# Setup macOS

Questa guida prepara la VM macOS per Native desktop e, installando Xcode completo, anche per i target iOS. Sulla VM x86_64 Intel/Homebrew possono esserci limiti di supporto o formule compilate dai sorgenti: registrare sempre l'esito reale e non assumere tempi o disponibilità dei binari precompilati.

## 1. Toolchain Rust

Installare Rust stable tramite [rustup](https://rust-lang.org/install):

```sh
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
rustup default stable
rustup component add rustfmt clippy
```

Aprire una nuova shell dopo l'installazione e verificare:

```sh
rustc --version
rustc -vV
cargo --version
rustup show
```

Il target host deve corrispondere all'architettura della VM (normalmente `x86_64-apple-darwin` in una VM macOS Intel). Non installare il target Apple Silicon per errore: controllare `rustc -vV`.

## 2. Strumenti Apple: desktop macOS e iOS sono due casi diversi

### Solo macOS desktop

Per compilare il target desktop macOS con Cargo sono necessari Rust e la toolchain/SDK macOS. Gli **Xcode Command Line Tools** forniscono Clang, linker e macOS SDK:

```sh
xcode-select --install
```

La disponibilità di `xcodebuild`, Simulator e degli SDK iOS non è garantita dal solo pacchetto Command Line Tools.

### Anche iOS (simulatore o iPhone): Xcode completo obbligatorio

Per il Progetto ZERO la VM macOS è destinata anche alle verifiche iOS: installare **Xcode completo** dal [Mac App Store](https://apps.apple.com/app/xcode/id497799835) oppure dal portale Apple Developer. Dopo l'installazione:

1. Avviare Xcode almeno una volta e completare il primo avvio.
2. Accettare la licenza e selezionare l'installazione Xcode attiva:

```sh
sudo xcodebuild -license accept
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
```

3. In **Xcode > Settings > Components** installare un runtime **iOS Simulator** compatibile con la versione Xcode. Senza il runtime il progetto può essere compilato, ma non sarà possibile eseguire la verifica interattiva nel simulatore.

Apple documenta installazione e gestione dei componenti in [Xcode — additional components](https://developer.apple.com/documentation/xcode/downloading-and-installing-additional-xcode-components) e l'esecuzione su simulatori/dispositivi in [Running your app](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices).

## 3. Homebrew e strumenti iOS

Homebrew è il package manager usato dalle guide del progetto per gli strumenti accessori. Installarlo dal sito ufficiale:

```sh
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

Seguire anche le istruzioni finali dell'installer per aggiungere `brew` al PATH. Poi installare:

```sh
brew install xcodegen python
```

- **XcodeGen** serve a generare `apps/native/ios/Ciao-GUI.xcodeproj` da `project.yml`.
- **Python 3** è richiesto dallo script iOS per elaborare l'elenco dei dispositivi e i profili.
- Il comando `openssl` è richiesto dallo script iOS come fallback per decodificare i provisioning profile; verificare che sia disponibile con `openssl version`. Installare OpenSSL tramite Homebrew solo se il comando non è disponibile o non supporta l'operazione richiesta.
- **ios-deploy** serve solo per installare una build Release su iPhone con iOS 15/16; per iOS 17+ lo script usa `devicectl`. Installazione facoltativa:

```sh
brew install ios-deploy
```

Nota architettura: Homebrew classifica le configurazioni Intel macOS come Tier 3, non Tier 1. Su una VM Intel alcune formule potrebbero non avere bottle precompilate e venire compilate dai sorgenti. Consultare [requisiti ufficiali Homebrew](https://docs.brew.sh/Installation#macos-requirements).

## 4. Verifica installazione

```sh
sw_vers
uname -m
xcodebuild -version
xcode-select -p
xcrun --find clang
rustc -vV
cargo --version
xcodegen --version
python3 --version
openssl version
```

Se la VM serve anche per iOS:

```sh
xcrun simctl list devices available
xcrun xcdevice list
```

Verificare che nell'elenco sia presente almeno un simulatore iOS disponibile e avviabile.

## 5. Build e avvio macOS desktop

```sh
bash scripts/macOS-run.sh
```

Lo script chiede Debug o Release e avvia l'app senza collegare un debugger. In VS Code sono disponibili le task `Ciao-GUI: run desktop Debug` e `Ciao-GUI: run desktop Release`.

## 6. Build e verifica iOS

Seguire [Setup iOS](ios.md). Il comando principale è:

```sh
bash scripts/iOS-run.sh
```

Per una prova su iPhone reale servono pairing/autorizzazione, account Apple configurato in Xcode e firma/provisioning appropriati. Un Personal Team può essere sufficiente per prove locali compatibili con le sue limitazioni; non è la stessa cosa della firma/distribuzione di produzione.

Su Mac Intel il renderer iOS usa Skia. La guida Slint elenca binari precompilati per varie architetture macOS/iOS; soltanto se la build non trova un binario compatibile e tenta una compilazione dai sorgenti, verificare gli strumenti richiesti da quel percorso (Clang, Python 3 e Ninja). Non installare Ninja preventivamente senza un errore che lo richieda.

## 7. CI locale macOS

Dalla root del repository, dopo aver preparato la toolchain e aperto il repository dalla share SMB:

```sh
export CARGO_TARGET_DIR="../Ciao-GUI-build/macos"
cargo test --locked --workspace
cargo build --locked --release -p ciao-gui-native
cargo build --locked -p ciao-gui-native
```

Questi comandi verificano suite comune, build Native Release e build Native Debug usando la sottocartella macOS della radice condivisa. Per la parte iOS eseguire i comandi e lo script riportati in [Build e test locali](../testing/local-ci.md). Una build macOS superata non certifica iOS; simulatore e dispositivo sono verifiche distinte.
