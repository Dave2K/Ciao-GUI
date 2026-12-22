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

La preparazione automatizzata dell'ambiente è in fase di conversione da Bash a Python. L'inventario dei componenti, le politiche di versione e le responsabilità previste sono mantenuti nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md). Le istruzioni e le dipendenze specifiche del target restano descritte in questa guida e nelle guide Android/Web collegate.


Su Kubuntu la task 30 gestisce l'intera toolchain Android: JDK 17, SDK Command-line Tools, Platform-Tools/ADB, Emulator, Platform 37.0 Beta, Build-Tools 37.0.0, NDK r30, System Image richiesta dal profilo AVD, target Rust aarch64-linux-android e x86_64-linux-android e Gradle 9.3.1. Per i pacchetti SDK confronta le versioni installate e disponibili prima di scaricare; gli elementi già conformi vengono saltati. La configurazione nominativa dell'AVD resta gestita dall'utente. I target Android 32 bit restano opzionali. La toolchain e le dipendenze Android sono descritte separatamente in [Android toolchain](../android/toolchain.md). Il target WebAssembly è descritto in [Web toolchain](../web/toolchain.md).
