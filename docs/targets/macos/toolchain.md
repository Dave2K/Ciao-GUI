# Toolchain — macOS desktop

## Prerequisiti

Installare Rust tramite rustup:

```bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustc --version
cargo --version
```

Per lo sviluppo desktop macOS usare gli strumenti Xcode/Command Line Tools richiesti dal backend e verificare la configurazione attiva con:

```bash
xcode-select -p
xcodebuild -version
```

La task 30 integra nello script di aggiornamento i controlli diagnostici iniziali e finali e aggiorna gli strumenti macOS richiesti da Ciao-GUI. Per il Web E2E gestisce anche la formula Homebrew `python@3.14` e predispone il virtualenv isolato `build/macos/web-e2e-venv` con Playwright e Chromium, usando la versione Python esplicita dichiarata in `project.json`. Questo ambiente è separato dal Python generale usato dagli altri script.

La toolchain completa Xcode, XcodeGen, i target Rust iOS e i requisiti per dispositivi iOS è descritta in [iOS toolchain](../ios/toolchain.md). Il target WebAssembly e Trunk sono in [Web toolchain](../web/toolchain.md).
