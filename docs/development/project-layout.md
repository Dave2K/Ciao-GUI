# Struttura canonica del progetto

## Regola generale

Ogni piattaforma ha un clone locale indipendente della repository. Il repository Git coincide con la root `Ciao-GUI`: non esiste un repository annidato in `sources/`. I percorsi locali ufficiali sono mantenuti esclusivamente in [Workspace e sincronizzazione Git](../comuni/workspace-e-sincronizzazione.md); questa guida non li duplica. Gli script usano percorsi relativi.

- `sources/` contiene codice applicativo, crate e asset originali.
- `build/` contiene esclusivamente output, cache, log e artefatti locali; l'intera cartella è esclusa da Git.
- `build/<piattaforma>/` separa Linux, macOS, Windows, Android e iOS.
- Linux, macOS e Windows hanno directory indipendenti `native/` e `web/`; Android e iOS hanno strutture dedicate.
- I tre workspace versionati nella root sono `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` e `Ciao-GUI.macOS.code-workspace`.
- `docs/`, `scripts/`, `.vscode/` e i manifest di workspace restano nella root.

## Albero di riferimento

```text
clone-locale/
└── Ciao-GUI/
    ├── .git/
    ├── .gitignore
    ├── Ciao-GUI.Kubuntu.code-workspace
    ├── Ciao-GUI.Windows.code-workspace
    ├── Ciao-GUI.macOS.code-workspace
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
        ├── linux/{native,web}/
        ├── macos/{native,web}/
        ├── windows/{native,web}/
        ├── android/{cargo,logs,artifacts,gradle,cache,temp}/
        └── ios/{cargo,logs,artifacts,xcode,cache,temp}/
```

## Workspace VS Code

Aprire dalla root del clone locale il workspace specifico del sistema operativo: `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` oppure `Ciao-GUI.macOS.code-workspace`. Ogni file usa la root del clone come workspace folder; task, script e percorsi relativi hanno così un'unica radice stabile.

Le configurazioni condivise di task, debug ed estensioni restano in `.vscode/`. Non inserire percorsi assoluti riferiti a un utente, a una lettera di unità o a una VM.

## Directory di build

La sola radice degli output generati è `Ciao-GUI/build/`:
- `build/linux/native/`, `build/macos/native/`, `build/windows/native/`: output Native per host.
- `build/<host>/web/`: output Cargo, log e distribuzione Trunk per Web.
- `build/android/`: output Cargo/Gradle/JNI/APK, log, cache e firma locale.
- `build/ios/`: output Cargo, progetto/DerivedData Xcode, log, archive e IPA.

Gli script di preparazione creano le directory previste senza cancellare o spostare dati esistenti. La task VS Code di preparazione può essere eseguita all'apertura del workspace ed è idempotente.

Gli script e le task ufficiali impostano `CARGO_TARGET_DIR` sulla directory della piattaforma e del componente. `.cargo/config.toml` usa `build/cargo` soltanto come fallback per comandi manuali non instradati dagli entry point ufficiali. Non creare output in `sources/` o nella directory `target/` della root.

## Regole

1. Codice applicativo, crate e asset originali vanno in `sources/`.
2. Documentazione e script di orchestrazione restano in `docs/` e `scripts/`.
3. Il workspace Cargo resta nella root; i membri puntano ai manifest sotto `sources/`.
4. Gli output generati vanno esclusivamente in `build/`.
5. `build/` resta esclusa da Git.
6. Ogni modifica a manifest, script, task o configurazioni aggiorna le guide operative coinvolte.
