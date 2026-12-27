# Artefatti di build

Tutti gli output generati da Cargo, Trunk, Gradle, Xcode, packaging e strumenti di sviluppo restano nella directory `build/` del clone locale. È esclusa da Git. Non copiare cache o artefatti tra host: toolchain, ABI, SDK e percorsi possono differire.

La struttura usa sottodirectory per host e target (ad esempio Native Linux/Windows/macOS, Web, Android e iOS). Il layout relativo condiviso è definito in `project.json` → `execution.build_layout`; gli strumenti lo leggono tramite il lettore comune. Le directory assolute del clone e lo stato runtime restano locali.

## Regole

- `build/` è locale e ricreabile; non contiene sorgenti canoniche.
- Non committare file generati, cache, log, APK, IPA, DerivedData o output Trunk.
- Non condividere la stessa directory build tra cloni o piattaforme.
- Conservare i report di test nella directory host prevista dalla suite.
- Prima di cancellare `build/`, assicurarsi che non contenga dati locali non rigenerabili.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).