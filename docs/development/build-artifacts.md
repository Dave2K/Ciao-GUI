# Directory locale degli artefatti: build/Ciao-GUI-build

## Regola vincolante

**Tutti gli artefatti generati da build, test, packaging, strumenti di sviluppo e log di build devono risiedere esclusivamente in `build/Ciao-GUI-build`.**

La directory è interna alla root del repository `Ciao-GUI`, ma è esclusa da Git tramite `.gitignore`. Nessun target può usare `Ciao-GUI/target`, una directory build locale alternativa o una cartella di output esterna diversa da `build/Ciao-GUI-build`.

La radice viene calcolata dalla root effettiva del repository, non dalla directory corrente:

- Kubuntu: `~/My_Workspace/Ciao-GUI/build/Ciao-GUI-build`
- Windows: `W:\Ciao-GUI\build\Ciao-GUI-build`
- macOS: `/Volumes/My_Workspace/Ciao-GUI/build/Ciao-GUI-build`

Su macOS non si usa più `$HOME/Library/Developer/Ciao-GUI/Build`. La build macOS e quella iOS sono entrambe nella directory condivisa `build/Ciao-GUI-build`, in sottocartelle distinte.

## Struttura canonica

```text
build/Ciao-GUI-build/
├── linux/
│   ├── native/
│   │   ├── cargo/
│   │   │   ├── debug/
│   │   │   ├── release/
│   │   │   └── rust-analyzer/
│   │   └── logs/
│   └── web/
│       ├── cargo/
│       │   ├── debug/
│       │   │   └── ...
│       │   └── release/
│       ├── dist/
│       └── logs/
├── windows/
│   ├── native/
│   │   ├── cargo/
│   │   │   ├── debug/
│   │   │   ├── release/
│   │   │   └── rust-analyzer/
│   │   └── logs/
│   └── web/
│       ├── cargo/
│       │   ├── debug/
│       │   │   └── ...
│       │   └── release/
│       ├── dist/
│       └── logs/
├── macos/
│   ├── native/
│   │   ├── cargo/
│   │   │   ├── debug/
│   │   │   ├── release/
│   │   │   └── rust-analyzer/
│   │   ├── app/
│   │   │   └── Ciao-GUI.app/
│   │   └── logs/
│   └── web/
│       ├── cargo/
│       │   ├── debug/
│       │   │   └── ...
│       │   └── release/
│       ├── dist/
│       └── logs/
├── android/
│   ├── cargo/
│   │   ├── debug/
│   │   └── release/
│   ├── downloads/
│   ├── gradle/
│   │   ├── user-home/
│   │   ├── project-cache/
│   │   └── build/
│   ├── jniLibs/
│   ├── logs/
│   ├── signing/
│   └── tools/
│       └── gradle/
└── ios/
    ├── cargo/
    │   ├── debug/
    │   └── release/
    ├── logs/
    ├── staging/
    ├── archive/
    ├── ipa/
    └── xcode/
        ├── project/
        └── DerivedData/
```

Ogni directory Cargo viene predisposta dallo script di setup con entrambe le sottodirectory `debug/` e `release/`, anche prima della prima compilazione. Il setup verifica poi che tutte e due esistano per ogni root Cargo (Linux Native/Web, Windows Native/Web, macOS Native/Web, Android e iOS). Cargo popolerà queste directory con gli artefatti al primo build del profilo corrispondente; la loro presenza iniziale non implica che una build sia già stata eseguita.

La sottodirectory `rust-analyzer/` viene predisposta sotto ciascuna directory Cargo Native. rust-analyzer la usa come destinazione separata per Flycheck, build script e proc-macro; non è una directory di build dell'applicazione.

## Confini dei target

| Target | Directory principale | Operazioni |
|---|---|---|
| Linux Native | `linux/native` | Cargo in `cargo`, cache rust-analyzer in `cargo/rust-analyzer`, log in `logs` |
| Windows Native | `windows/native` | Cargo in `cargo`, cache rust-analyzer in `cargo/rust-analyzer`, log in `logs` |
| macOS Native | `macos/native` | Cargo in `cargo`, cache rust-analyzer in `cargo/rust-analyzer`, bundle in `app`, log in `logs` |
| Web su Linux | `linux/web` | Cargo, dist e log Web |
| Web su Windows | `windows/web` | Cargo, dist e log Web |
| Web su macOS | `macos/web` | Cargo, dist e log Web |
| Android | `android` | Cargo, Gradle, JNI, download, strumenti, keystore locale di sviluppo e log |
| iOS | `ios` | Cargo, progetto Xcode generato, DerivedData, staging, archivi `.xcarchive`, pacchetti `.ipa` e log |

Android e iOS sono target autonomi: **Android non è contenuto in Linux e iOS non è contenuto in macOS**. Web è l'unica eccezione: resta sotto il sistema host che esegue la compilazione perché Cargo compila build script e proc-macro per l'host.

Non condividere cache Cargo tra target o host. Le directory `android/tools` e `android/downloads` contengono esclusivamente strumenti e download necessari al target Android; non sono una cache condivisa.

## Responsabilità degli script

