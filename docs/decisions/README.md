# Decisioni tecniche

Questo documento registra le decisioni che influenzano il modo di lavorare sul Progetto ZERO. Una decisione non va rimessa in discussione senza una motivazione tecnica nuova e una verifica comparativa.

## Filesystem condiviso

**Stato: adottato.**

- Repository e build root sono condivisi tramite SMB tra Kubuntu, Windows e macOS.
- Esiste una sola radice `Ciao-GUI-build`, con sottodirectory separate per target.
- Non si usano cloni locali standard o build root locali alternative.
- **VirtIOFS è disabilitato e non va riproposto.** È stato abbandonato dopo problemi durante l'accesso a più file aperti contemporaneamente. Non ripetere prove già escluse senza richiesta esplicita.

Motivazione: mantenere un unico repository e un'unica radice di artefatti accessibile dalle diverse VM/sistemi, evitando divergenze tra copie.

## Build per target

**Stato: adottato.**

Tutti gli output sono esterni al repository e separati per sistema/target: `linux`, `windows`, `macos`, `web`, `android`, `ios/cargo`, `ios/xcode`. Cargo diretto usa la cartella predefinita `cargo`. Le verifiche CI locali usano `ci` per isolare gli artefatti ordinari.

Non eseguire contemporaneamente più build nella stessa sottocartella.

## CI locale come percorso ordinario

**Stato: adottato.**

La verifica ordinaria si esegue localmente sui sistemi e dispositivi pertinenti. Motivi: ambiente reale, riproducibilità, accesso alle toolchain/SDK locali, diagnosi diretta e indipendenza dalla disponibilità dei runner remoti. La matrice e i comandi canonici sono in [Build e test locali](../testing/local-ci.md).

Una build locale Linux non sostituisce la build Windows/macOS/iOS; ogni piattaforma deve essere verificata nel proprio ambiente.

## Separazione del dominio

**Stato: principio architetturale.**

Il dominio in `ciao-core` non deve dipendere da framework UI o API specifiche di piattaforma. Le UI invocano il dominio; la localizzazione è centralizzata in `ciao-i18n`.

## CodeLLDB

**Stato: configurazione mantenuta; limitazione nota.**

CodeLLDB resta associato a F5 desktop e `sourceLanguages: ["rust"]` resta attivo per i formatter Rust. Su Kubuntu il problema noto è l'ispezione delle variabili dopo aver raggiunto il breakpoint, non il mancato collegamento del debugger. Non eliminare i formatter come correzione permanente. Dettagli e riferimenti upstream in [Problemi noti](../troubleshooting/README.md#codelldb-e-formatter-rust).
