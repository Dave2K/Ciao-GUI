# Struttura canonica del progetto

## Regola generale

La cartella del progetto è `My_Workspace/Ciao-GUI`. Il repository Git coincide con la root `Ciao-GUI`: non esiste un repository annidato in `sources/`.

- `sources/` contiene codice applicativo, crate e asset originali.
- `build/` contiene esclusivamente output, cache, log e artefatti locali; l'intera cartella è esclusa da Git.
- `build/target/` è l'unica directory Cargo, condivisa da tutte le configurazioni del progetto.
- `build/logs/`, `build/cache/` e `build/artifacts/` separano rispettivamente log, cache e prodotti generati.
- `Ciao-GUI.code-workspace` è nella root del repository ed è versionato.
- `docs/`, `scripts/`, `.vscode/` e i manifest di workspace restano nella root.

## Albero di riferimento

```text
My_Workspace/
└── Ciao-GUI/
    ├── .git/
    ├── .gitignore
    ├── Ciao-GUI.code-workspace
    ├── Cargo.toml
    ├── Cargo.lock
    ├── README.md
    ├── .vscode/
    ├── docs/
    ├── scripts/
    ├── sources/
    │   ├── apps/
    │   ├── crates/
    │   └── assets/
    └── build/                         # locale, non versionata
        ├── target/                    # CARGO_TARGET_DIR
        │   ├── debug/
        │   ├── release/
        │   └── rust-analyzer/
        ├── logs/
        │   ├── linux/
        │   ├── windows/
        │   ├── macos/
        │   ├── android/
        │   └── ios/
        ├── cache/
        │   ├── android/
        │   └── ios/
        └── artifacts/
            ├── linux/
            ├── windows/
            ├── macos/
            ├── android/
            └── ios/
```

Le directory `apps`, `crates` e `assets` sono collocate sotto `sources/`. I manifest Cargo e i riferimenti agli asset puntano alla nuova posizione.

## Workspace VS Code

Aprire `Ciao-GUI.code-workspace` dalla root del repository. Il file è condiviso su GitHub e usa la cartella del repository come workspace folder; task, script e percorsi relativi hanno così un'unica radice stabile.

Le configurazioni condivise di task, debug ed estensioni restano in `.vscode/`. Non inserire percorsi assoluti riferiti a un utente, a una lettera di unità o a una VM.

## Directory di build

La sola radice degli output generati è `Ciao-GUI/build/`:

- `build/target/`: output Cargo per Native, Web, Android e iOS.
- `build/logs/`: log separati per sistema e componente.
- `build/cache/`: cache di strumenti esterni, Gradle, Xcode e rust-analyzer.
- `build/artifacts/`: bundle, distribuzioni, staging persistente, archivi e pacchetti.

Gli script di preparazione creano tutte le directory previste, incluse quelle vuote, senza cancellare o spostare dati esistenti. La task VS Code di preparazione viene proposta automaticamente all'apertura del workspace. La procedura è idempotente.

La configurazione versionata `.cargo/config.toml` imposta `build/target` come directory Cargo predefinita; gli script esportano anche `CARGO_TARGET_DIR=build/target` in modo esplicito. Non devono essere creati output in `sources/`, in `target/` nella root o in directory build alternative.

## Regole per le modifiche

1. Nuovo codice applicativo, crate e asset originali vanno in `sources/`.
2. Documentazione generale e script di orchestrazione restano in `docs/` e `scripts/`.
3. Il workspace Cargo resta nella root; i suoi membri puntano ai manifest sotto `sources/`.
4. Il workspace VS Code resta versionato nella root.
5. Gli output generati vanno esclusivamente in `build/`, nelle quattro directory previste.
6. `build/` non deve essere aggiunta a Git.
7. Ogni modifica a manifest, script, task o configurazioni deve aggiornare questa guida e le guide operative coinvolte.
