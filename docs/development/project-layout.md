# Struttura canonica del progetto

## Regola generale

Ogni piattaforma ha un clone locale indipendente della repository. Il repository Git coincide con la root `Ciao-GUI`: non esiste un repository annidato in `sources/`. Le root locali correnti sono Kubuntu `/home/davide/My_Workspace/repos/Ciao-GUI`, Windows `C:\Users\Davide\Desktop\repos\Ciao-GUI` e macOS `/Volumes/My_Workspace/repos/Ciao-GUI`. Sono tre cloni indipendenti; gli script usano percorsi relativi.

- `sources/` contiene codice applicativo, crate e asset originali.
- `build/` contiene esclusivamente output, cache, log e artefatti locali; l'intera cartella è esclusa da Git.
- `build/<piattaforma>/` separa Linux, macOS, Windows, Android e iOS.
- Linux, macOS e Windows hanno directory indipendenti `native/` e `web/`; Android e iOS hanno strutture dedicate.
- Ogni componente separa `cargo/`, `logs/`, `artifacts/`, `cache/` e `temp/` secondo le proprie esigenze.
- I tre workspace versionati nella root sono `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` e `Ciao-GUI.macOS.code-workspace`.
- `docs/`, `scripts/`, `.vscode/` e i manifest di workspace restano nella root. L'organizzazione interna di `scripts/` è descritta in [`scripts/README.md`](../../scripts/README.md).

## Albero di riferimento

```text
clone-locale/
└── Ciao-GUI/
    ├── .git/
    ├── .gitignore
    ├── Ciao-GUI.Kubuntu.code-workspace\n    ├── Ciao-GUI.Windows.code-workspace\n    ├── Ciao-GUI.macOS.code-workspace
    ├── Cargo.toml
    ├── Cargo.lock
    ├── README.md
    ├── .vscode/
    ├── docs/
    ├── scripts/
    │   ├── build/                 # helper di compilazione
    │   ├── check/                 # controlli ambiente
    │   ├── configure/google-drive/ # configurazione OAuth
    │   ├── diagnostics/           # raccolta incidenti
    │   ├── lib/                   # helper condivisi
    │   ├── run/                   # launcher per piattaforma
    │   ├── setup/                 # setup e aggiornamenti
    │   └── test/                  # suite e test locali
    ├── sources/
    │   ├── apps/
    │   ├── crates/
    │   └── assets/
    └── build/                         # locale, non versionata
        ├── linux/{native,web}/
        ├── macos/{native,web}/
        ├── windows/{native,web}/
        ├── android/{cargo,logs,artifacts,gradle,cache,temp}/
        └── ios/{cargo,logs,artifacts,xcode,cache,temp}/
```

Le directory `apps`, `crates` e `assets` sono collocate sotto `sources/`. I manifest Cargo e i riferimenti agli asset puntano alla nuova posizione.

## Workspace VS Code

Aprire dalla root del clone locale il workspace specifico del sistema operativo: `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` oppure `Ciao-GUI.macOS.code-workspace`. Ogni file usa la root del clone come workspace folder; task, script e percorsi relativi hanno così un'unica radice stabile.

Le configurazioni condivise di task, debug ed estensioni restano in `.vscode/`. Non inserire percorsi assoluti riferiti a un utente, a una lettera di unità o a una VM.

## Directory di build

La sola radice degli output generati è `Ciao-GUI/build/`:

- `build/linux/native/`, `build/macos/native/`, `build/windows/native/`: output Native per host.
- `build/<host>/web/`: output Cargo, log e distribuzione Trunk per Web.
- `build/android/`: output Cargo/Gradle/JNI/APK, log, cache e firma locale.
- `build/ios/`: output Cargo, progetto/DerivedData Xcode, log, archive e IPA.

Gli script di preparazione creano tutte le directory previste, incluse quelle vuote, senza cancellare o spostare dati esistenti. La task VS Code di preparazione viene proposta automaticamente all'apertura del workspace. La procedura è idempotente.

Gli script e le task ufficiali impostano `CARGO_TARGET_DIR` sulla directory della piattaforma e del componente. `.cargo/config.toml` usa `build/cargo` soltanto come fallback per comandi manuali non instradati dagli entry point ufficiali. Non devono essere creati output in `sources/` o nella directory `target/` della root.

## Regole per le modifiche

1. Nuovo codice applicativo, crate e asset originali vanno in `sources/`.
2. Documentazione generale e script di orchestrazione restano in `docs/` e `scripts/`.
3. Il workspace Cargo resta nella root; i suoi membri puntano ai manifest sotto `sources/`.
4. Il workspace VS Code resta versionato nella root.
5. Gli output generati vanno esclusivamente in `build/`, nelle directory specifiche della piattaforma e del componente.
6. `build/` non deve essere aggiunta a Git.
7. Ogni modifica a manifest, script, task o configurazioni deve aggiornare questa guida e le guide operative coinvolte.
