# Installazione e prerequisiti

Scegliere la guida del sistema operativo sul quale si eseguirà la build. Le istruzioni sono separate perché gli SDK, i compilatori nativi e i sistemi di firma non sono intercambiabili.

- [Linux / Kubuntu](linux.md)
- [Windows](windows.md)
- [macOS](macos.md)
- [WebAssembly](web.md)
- [Android](android.md)
- [iOS](ios.md)

## Regole comuni

- Installare Rust stable tramite rustup; il workspace dichiara Rust 1.95 come versione minima, ma verificare anche la toolchain stable effettivamente usata dal progetto.
- Usare `Cargo.lock` e i comandi con `--locked` per verifiche riproducibili.
- Non installare componenti mancanti automaticamente durante una build di verifica: prima identificare il prerequisito e documentare la versione.
- Mantenere repository e build root sulla condivisione SMB prevista.
- Consultare le pagine specifiche prima di aggiornare SDK, NDK, Xcode o toolchain.
