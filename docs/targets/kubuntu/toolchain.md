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

La task 30 richiede Python 3.11 o superiore e installa/aggiorna pip e Playwright nel virtualenv `build/linux/web-e2e-venv`. Prima di installare browser, confronta le directory delle revisioni previste da `playwright install --dry-run chromium` con quelle presenti nell'inventario `playwright install --list`, includendo Chromium, Headless Shell e componenti ausiliari. I controlli diagnostici di toolchain, workspace, sistema operativo e prerequisiti specifici Linux sono integrati in `scripts/setup/update-environment.sh` e vengono eseguiti prima e dopo gli aggiornamenti. Le carenze correggibili automaticamente (Python, pacchetti APT, Playwright e revisioni browser, pacchetti Android SDK/NDK, Gradle e target Rust Android ARM64/x86_64) sono avvisi nella verifica iniziale e diventano errori se persistono nella verifica finale. Non è previsto un helper separato di controllo ambiente.

Su Kubuntu la task 30 gestisce l'intera toolchain Android: JDK 17, SDK Command-line Tools, Platform-Tools/ADB, Emulator, Platform 37.0 Beta, Build-Tools 37.0.0, NDK r30, System Image richiesta dal profilo AVD, target Rust aarch64-linux-android e x86_64-linux-android e Gradle 9.3.1. Per i pacchetti SDK confronta le versioni installate e disponibili prima di scaricare; gli elementi già conformi vengono saltati. La configurazione nominativa dell'AVD resta gestita dall'utente. I target Android 32 bit restano opzionali. La toolchain e le dipendenze Android sono descritte separatamente in [Android toolchain](../android/toolchain.md). Il target WebAssembly è descritto in [Web toolchain](../web/toolchain.md).
