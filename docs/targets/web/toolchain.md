# Toolchain — Web

**Target:** Leptos CSR / WebAssembly tramite Trunk. Il target Web può essere compilato su Kubuntu, Windows e macOS.

## Rust e WebAssembly

Installare il target Rust:

```bash
rustup target add wasm32-unknown-unknown
```

## Trunk

Installare l'ultima versione stabile disponibile:

```bash
cargo install trunk --locked
trunk --version
```

Le configurazioni Trunk dichiarano `trunk-version = ">=0.22.2"` e `build.locked = true`: 0.22.2 è la versione minima supportata dal progetto, mentre l’installazione segue l’ultima release stabile. La guida ufficiale specifica che `trunk-version` usa requisiti di versione in formato Cargo. L’uso di una release successiva richiede comunque la verifica della build Web: il vincolo minimo evita di bloccare artificialmente l’aggiornamento, ma non garantisce da solo la compatibilità futura. Non è necessario installare manualmente `wasm-bindgen-cli`: Trunk può ricavare dal lockfile la versione coerente con le dipendenze Cargo.

I prerequisiti host sono documentati in [Kubuntu](../kubuntu/toolchain.md), [Windows](../windows/toolchain.md) e [macOS](../macos/toolchain.md).

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti Web estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — Trunk allineato alla policy `latest`, con versione minima di progetto 0.22.2.
