# Directory locale degli artefatti: build/

## Regola generale

Tutti gli output generati da Cargo, Trunk, Gradle, Xcode, packaging e strumenti di sviluppo restano sotto `build/`. La directory è esclusa da Git tramite `.gitignore`.

La prima directory identifica la piattaforma di destinazione. Per Linux, macOS e Windows, `native` e `web` sono componenti separati; Android e iOS hanno ciascuno una propria struttura.

```text
build/
├── linux/
│   ├── native/{cargo,logs,artifacts,cache,temp}/
│   └── web/{cargo,logs,artifacts/dist,cache,temp}/
├── macos/
│   ├── native/{cargo,logs,artifacts/app,cache,temp}/
│   └── web/{cargo,logs,artifacts/dist,cache,temp}/
├── windows/
│   ├── native/{cargo,logs,artifacts,cache,temp}/
│   └── web/{cargo,logs,artifacts/dist,cache,temp}/
├── android/
│   ├── cargo/
│   ├── logs/{debug,release}/
│   ├── artifacts/{apk,aab,jniLibs}/
│   ├── gradle/build/
│   ├── cache/{tools/gradle,downloads,gradle,signing}/
│   └── temp/
└── ios/
    ├── cargo/
    ├── logs/{debug,release}/
    ├── artifacts/{app,archive,ipa}/
    ├── xcode/{project,DerivedData}/
    ├── cache/
    └── temp/
```

## Directory Cargo

Gli script e le task ufficiali impostano `CARGO_TARGET_DIR` per ogni piattaforma e componente:

- `build/linux/native/cargo`, `build/macos/native/cargo`, `build/windows/native/cargo`;
- `build/linux/web/cargo`, `build/macos/web/cargo`, `build/windows/web/cargo`;
- `build/android/cargo` e `build/ios/cargo`.

Cargo crea sotto ciascuna directory le proprie cartelle `debug/`, `release/` e quelle dei target Rust (triple). Non si aggiungono manualmente livelli duplicati per profilo. Rust Analyzer usa una sottodirectory `rust-analyzer` del target Native dell'host, configurata nei rispettivi file `.code-workspace`.

`.cargo/config.toml` definisce `build/cargo` soltanto come fallback per comandi Cargo manuali che non passano dagli entry point ufficiali. Per mantenere l'isolamento, le build operative vanno avviate tramite gli script o le task documentate, che impostano il percorso specifico.

## Log, cache e artefatti

- Desktop Native: `build/<host>/native/logs/{debug,release}/`; Cargo scrive in `build/<host>/native/cargo/`. Su Linux, stdout e stderr delle build Native sono conservati nel log cumulativo `cargo-build.log` del profilo, mantenendo l'output nel terminale.
- Web: `build/<host>/web/logs/{debug,release}/`, Cargo in `web/cargo/` e distribuzione Trunk in `web/artifacts/dist/`.
- Android: log per profilo, output Cargo dedicato, build intermedi Gradle in `gradle/build/`, JNI in `artifacts/jniLibs/`, APK esportato in `artifacts/apk/`, strumenti/download/cache e keystore locale in `cache/`.
- iOS: log per profilo, output Cargo in `cargo/`, progetto generato e DerivedData in `xcode/`, archivi e IPA in `artifacts/`, staging e file temporanei in `temp/`.
- macOS Native conserva il bundle applicativo in `build/macos/native/artifacts/app/`.

I log runtime Android sono raccolti da Logcat e quelli iOS dalla console Xcode/dispositivo; i log degli script e delle build sono conservati nelle rispettive directory `logs/<profilo>/`.

## Inizializzazione

Dopo un clone iniziale, eseguire `scripts/setup/setup-build.sh` su Linux/macOS oppure `scripts/setup/setup-build.ps1` su Windows. Gli script predispongono le directory per tutte le piattaforme, sono idempotenti e non cancellano o spostano file esistenti. La task VS Code **Ciao-GUI: prepara directory build** richiama lo script all'apertura del workspace quando le attività automatiche sono autorizzate.

Non occorre ripetere la preparazione dopo un normale pull.

## Isolamento tra host

Ogni piattaforma usa un clone locale indipendente e una propria directory `build/`. Non condividere directory di output, cache o artefatti tramite SMB o altri mount. Le build possono essere eseguite su host distinti senza accedere alla stessa working tree; resta necessario non avviare processi concorrenti sullo stesso clone e non cancellare cache mentre gli strumenti sono in esecuzione.

## Regole

1. Non creare output in `target/` nella root o sotto `sources/`.
2. Non reintrodurre una directory esterna `Ciao-GUI-build/`.
3. Non aggiungere `build/` a Git.
4. Non cancellare cache o artefatti mentre gli strumenti sono in esecuzione.
5. Usare gli entry point ufficiali, che selezionano `CARGO_TARGET_DIR` e i log corretti.
