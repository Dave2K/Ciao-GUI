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

Per i test browser Web, la task 30 crea il virtualenv dedicato `build/macos/web-e2e-venv` e installa Playwright e Chromium. La verifica non distruttiva `scripts/check/check-environment.sh` controlla il pacchetto e l'eseguibile del browser.

La toolchain completa Xcode, XcodeGen, i target Rust iOS e i requisiti per dispositivi iOS è descritta in [iOS toolchain](../ios/toolchain.md). Il target WebAssembly e Trunk sono in [Web toolchain](../web/toolchain.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti macOS separati dalle istruzioni iOS/Web.
- **Ultimo aggiornamento:** 2026-12-21 — documentati i prerequisiti Playwright e Chromium per Web E2E.
