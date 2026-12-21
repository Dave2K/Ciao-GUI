# Toolchain — Web

**Target:** Leptos CSR / WebAssembly tramite Trunk. Il target Web può essere compilato su Kubuntu, Windows e macOS.

## Rust e WebAssembly

Installare il target Rust:

```bash
rustup target add wasm32-unknown-unknown
```

## Trunk

Installare la versione esatta richiesta:

```bash
cargo install trunk --version 0.22.2 --locked
trunk --version
```

Le configurazioni Trunk dichiarano `trunk-version = "=0.22.2"` e `build.locked = true`. Non è necessario installare manualmente `wasm-bindgen-cli`: Trunk può ricavare dal lockfile la versione coerente con le dipendenze Cargo.

I prerequisiti host sono documentati in [Kubuntu](../kubuntu/toolchain.md), [Windows](../windows/toolchain.md) e [macOS](../macos/toolchain.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti Web estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
