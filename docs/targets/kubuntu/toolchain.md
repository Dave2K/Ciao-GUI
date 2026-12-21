# Toolchain — Kubuntu / Linux desktop

## Dipendenze desktop

Il backend desktop Linux usa Winit con FemtoVG e X11/Wayland; il file picker usa `rfd` con XDG Desktop Portal.

```bash
sudo apt update
sudo apt install --no-install-recommends \
  build-essential pkg-config git curl \
  libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev \
  libwayland-dev libxkbcommon-dev libfontconfig-dev
```

Non installare GTK3/GTK4 come dipendenza di compilazione: il file picker usa XDG Desktop Portal. A runtime deve essere disponibile un portale compatibile (su Kubuntu, normalmente l'integrazione KDE).

## Rust

Installare Rust tramite rustup:

```bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustc --version
cargo --version
```

Per i test browser Web, la task 30 crea il virtualenv dedicato `build/linux/web-e2e-venv` e installa Playwright e Chromium. La verifica non distruttiva `scripts/check/check-environment.sh` controlla il pacchetto e l'eseguibile del browser.

La toolchain e le dipendenze Android sono descritte separatamente in [Android toolchain](../android/toolchain.md). Il target WebAssembly è descritto in [Web toolchain](../web/toolchain.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti Linux estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 — documentati i prerequisiti Playwright e Chromium per Web E2E.
