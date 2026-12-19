# Struttura canonica del progetto

## Regola generale

La cartella del progetto è `My_Workspace/Ciao-GUI`. Il repository Git coincide con la root `Ciao-GUI`: non esiste un repository annidato in `sources/`.

- `sources/` contiene codice applicativo, crate e asset originali.
- `build/Ciao-GUI-build/` contiene esclusivamente output, cache, log e artefatti locali; l'intera cartella `build/` è esclusa da Git.
- `Ciao-GUI.code-workspace` è nella root del repository ed è versionato.
- `docs/`, `scripts/`, `.vscode/` e i manifest di workspace restano nella root perché descrivono e orchestrano l'intero progetto.

## Albero di riferimento

```text
My_Workspace/
└── Ciao-GUI/
    ├── .git/
    ├── .gitignore
    ├── .editorconfig
    ├── .gitattributes
    ├── Ciao-GUI.code-workspace
    ├── Cargo.toml
    ├── Cargo.lock
    ├── README.md
    ├── .vscode/
    ├── docs/
    ├── scripts/
    ├── sources/
    │   ├── apps/
    │   │   ├── native/
    │   │   ├── web/
    │   │   └── web-server/
    │   ├── crates/
    │   │   ├── ciao-core/
    │   │   ├── ciao-i18n/
    │   │   └── robius-android-env/
    │   └── assets/
    └── build/                         # locale, non versionata
        └── Ciao-GUI-build/
            ├── linux/
            ├── windows/
            ├── macos/
            ├── android/
            └── ios/
```

Le directory `apps`, `crates` e `assets` sono state ricollocate sotto `sources/` mantenendo le loro gerarchie interne. I manifest Cargo e i riferimenti agli asset devono puntare alla nuova posizione.

## Workspace VS Code

Aprire `Ciao-GUI.code-workspace` dalla root del repository. Il file è condiviso su GitHub e usa la cartella del repository come workspace folder; in questo modo task, script e percorsi relativi hanno un'unica radice stabile.

Le configurazioni condivise di task, debug ed estensioni restano in `.vscode/`. Non inserire percorsi assoluti riferiti a un utente, a una lettera di unità o a una VM.

## Directory degli artefatti

La sola radice ammessa per gli output è:

```text
Ciao-GUI/build/Ciao-GUI-build/
```

Il setup crea questa directory e tutte le sottodirectory previste senza cancellare o spostare dati esistenti. La struttura interna per Native, Web, Android e iOS è descritta in [Gestione degli artefatti](build-artifacts.md).

Cargo, Trunk, Gradle, Xcode, rust-analyzer, i bundle e i log devono ricevere percorsi espliciti sotto questa radice. Non devono essere creati output in `sources/`, in `target/` nella root o in cartelle build alternative.

## Regole per le modifiche

1. Nuovo codice applicativo, crate e asset originali vanno in `sources/`.
2. Documentazione generale e script di orchestrazione restano in `docs/` e `scripts/`.
3. Il workspace Cargo resta nella root; i suoi membri puntano ai manifest sotto `sources/`.
4. Il workspace VS Code resta versionato nella root.
5. Gli output generati vanno esclusivamente in `build/Ciao-GUI-build/`.
6. `build/` non deve essere aggiunta a Git.
7. Ogni modifica a manifest, script, task o configurazioni deve aggiornare questa guida e le guide operative coinvolte.
