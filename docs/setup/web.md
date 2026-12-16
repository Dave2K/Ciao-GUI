# Setup WebAssembly

## Prerequisiti

- Rust stable tramite rustup.
- Target Rust `wasm32-unknown-unknown`.
- Trunk 0.22.2 per allineare il packaging alla configurazione CI di riferimento.
- Browser moderno. Per debug Rust/WebAssembly in VS Code: Chrome e l'estensione WebAssembly DWARF Debugging (`ms-vscode.wasm-dwarf-debugging`).

## Installazione

```sh
rustup target add wasm32-unknown-unknown
cargo install trunk --locked --version 0.22.2
```

## Avvio

```sh
bash scripts/webOS-run.sh
```

Lo script chiede Debug o Release e avvia Trunk su http://127.0.0.1:8080. Arrestare il server con Ctrl+C.

Per Debug con DWARF, VS Code usa la configurazione Chrome dedicata e i file `Trunk.debug.toml` / `index.debug.html`. Non usare CodeLLDB per WebAssembly.
