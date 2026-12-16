# Setup Linux / Kubuntu

## Toolchain di base

- Distribuzione Linux supportata dal progetto e ambiente grafico funzionante.
- Rust stable tramite rustup, Cargo e target host.
- `pkg-config`.
- Dipendenze native richieste da Slint/FemtoVG e dal job Linux/WebAssembly.

Pacchetti presenti nel job Linux di riferimento (verificare la disponibilità e i nomi nella versione della distribuzione installata):

```sh
sudo apt install pkg-config libfontconfig1-dev libfreetype6-dev \
  libgl1-mesa-dev libegl1-mesa-dev libvulkan-dev libwayland-dev \
  libx11-dev libx11-xcb-dev libxcb1-dev libxcb-render0-dev \
  libxcb-shape0-dev libxcb-xfixes0-dev libxcursor-dev libxrandr-dev \
  libxi-dev libxinerama-dev libxkbcommon-dev libxkbcommon-x11-dev
```

## Verifica installazione

```sh
rustc --version
cargo --version
rustup show
pkg-config --version
```

## Target supportati

- Linux desktop Native: target host Rust e dipendenze native sopra.
- WebAssembly: `rustup target add wasm32-unknown-unknown`, Trunk 0.22.2 per allineamento al job di packaging.
- Android: seguire [Android](android.md); richiede JDK 17, SDK, NDK e cargo-apk2.
- iOS non si compila su Linux: serve macOS e Xcode.

## Avvio

```sh
bash scripts/linuxOS-run.sh
```

Lo script chiede Debug o Release e avvia l'app senza collegare un debugger. Per i test e la CI locale vedere [local-ci.md](../testing/local-ci.md).
