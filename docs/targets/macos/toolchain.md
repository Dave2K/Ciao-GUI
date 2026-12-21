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

La task 30 integra nello script di aggiornamento i controlli diagnostici iniziali e finali e aggiorna gli strumenti macOS richiesti da Ciao-GUI. Non installa un virtualenv Playwright: l'E2E Web non è ancora integrato nella suite macOS. Quando la copertura sarà portata su questo host, i relativi prerequisiti verranno aggiunti insieme all'integrazione del test.

La toolchain completa Xcode, XcodeGen, i target Rust iOS e i requisiti per dispositivi iOS è descritta in [iOS toolchain](../ios/toolchain.md). Il target WebAssembly e Trunk sono in [Web toolchain](../web/toolchain.md).
