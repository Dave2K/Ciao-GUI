# Toolchain — macOS desktop

## Installazione iniziale

Per predisporre un Mac/VM nuovo seguire prima la sezione [Nuova installazione — bootstrap dell'host](ambiente.md#nuova-installazione--bootstrap-dellhost). In particolare, la task 30 presuppone che Homebrew, Rustup/Cargo e Xcode completo siano già installati; non è lo strumento che installa questi prerequisiti di base.

## Xcode e Command Line Tools

Ciao-GUI richiede Xcode completo per le operazioni macOS/iOS. Le Command Line Tools sono sufficienti per Git e gli strumenti di compilazione di base, ma non sostituiscono Xcode, `xcodebuild`, `xcrun` e i runtime Simulator.

Verificare la selezione e la versione:

```bash
xcode-select -p
xcodebuild -version
xcrun simctl list devices available
```

Dopo l'installazione o un aggiornamento di Xcode, aprirlo almeno una volta e completare i componenti aggiuntivi richiesti. Se necessario, selezionare esplicitamente `/Applications/Xcode.app/Contents/Developer` con `xcode-select --switch` e accettare la licenza. Xcode è gestito tramite i canali ufficiali Apple; la task 30 lo verifica ma non lo installa né lo aggiorna.

## Rust

Installare inizialmente Rust tramite [rustup](https://rust-lang.org/install/), come descritto nella guida di bootstrap. Verificare:

```bash
rustup --version
rustc --version
cargo --version
rustup show active-toolchain
```

La task 30 aggiorna rustup quando possibile e la toolchain stable, installa rustfmt/clippy e i target dichiarati in `project.json`: WebAssembly, iOS device e simulatore per l'architettura dell'host. Su Apple Silicon il target Simulator è `aarch64-apple-ios-sim`; il target device è `aarch64-apple-ios`.

## Homebrew e strumenti di progetto

Homebrew deve essere installato e disponibile nel PATH prima di eseguire la task 30. La task aggiorna l'indice Homebrew e installa/aggiorna soltanto le formule configurate in `project.json`: `bash`, `python`, `xcodegen`, `ios-deploy`, `openssl@3` e `python@3.14` per Playwright. Non esegue un aggiornamento globale di tutte le formule o dei cask presenti sul Mac.

Trunk viene installato/aggiornato tramite Cargo secondo la configurazione del progetto. Le estensioni VS Code vengono aggiornate dalla CLI `code`; l'applicazione Visual Studio Code rimane aggiornata tramite il proprio meccanismo di aggiornamento.

## Web E2E

Per il Web E2E la task 30 gestisce la formula Homebrew `python@3.14` e predispone il virtualenv isolato `build/macos/web-e2e-venv` con Playwright e Chromium, usando la versione Python esplicita dichiarata in `project.json`. Questo ambiente è separato dal Python generale usato dagli altri script.

La toolchain iOS completa, XcodeGen e i requisiti per dispositivi iOS sono descritti in [iOS toolchain](../ios/toolchain.md). Il target WebAssembly e Trunk sono approfonditi in [Web toolchain](../web/toolchain.md).