- `setup-build.sh` e `setup-build.ps1`: creano l'intera struttura senza cancellare o sovrascrivere file.
- `linuxOS-run.sh`, `windowsOS-run.ps1`, `macOS-run.sh`: usano rispettivamente `linux/native/cargo`, `windows/native/cargo`, `macos/native/cargo`.
- `webOS-run.sh` e `webOS-run.ps1`: usano la directory Web del sistema host corrente.
- `androidOS-run.sh`: usa soltanto `android/` per output Cargo, Gradle, JNI, download e log.
- `iOS-run.sh` e `build_for_ios_with_cargo.bash`: usano soltanto `ios/`; il progetto Xcode generato è in `ios/xcode/project`, DerivedData in `ios/xcode/DerivedData`, gli archivi in `ios/archive`, gli IPA in `ios/ipa`, la staging temporanea in `ios/staging` e i log in `ios/logs`.
- `vscodeOS-run.sh` e `vscodeOS-run.ps1`: avviano VS Code con `CARGO_TARGET_DIR` impostata sulla directory Native dell'host, necessaria a rust-analyzer.
- `.vscode/settings.json` imposta `rust-analyzer.cargo.targetDir: true`, così la cache dell'analizzatore viene separata nella sottodirectory `{host}/native/cargo/rust-analyzer`.
- Le task e le configurazioni VS Code impostano i percorsi host-specifici per build, debug e log.

## Destinazione degli eseguibili e dei pacchetti

| Target | Profilo / prodotto | Percorso effettivo previsto |
|---|---|---|
| Linux Native | Debug | `linux/native/cargo/debug/ciao-gui` |
| Linux Native | Release | `linux/native/cargo/release/ciao-gui` |
| Windows Native | Debug | `windows/native/cargo/debug/ciao-gui.exe` |
| Windows Native | Release | `windows/native/cargo/release/ciao-gui.exe` |
| macOS Native | Debug / Release | `macos/native/cargo/{debug,release}/ciao-gui` (binario Cargo) |
| macOS Native | Bundle avviabile | `macos/native/app/Ciao-GUI.app/Contents/MacOS/ciao-gui` |
| Android | Debug APK | `android/gradle/build/outputs/apk/debug/app-debug.apk` |
| Android | Release APK | `android/gradle/build/outputs/apk/release/app-release.apk` |
| iOS Simulator | Debug / Release | `ios/xcode/DerivedData/Build/Products/{Debug,Release}-iphonesimulator/Ciao-GUI.app` |
| iOS dispositivo | Debug | `ios/xcode/DerivedData/Build/Products/Debug-iphoneos/Ciao-GUI.app` |
| iOS dispositivo | Release archive | `ios/archive/Ciao-GUI-<timestamp>.xcarchive` |
| iOS dispositivo | Release IPA | `ios/ipa/<timestamp>/*.ipa` |
| Web | Debug / Release | File statici in `{host}/web/dist/` |

Il keystore Android di sviluppo generato dallo script è conservato in `android/signing/debug.keystore` con permessi restrittivi; se è presente il vecchio `~/.android/debug.keystore`, lo script ne copia il contenuto per mantenere la continuità della firma e non elimina l'originale. Un percorso esplicitamente fornito tramite `CARGO_APK_RELEASE_KEYSTORE` resta una scelta locale dell'utente.

Cargo produce i binari desktop e le librerie Rust mobile nelle rispettive directory Cargo. Android confeziona la libreria Rust in un APK tramite Gradle; lo script corrente non produce un AAB. macOS copia il binario Cargo nel bundle `.app`. iOS usa DerivedData per gli output Xcode: per una Release destinata a un iPhone fisico lo script crea anche un archivio e ne esporta un IPA; per il simulatore e per Debug non viene esportato un IPA. La cartella temporanea di staging iOS viene rimossa al termine dello script.

I percorsi sopra descrivono la configurazione del codice. La loro effettiva presenza va verificata eseguendo la build sulla piattaforma corrispondente; una destinazione documentata non costituisce da sola prova di build riuscita.

## Log runtime e log di build

I log dei processi desktop vengono scritti in `{host}/native/logs`; i log del backend Web in `{host}/web/logs`. Gli script impostano `CIAO_GUI_LOG_DIR` per non lasciare i log sotto `Ciao-GUI/target`.

Android in esecuzione su emulatore/dispositivo produce i log runtime nel Logcat del dispositivo. iOS produce i log runtime nella console Xcode/dispositivo. Questi log runtime risiedono sul dispositivo o nel sistema di diagnostica Apple/Android, non possono essere scritti direttamente nella directory condivisa del Mac/Kubuntu/Windows mentre l'app gira sul telefono. Gli artefatti di build, i log degli script e i log esportati per l'analisi devono invece essere salvati nella rispettiva cartella `android/logs` o `ios/logs`.

## Preparazione e ricreazione

Dopo un clone iniziale o dopo aver cancellato `build/Ciao-GUI-build`, eseguire lo script di setup dal repository:

```bash
clear
cd ~/My_Workspace/Ciao-GUI
bash scripts/setup-build.sh
```

Su Windows PowerShell:

```powershell
Clear-Host
Set-Location 'W:\Ciao-GUI'
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-build.ps1
```

Su macOS:

```bash
clear
cd /Volumes/My_Workspace/Ciao-GUI
bash scripts/setup-build.sh
```

Gli script sono idempotenti: creano directory mancanti e si fermano se incontrano file o collegamenti simbolici nei punti in cui si aspettano directory. Non cancellano né spostano dati.

## Regole di pulizia

- Non cancellare mai `sources/apps/native/ios` o `sources/apps/native/android`: contengono sorgenti e configurazioni.
- `Ciao-GUI/target` è una directory Cargo generata e non deve essere ricreata dai normali flussi di build.
- Per una pulizia, fermare prima tutti i processi che usano il target e verificare il percorso assoluto.
- Non introdurre nuovi percorsi di build specifici di un sistema operativo senza aggiornare setup, script, task, logger e questa guida.
- Non dichiarare completato il test di ricreazione finché setup e almeno una build per ciascun target applicabile non sono stati eseguiti e verificati sull'host corrispondente.
