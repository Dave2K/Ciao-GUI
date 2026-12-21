# Script del repository: chiamanti, parametri ed effetti

Per il ripristino completo dopo una formattazione vedere [Ripristino completo dell'ambiente](recovery-from-zero.md); prima della formattazione consultare [Backup e recupero dei dati locali](../operations/backup-and-recovery.md). Per le procedure di compilazione e avvio vedere [Build e avvio](build-and-run.md); per i livelli di verifica consultare [Test e verifiche locali](testing.md).

Questa guida descrive il comportamento implementato. Gli script non vanno considerati tutti equivalenti: alcuni avviano un'applicazione, altri compilano e installano su un dispositivo, altri si limitano a preparare directory.

## Organizzazione della cartella scripts

La cartella è suddivisa per responsabilità; i comandi riportati nelle guide partono dalla root del repository.

```text
scripts/
├── build/                 # helper di compilazione condivisi
├── check/                 # controlli non distruttivi dell'ambiente
├── configure/google-drive/ # configurazione locale OAuth
├── diagnostics/           # raccolta di rapporti e diagnostica
├── lib/                   # helper riutilizzabili dagli script/task
├── run/                   # launcher Desktop, Web, Android e iOS
├── setup/                 # preparazione build e aggiornamento toolchain
└── test/                  # orchestratore e test automatici locali
```

I launcher shell terminano con `-run.sh` soltanto nel vecchio schema: il nome corrente usa il prefisso `run-` (ad esempio `scripts/run/run-linuxOS.sh`). Anche i file PowerShell di avvio sono raccolti in `scripts/run/`.

Gli script annidati calcolano la root del repository risalendo dalla propria sottocartella; non devono assumere che `scripts/` sia la loro directory immediata. Gli script e le task devono sempre usare i percorsi completi aggiornati.

## Principi di sicurezza

- Gli script ufficiali usano percorsi fissi sotto `build/`, nella root del clone locale.
- Prima della build verificano che la struttura sia stata creata con setup-build.
- Gli script di build non cancellano cache, directory Cargo o dati applicativi.
- I target Rust si installano durante la configurazione, non automaticamente durante il build.
- Gli script Web usano cache e dist separate per Linux, Windows e macOS.
- Non eseguire vecchie copie degli script da backup o documenti non aggiornati.


## Configurazione credenziali Google Drive

Gli helper sono strumenti manuali: non vengono richiamati dagli script di build o di avvio. Configurano i file locali delle credenziali OAuth Desktop, Web e iOS. Le credenziali Web sono distinte da quelle Desktop; gli helper non vengono richiamati automaticamente dalle build.

| File | Sistema | Input | Effetto e stato |
|---|---|---|---|
| `scripts/configure/google-drive/configure-google-drive-linux.sh` | Linux | Client ID e Client Secret Desktop, input interattivo | Scrive in `$XDG_CONFIG_HOME/ciao-gui/` o `~/.config/ciao-gui/`; secret nascosto; directory 700 e file 600. **Stato di prova discordante tra le guide: esecuzione helper e permessi da riconciliare con una verifica ripetibile su Kubuntu; flusso OAuth end-to-end separato.** |
| `scripts/configure/google-drive/configure-google-drive-macos.sh` | macOS | Client ID e Client Secret Desktop, input interattivo | Crea/aggiorna i due file in `~/Library/Application Support/com.Dave2K.Ciao-GUI/`; secret nascosto; directory 700 e file 600. **Testato su macOS.** |
| `scripts/configure/google-drive/configure-google-drive-windows.ps1` | Windows PowerShell 5.1+ | Client ID e Client Secret Desktop, input interattivo | Crea/aggiorna i due file in `%APPDATA%\\Dave2K\\Ciao-GUI\\config\\`; secret nascosto. **ACL non considerate verificate:** è stato osservato un errore `Set-Acl` relativo a `SeSecurityPrivilege`; seguire la voce dedicata in `docs/operations/known-issues.md`. |
| `scripts/configure/google-drive/configure-google-drive-web-linux.sh` | Linux/Kubuntu | Client ID e Client Secret OAuth Web | Salva credenziali Web distinte nella directory di configurazione; input del secret nascosto. **Helper presente; completare la verifica end-to-end del flusso.** |
| `scripts/configure/google-drive/configure-google-drive-web-windows.ps1` | Windows PowerShell 5.1+ | Client ID e Client Secret OAuth Web | Salva credenziali Web distinte e applica ACL ristrette. **Configurazione eseguita con successo il 18 dicembre 2026; il flusso Web Google Drive su Windows è stato provato con esito positivo.** |
| `scripts/configure/google-drive/configure-google-drive-ios-macos.sh` | macOS | Solo Client ID del client OAuth iOS | Crea/aggiorna `google-drive-ios-client-id` nella cartella Application Support; nessun Client Secret. **Eseguito con successo su macOS.** |

Comportamento comune degli helper Desktop:
- Un valore nuovo sostituisce quello esistente; lasciare vuoto il prompt mantiene il valore attuale.
- I controlli locali verificano soltanto che i valori siano presenti e non contengano spazi/a-capo. Non viene effettuata una richiesta a Google per verificarli: è possibile inserire credenziali intenzionalmente errate per collaudare gli errori OAuth.
- Il Client Secret non viene mostrato mentre viene digitato.
- Gli helper modificano soltanto i file locali delle credenziali; non cancellano né modificano il refresh token nel portachiavi e non revocano l'accesso Google.
- Linux e macOS sono progettati per usare directory con permessi 700 e file con permessi 600. Windows è progettato per applicare ACL ristrette all'utente corrente, a SYSTEM e agli amministratori locali; l'esito effettivo dell'helper Desktop Windows resta da verificare per l'errore `Set-Acl` registrato in `known-issues.md`.

Comandi dalla root del repository:

Linux/Kubuntu:
```bash
clear
bash scripts/configure/google-drive/configure-google-drive-linux.sh
```

macOS:
```bash
clear
bash scripts/configure/google-drive/configure-google-drive-macos.sh
```

Windows PowerShell:
```powershell
Clear-Host
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\configure\google-drive\configure-google-drive-windows.ps1
```

Il test di credenziali errate è separato dal refresh token. Se nel portachiavi esiste già un refresh token, l'app usa le nuove credenziali per tentare di rinnovarlo; l'errore OAuth può quindi verificarsi prima dell'apertura del browser. Per i dettagli e il ripristino delle credenziali valide vedere [Prima integrazione Google Drive](google-drive-proof-of-concept.md).

### Configurazione OAuth per Web e Android

- **Web:** sono presenti helper distinti per Linux e Windows (`configure-google-drive-web-linux.sh` e `configure-google-drive-web-windows.ps1`). Salvano Client ID e Client Secret Web nella directory di configurazione locale, separati dalle credenziali OAuth Desktop. Il backend `ciao-gui-web-server` legge tali file, conserva il refresh token nel portachiavi del sistema e non espone i segreti al frontend WASM. La configurazione Windows è stata eseguita con successo il 18 dicembre 2026; quella Linux è documentata ma richiede il collaudo funzionale completo.
- **Avvio backend Web:** `scripts/run/run-webOS.sh` avvia il backend su Kubuntu/Linux; `scripts/run/webOS-run.ps1` lo compila e lo avvia su Windows. Su macOS lo script avvia Trunk ma non il backend: il client che usa `127.0.0.1:8081` non dispone quindi del servizio cloud senza un avvio/configurazione separati.
- **Android:** non è previsto un helper che salvi Client ID o Client Secret. Google Play Services `AuthorizationClient` usa package name e SHA-1 dell'app registrati in Google Cloud, gestisce il consenso e restituisce access token temporanei. Non viene conservato un refresh token locale.
- Non copiare le credenziali Desktop su Web o Android: ogni flusso ha il proprio client OAuth e il proprio modello di autorizzazione.

## Script di preparazione

| File | Sistema | Input | Effetto |
|---|---|---|---|
| scripts/setup/setup-build.sh | Linux/macOS | nessun parametro | valida la root Git e crea build |
| scripts/setup/setup-build.ps1 | Windows PowerShell 5.1+ | nessun parametro | valida la root e crea build |

Entrambi creano la struttura per tutti i sistemi. Non cancellano, spostano o sovrascrivono file. Rifiutano una directory di build che sia un collegamento simbolico e si fermano se un percorso previsto è un file. Sono idempotenti.

Vanno eseguiti dopo il clone iniziale, dopo una formattazione o quando la struttura build viene ricreata. Non occorre eseguirli dopo ogni pull.

## Launcher Visual Studio Code

I vecchi launcher `scripts/vscodeOS-run.sh` e `scripts/vscodeOS-run.ps1` sono stati rimossi: l'apertura di VS Code avviene direttamente tramite il file workspace versionato per il sistema operativo. `.cargo/config.toml` definisce un fallback `build/cargo`; ciascun workspace configura Rust Analyzer sulla directory Native del proprio host e gli script/task selezionano la directory di piattaforma. Non usare copie dei launcher eventualmente presenti in backup o in vecchie istruzioni.

## Script desktop

| File | Chiamante | Destinazione Cargo | Operazione |
|---|---|---|---|
| scripts/run/run-linuxOS.sh | terminale/task | linux/native/cargo | chiede Release/Debug, esegue Cargo tramite `linux-native-cargo.sh` e avvia l'app |
| scripts/build/linux-native-cargo.sh | script/task Linux | profilo Native Linux | registra stdout/stderr Cargo in `logs/<profilo>/cargo-build.log` con `tee`, preservando il codice di uscita |
| scripts/run/run-macOS.sh | terminale/task | macos/native/cargo | chiede Release/Debug, esegue cargo run |
| scripts/run/windowsOS-run.ps1 | PowerShell | windows/native/cargo | chiede Release/Debug, esegue cargo run |

Non accettano percorsi CARGO_TARGET_DIR arbitrari: selezionano la directory prevista per l'host. L'Invio seleziona Release. Eseguono Cargo con --locked e non avviano un debugger.

## Script Web

| File | Chiamante | Destinazione Cargo | Output Trunk |
|---|---|---|---|
| scripts/run/run-webOS.sh | terminale/task Linux/macOS | {host}/web/cargo | {host}/web/artifacts/dist |
| scripts/run/webOS-run.ps1 | PowerShell/task Windows | windows/web/cargo | windows/web/artifacts/dist |

Lo script Bash riconosce Linux e macOS; su Windows si usa la versione PowerShell. Bash accetta --debug o --release; senza parametro chiede il profilo. PowerShell accetta -Profile Debug oppure -Profile Release. Le task VS Code passano già il parametro.

Entrambi richiedono cargo, rustup, Trunk 0.22.2 e il target wasm32-unknown-unknown. Usano Trunk.toml per Release e Trunk.debug.toml per Debug. Le configurazioni bloccano Cargo.lock. Avviano un server su 127.0.0.1:8080 e restano attivi fino a Ctrl+C.

Su macOS lo script avvia il frontend Trunk ma non compila né avvia `ciao-gui-web-server`. Le operazioni Google Drive Web, che richiedono il backend locale su `127.0.0.1:8081`, non sono quindi disponibili con il solo script macOS. Il backend viene avviato dagli script Web su Kubuntu/Linux e Windows. Questo limite è riportato anche in [Problemi noti](../operations/known-issues.md) e nella [guida Google Drive](google-drive-proof-of-concept.md).

## Script Android

`scripts/run/run-androidOS.sh` è previsto per Kubuntu/Linux. Chiede profilo e destinazione, seleziona emulatore o dispositivo, determina l'ABI, compila la libreria Rust, crea l'APK con Gradle, installa e avvia l'app.

Input e variabili:
- profilo: Release o Debug, scelta interattiva;
- destinazione: emulatore o dispositivo USB;
- ANDROID_HOME / ANDROID_SDK_ROOT: root dell'SDK;
- ANDROID_NDK_ROOT / NDK_HOME: NDK selezionato esplicitamente; se assenti usa la versione stabile r30 (30.0.16248370);
- ANDROID_JAVA_HOME: JDK 17;
- ANDROID_AVD_NAME: AVD alternativo al default Medium_Phone_API_37.0;
- CARGO_APK_RELEASE_KEYSTORE e relativa password: override della chiave locale di sviluppo.

Prerequisiti: JDK 17, Android SDK/NDK, adb, emulator, keytool e target Rust corrispondente all'ABI del dispositivo. Lo script scarica Gradle 9.3.1 in `build/android/cache/tools/gradle`, conserva l'archivio in `build/android/cache/downloads` e verifica il checksum ufficiale prima dell'estrazione. Il progetto usa Android Gradle Plugin 9.1.1.

Effetti:
- può avviare l'emulatore e attende il completamento del boot;
- usa o crea la chiave di firma di sviluppo in `build/android/cache/signing/debug.keystore` se si sceglie Release e non è stata fornita un'altra chiave; se trova la vecchia `~/.android/debug.keystore`, ne copia il contenuto per mantenere la continuità della firma senza cancellare l'originale;
- Cargo compila la libreria condivisa Rust; Gradle crea l'APK includendo Google Play Services;
- installa e avvia il package com.dave2k.ciaogui;
- raccoglie logcat in caso di mancato avvio.

Gli output Cargo, Gradle, JNI, download, strumenti e cache restano sotto `build/android`, fuori dal repository. Lo script non arresta preventivamente l'app esistente.

## Script iOS

scripts/run/run-iOS.sh è previsto per macOS. Accetta la variabile CIAO_IOS_PROFILE=Debug oppure Release; senza variabile chiede il profilo. Chiede inoltre simulatore o iPhone fisico e poi il dispositivo specifico. Per una Release su iPhone fisico crea anche un archivio `.xcarchive` in `build/ios/artifacts/archive/` ed esporta un pacchetto `.ipa` in una sottocartella timestamp di `build/ios/artifacts/ipa/`. Le build per simulatore e le build Debug non esportano un IPA.

Prerequisiti: Xcode completo, xcodebuild, xcrun, XcodeGen, Python 3, OpenSSL, Rust e target iOS richiesto. Per installare su iOS 15/16 in Release serve ios-deploy; per iOS 17+ lo script usa devicectl.

Effetti:
- se trova il vecchio `sources/apps/native/ios/Ciao-GUI.xcodeproj` generato, lo sposta senza cancellarlo in `build/ios/temp/legacy-generated-project`; poi rigenera `build/ios/xcode/project/Ciao-GUI.xcodeproj` da `sources/apps/native/ios/project.yml` con XcodeGen;
- esegue ensure_debug_scheme.py per scrivere lo scheme Debug condiviso nel progetto generato;
- può avviare un simulatore;
- chiama xcodebuild usando `build/ios/xcode/DerivedData` come DerivedData e `build/ios/cargo` per Cargo;
- Debug apre Xcode per avvio e breakpoint con LLDB;
- Release installa il bundle .app sul simulatore o sul dispositivo selezionato; lo script non avvia l'app sul dispositivo fisico.

Crea il file temporaneo della lista dispositivi sotto `build/ios/logs/{debug,release}`, la staging temporanea sotto `build/ios/temp/staging` e il log di build Xcode sotto `build/ios/logs/{debug,release}`. Il trap finale rimuove soltanto i file temporanei creati dallo stesso script; il log di build viene conservato. Non pulisce DerivedData o le cache Cargo. Non riutilizza un vecchio progetto Xcode se XcodeGen manca: in quel caso fallisce.

## Helper iOS richiamato da Xcode

sources/apps/native/ios/build_for_ios_with_cargo.bash è invocato dalla fase postCompile definita in sources/apps/native/ios/project.yml. Non deve essere lanciato come script generale dall'utente.

Xcode gli fornisce CONFIGURATION, PLATFORM_NAME, ARCHS, TARGET_BUILD_DIR ed EXECUTABLE_PATH. Il percorso assoluto dell'helper viene espanso da XcodeGen tramite `CIAO_GUI_IOS_HELPER` durante la generazione del progetto, così il progetto generato può stare fuori dai sorgenti. L'helper:
1. controlla il contesto Xcode e ios/cargo;
2. determina il target Rust per simulatore o dispositivo e l'architettura host;
3. richiede che il target sia già installato;
4. esegue cargo build per il binario ciao-gui;
5. copia o unisce con lipo l'eseguibile nella posizione prevista da Xcode.

Non installa target Rust e non crea una cache alternativa.

## Helper dello scheme

sources/apps/native/ios/ensure_debug_scheme.py viene eseguito da `scripts/run/run-iOS.sh` dopo la generazione del progetto. Legge il target dal project.pbxproj generato e scrive Ciao-GUI.xcscheme sotto xcshareddata/xcschemes. Il file appartiene al progetto generato ignorato da Git.

## File eliminati

Gli script scripts/prepare-build.sh e scripts/prepare-build.ps1 sono stati rimossi. Creavano il vecchio schema piatto con directory cargo, linux, macos, windows, web, android e ios, che non isolava correttamente gli output Web e non rappresenta più il layout operativo.

Non richiamare le loro copie presenti in backup o in vecchie istruzioni.

## Controllo dell'ambiente

Gli script di controllo non compilano e non modificano il sistema:

| File | Sistema | Operazione |
|---|---|---|
| `scripts/check/check-environment.sh` | Kubuntu/Linux e macOS | Verifica prerequisiti, versioni, target Rust, workspace e integrità del sistema dove previsto |
| `scripts/check/check-environment.ps1` | Windows PowerShell 5.1+ | Verifica Windows, toolchain MSVC, Rust, Cargo, Trunk e VS Code |

La task VS Code **Ciao-GUI: controllo ambiente** richiama lo script appropriato per l'host.
Quando la CLI `code` è disponibile, entrambi gli script di controllo verificano anche la presenza dell'estensione ufficiale Codex (`openai.chatgpt`), insieme alle altre estensioni raccomandate.

### Controlli Linux

- `dpkg --audit` controlla il database dpkg; `apt-get check` verifica le dipendenze APT e, se necessario, lo script tenta anche `sudo -n apt-get check` senza richiedere interattivamente la password.
- `systemctl --failed` mostra le unità systemd in stato failed e `journalctl --verify` controlla la leggibilità/integrità dei journal disponibili.
- Con gli indici APT già presenti, viene simulata la disponibilità di aggiornamenti per i soli pacchetti necessari a Ciao-GUI; non vengono aggiornati gli indici e non viene installato nulla.
- Verifica la presenza dei pacchetti desktop e JDK 17 richiesti dalla guida toolchain.
- Controlla Android SDK, Platform API 37.0, Build-Tools 37.0.0, NDK r30, JDK 17, ADB, Emulator e AVD; Gradle viene predisposto dallo script Android.
- Controlla Rust, componenti rustfmt/clippy, target WebAssembly e presenza di almeno un target Android; il run script verifica poi il target corrispondente all'ABI effettivamente selezionata. Controlla inoltre Trunk e metadati Cargo con `--locked`.

Il controllo Android è dettagliato: un messaggio di avviso non significa necessariamente che la build desktop sia bloccata. Per esempio, un NDK mancante riguarda Android, non Native Linux.

### Controlli macOS

- `diskutil verifyVolume /` esegue la verifica del filesystem del volume di avvio senza ripararlo.
- Verifica che sia selezionata l'installazione completa di Xcode e che siano presenti XcodeGen, Python 3 e OpenSSL.
- Controlla i target Rust iOS per dispositivo e simulatore.
- Rileva se la root del repository si trova su SMB (smbfs) e segnala la configurazione come anomala: l'architettura prevista richiede un clone locale indipendente per host. Il controllo non modifica `.git/config`.
- Mostra gli aggiornamenti Homebrew disponibili per XcodeGen e ios-deploy e l'elenco degli aggiornamenti software Apple tramite `softwareupdate --list`. Python 3 viene verificato come prerequisito separato, senza richiedere la formula Homebrew.

La verifica del filesystem non equivale a una diagnosi hardware del disco o a una riparazione APFS. Gli aggiornamenti elencati non vengono installati. Il controllo SMB è una salvaguardia per individuare un clone collocato accidentalmente su un mount di rete; l'architettura prevista richiede repository locali indipendenti.

Non è richiesta alcuna configurazione Git speciale per SMB: ogni piattaforma deve usare il proprio clone locale. Se il controllo rileva un mount SMB, spostare il clone su un filesystem locale invece di adattare `core.filemode`.

### Controlli Windows

- Da PowerShell amministratore esegue `DISM /Online /Cleanup-Image /ScanHealth` e `sfc /verifyonly`: entrambi sono controlli, non comandi di riparazione.
- Verifica Visual Studio Build Tools con componente MSVC C++, Windows SDK e disponibilità di `cl.exe` e `link.exe` nel PATH corrente.
- Controlla Rust, Cargo, MSRV, componenti, target WASM, Trunk e coerenza del workspace.
- Elenca lo stato di Git e Visual Studio tramite winget e controlla le estensioni VS Code raccomandate.

Per eseguire DISM e SFC occorre aprire PowerShell come amministratore. Senza elevazione lo script avvisa e continua con gli altri controlli.

Il codice di uscita è 0 se non sono stati rilevati errori bloccanti e 1 se uno o più controlli hanno segnalato errori. Le avvertenze indicano requisiti opzionali o componenti mancanti non bloccanti per ogni piattaforma.

## Aggiornamento dei componenti

Gli script di aggiornamento installano o aggiornano soltanto le toolchain e i componenti elencati qui. Non eseguono un aggiornamento generale del sistema operativo e non eliminano cache o dati.

| File | Sistema | Componenti gestiti |
|---|---|---|
| `scripts/setup/update-environment.sh` | Kubuntu/Linux e macOS | APT/Homebrew specifici per Ciao-GUI, Rust stable, target, Trunk e componenti piattaforma |
| `scripts/setup/update-environment.ps1` | Windows PowerShell 5.1+ | Rust stable, target WebAssembly, Trunk, estensioni VS Code, Git e Visual Studio Build Tools |

La task VS Code **Ciao-GUI: aggiorna ambiente** richiama lo script per l'host corrente. Gli script procedono direttamente, senza richiesta interattiva di conferma. La task VS Code richiama lo script dell'host con lo stesso comportamento.

### Aggiornamenti Kubuntu/Linux

- Aggiorna gli indici APT e installa/aggiorna esclusivamente i pacchetti nominati nello script: strumenti di compilazione desktop, librerie di sviluppo documentate e JDK 17.
- Aggiorna rustup quando l'installazione supporta l'auto-aggiornamento, Rust stable, rustfmt, clippy e i target WASM e Android.
- Installa/aggiorna Trunk 0.22.2; crea `build/linux/web-e2e-venv`, installa Playwright Python e Chromium con le dipendenze di sistema; Gradle 9.3.1 viene predisposto dallo script Android.
- Se trova Android CLI, aggiorna/installa platform-tools, emulator, Android SDK Platform 37.0 dal canale Beta, Build-Tools 37.0.0, NDK r30 LTS e Command-line Tools. Non invoca `sdkmanager --licenses`, segnalato come non necessario dal wrapper Android CLI corrente. Se Android CLI manca, può usare `sdkmanager` legacy per i pacchetti e per l'accettazione delle licenze mancanti.
- Installa/aggiorna anche le estensioni VS Code raccomandate, inclusa Codex ufficiale OpenAI (`openai.chatgpt`), se la CLI `code` è disponibile.
- Non installa Android Studio, non crea AVD e non aggiorna tutti i pacchetti APT del sistema.

### Aggiornamenti macOS

- Aggiorna Homebrew e soltanto le formule XcodeGen e ios-deploy. Python 3 è un prerequisito verificato separatamente e non viene installato/aggiornato dallo script.
- Aggiorna rustup quando supportato, Rust stable, rustfmt, clippy, target WASM e target iOS adatti alla CPU host.
- Installa/aggiorna Trunk 0.22.2 e le estensioni VS Code raccomandate, inclusa Codex ufficiale OpenAI (`openai.chatgpt`), se la CLI `code` è disponibile.
- Non aggiorna Xcode, macOS o i runtime Simulator: questi aggiornamenti restano sotto la gestione degli strumenti Apple.

### Aggiornamenti Windows

- Aggiorna rustup quando supportato, Rust stable, rustfmt, clippy, target WASM e Trunk 0.22.2.
- Installa/aggiorna le estensioni VS Code raccomandate, inclusa Codex ufficiale OpenAI (`openai.chatgpt`), se la CLI `code` è disponibile.
- Aggiorna Git tramite winget, se disponibile.
- Aggiorna le installazioni di Visual Studio Build Tools contenenti MSVC tramite Visual Studio Installer. Per questa operazione occorre eseguire PowerShell come amministratore.
- Non esegue Windows Update, non ripara Windows e non installa workload Visual Studio mancanti automaticamente.

### Limiti e sicurezza

Un aggiornamento può interrompersi dopo aver aggiornato alcuni componenti: gli script non effettuano rollback automatico. In caso di errore, leggere il primo comando fallito, eseguire nuovamente il controllo ambiente e correggere solo il componente interessato.

Questi script non sostituiscono i controlli dell'integrità hardware, il backup o gli strumenti di ripristino del sistema operativo. Il controllo ambiente è non distruttivo; lo script di aggiornamento è invece modificativo e va avviato soltanto dopo aver esaminato l'elenco delle operazioni.

