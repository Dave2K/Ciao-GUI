# Directory locale degli artefatti: build/

## Regola generale

Tutti gli output generati da Cargo, Trunk, Gradle, Xcode, packaging e strumenti di sviluppo devono restare sotto `build/`. La directory è interna alla root del repository ma è esclusa da Git tramite `.gitignore`.

La struttura è unica e non contiene il livello intermedio `Ciao-GUI-build/`:

```text
build/
├── target/       # CARGO_TARGET_DIR unico
├── logs/         # log separati per host e piattaforma
├── cache/        # cache Gradle, Xcode e strumenti
└── artifacts/    # distribuzioni, bundle, archivi e pacchetti
```

## Directory Cargo

La configurazione `.cargo/config.toml` imposta il percorso predefinito e gli script/task lo esplicitano anche tramite:

```text
CARGO_TARGET_DIR=<repository>/build/target
```

Cargo crea al suo interno le sottodirectory `debug/`, `release/` e quelle relative ai target Rust. Lo script di preparazione crea già `build/target/`, `debug/` e `release/` vuote, senza eseguire Cargo.

Poiché Kubuntu, Windows e macOS condividono la stessa directory, non avviare compilazioni simultanee da host diversi. Prima di iniziare una build su un altro sistema, attendere che ogni processo Cargo/Trunk/Xcode/Gradle sul sistema precedente sia terminato.

## Log, cache e artefatti

- `build/logs/linux/`, `build/logs/windows/`, `build/logs/macos/`: log Native e Web per host.
- `build/logs/android/` e `build/logs/ios/`: log delle procedure mobili.
- `build/cache/android/`: Gradle, download e firma di sviluppo locale.
- `build/cache/ios/`: DerivedData Xcode e staging temporanea.
- `build/artifacts/<host>/web/dist/`: distribuzioni Web.
- `build/artifacts/macos/native/app/`: bundle macOS.
- `build/artifacts/android/`: output Gradle e librerie JNI.
- `build/artifacts/ios/`: progetto Xcode generato, archivi e pacchetti IPA.

I percorsi specifici sono predisposti da `scripts/setup-build.sh` su Kubuntu/macOS e da `scripts/setup-build.ps1` su Windows. Gli script sono idempotenti: creano directory mancanti e non cancellano o spostano file esistenti.

## Inizializzazione

Dopo un clone iniziale, aprire il workspace versionato della piattaforma. La task VS Code **Ciao-GUI: prepara directory build** è configurata per l'apertura del workspace (`runOn: folderOpen`) e crea la struttura vuota. VS Code richiede che il workspace sia considerato attendibile e che l'utente autorizzi le attività automatiche; nelle versioni recenti tale autorizzazione è disabilitata per impostazione predefinita e non può essere forzata dal file workspace. La stessa operazione può essere eseguita manualmente:

- Kubuntu/macOS: `bash scripts/setup-build.sh`
- Windows: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-build.ps1`

La preparazione non esegue build, test o run. Non occorre ripeterla dopo un normale `git pull`.

## Regole

1. Non creare `target/` nella root del repository o sotto `sources/`.
2. Non reintrodurre `Ciao-GUI-build/`.
3. Non aggiungere `build/` a Git.
4. Non cancellare cache o artefatti mentre gli strumenti sono in esecuzione.
5. Non usare contemporaneamente la directory Cargo condivisa da più host.
