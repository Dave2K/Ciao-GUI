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

## Rust e test Web

Installare Rust tramite rustup:

```bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustc --version
cargo --version
```

La preparazione automatizzata dell'ambiente Linux è implementata in Python in `scripts/setup/update-environment/update-environment.py`. L'inventario dei componenti, le politiche di versione e le responsabilità sono mantenuti nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md). Le istruzioni e le dipendenze specifiche del target restano descritte in questa guida e nelle guide Android/Web collegate.


La toolchain e le dipendenze Android sono descritte separatamente in [Android toolchain](../android/toolchain.md). Il target WebAssembly è descritto in [Web toolchain](../web/toolchain.md).
