# Setup macOS

## Prerequisiti e installazione

1. Installare **Xcode completo** dal [Mac App Store](https://apps.apple.com/app/xcode/id497799835) o dal portale Apple Developer. I soli Command Line Tools non bastano per `xcodebuild`, Simulator e SDK iOS.
2. Se richiesto, installare anche i Command Line Tools e selezionare Xcode:

```sh
xcode-select --install
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
```

3. Installare Rust stable tramite [rustup](https://rust-lang.org/install):

```sh
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
rustup default stable
rustup component add rustfmt clippy
```

4. Installare Homebrew (se non presente) e gli strumenti richiesti:

```sh
brew install xcodegen
```

Per iPhone con iOS 15/16, lo script Release può richiedere anche `ios-deploy`:

```sh
brew install ios-deploy
```

## Verifica

```sh
sw_vers
xcodebuild -version
xcode-select -p
rustc --version
cargo --version
xcodegen --version
```

## macOS desktop

```sh
bash scripts/macOS-run.sh
```

## iOS

Seguire la guida [iOS](ios.md). Per un dispositivo reale servono account/team Apple, pairing, provisioning e firma configurati in Xcode. Verificare l'architettura del Mac (Apple Silicon o Intel): su Intel il renderer iOS Skia può richiedere compilazione dai sorgenti con Clang, Python 3 e Ninja.

Riferimento Apple: [Installing the Xcode command-line tools](https://developer.apple.com/documentation/xcode/installing-the-command-line-tools).