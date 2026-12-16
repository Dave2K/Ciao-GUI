# Setup Linux / Kubuntu

## Toolchain di base

1. Installare Rust stable tramite [rustup](https://rust-lang.org/install/):

```sh
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh
rustup default stable
rustup component add rustfmt clippy
```

2. Installare le dipendenze native richieste da Slint/FemtoVG e dal job Linux/WebAssembly. Pacchetti di riferimento per Ubuntu/Kubuntu:

```sh
sudo apt update
sudo apt install pkg-config libfontconfig1-dev libfreetype6-dev \
  libgl1-mesa-dev libegl1-mesa-dev libvulkan-dev libwayland-dev \
  libx11-dev libx11-xcb-dev libxcb1-dev libxcb-render0-dev \
  libxcb-shape0-dev libxcb-xfixes0-dev libxcursor-dev libxrandr-dev \
  libxi-dev libxinerama-dev libxkbcommon-dev libxkbcommon-x11-dev
```

3. Per WebAssembly installare target e Trunk:

```sh
rustup target add wasm32-unknown-unknown
cargo install trunk --locked --version 0.22.2
```

## Verifica installazione

```sh
rustc --version
cargo --version
rustup show
pkg-config --version
trunk --version
```

## Target supportati

- Linux desktop Native: target host Rust e dipendenze native sopra.
- WebAssembly: target `wasm32-unknown-unknown` e Trunk.
- Android: seguire [Android](android.md); richiede JDK 17, SDK, NDK e cargo-apk2.
- iOS non si compila su Linux: serve macOS e Xcode.

## Avvio

```sh
bash scripts/linuxOS-run.sh
```

Lo script chiede Debug o Release e avvia l'app senza collegare un debugger. Per i test e la CI locale vedere [Build e test locali](../testing/local-ci.md).

Per aggiornare o gestire Rust usare la [documentazione ufficiale rustup](https://rust-lang.github.io/rustup/).