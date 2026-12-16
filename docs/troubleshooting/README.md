# Problemi noti e lezioni apprese

Questa pagina evita di ripetere diagnosi e tentativi già eseguiti. Ogni voce distingue fatti osservati da ipotesi e indica cosa non va riproposto senza nuove evidenze.

## CodeLLDB e formatter Rust

**Stato:** workaround diagnostico noto; causa locale completa non certificata.

**Ambiente:** problema riprodotto su Kubuntu con VS Code/CodeLLDB e formatter Rust attivi.

**Sintomo:** CodeLLDB avvia la sessione e può raggiungere il breakpoint. Il blocco si manifesta quando VS Code chiede l'ispezione delle variabili Rust: il pannello Variables può restare in caricamento e il processo debugger può consumare CPU/memoria.

**Configurazione da mantenere:**
- `launch.json` usa `type: "lldb"`;
- `sourceLanguages: ["rust"]` abilita i formatter Rust;
- CodeLLDB resta collegato a F5.

**Non fare:** non descrivere il debugger come completamente non funzionante; non scollegare CodeLLDB da F5; non rimuovere permanentemente `sourceLanguages` per nascondere il sintomo. La rimozione può essere una prova diagnostica temporanea, ma sacrifica la visualizzazione arricchita Rust e non risolve la causa.

**Riferimenti upstream da ricontrollare prima di nuove conclusioni:**
- [CodeLLDB issue #1420](https://github.com/vadimcn/codelldb/issues/1420): blocco nell'ispezione delle variabili su Linux.
- [CodeLLDB PR #1413](https://github.com/vadimcn/codelldb/pull/1413): proposta di timeout per valutazione variabile.
- [LLVM issue #233456](https://github.com/llvm/llvm-project/issues/233456): interpretazione di alcuni enum Rust/DWARF.
- [Rust issue #164588](https://github.com/rust-lang/rust/issues/164588) e [PR #165113](https://github.com/rust-lang/rust/pull/165113): formatter di stringhe Rust e protezione sulle letture.

Questi riferimenti sono piste compatibili con i sintomi, non prova conclusiva della causa radice nel singolo ambiente. Ricontrollare stato e versioni upstream prima di dichiarare il problema risolto.

## VirtIOFS / filesystem condiviso

**Stato:** escluso.

VirtIOFS è stato disabilitato dopo problemi con accessi concorrenti a più file aperti durante il normale sviluppo/build. Non proporlo come alternativa né riaprire la stessa prova. Usare SMB e la radice condivisa `Ciao-GUI-build`.

Se compaiono errori I/O, controllare prima condivisione SMB, permessi, percorso effettivo e `CARGO_TARGET_DIR`; non cancellare cache alla cieca.

## Debug WebAssembly

**Stato:** flusso separato dal debug desktop.

Il debug Web usa Chrome e WebAssembly DWARF Debugging. I simboli devono essere conservati nel modulo; la configurazione Debug usa `Trunk.debug.toml` e `index.debug.html`. I breakpoint possono risolversi dopo il caricamento del modulo. CodeLLDB non è il debugger Web.

## Android

**Stato:** procedura specifica.

Lo script Android richiede JDK 17, SDK, NDK e cargo-apk2. La build dell'APK non prova installazione/avvio: eseguire separatamente lo script su emulatore o dispositivo autorizzato. Non confondere chiave locale di sviluppo con firma di produzione.

## iOS

**Stato:** procedura specifica macOS/Xcode.

La build senza firma per simulatore/dispositivo non prova pairing, provisioning o firma. Debug e breakpoint sono gestiti da Xcode/LLDB. Per iOS 15/16 su dispositivo può essere necessario ios-deploy; iOS 17+ usa devicectl.

## Regola per nuove segnalazioni

Aggiungere ogni problema con ambiente/versioni, sintomo riproducibile, diagnosi (fatti vs ipotesi), tentativi falliti, workaround, stato e test di chiusura. Rimuovere una voce solo quando la correzione è verificata negli ambienti interessati.
