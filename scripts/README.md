# Scripts del repository

Gli script sono organizzati per responsabilità. Eseguire i comandi dalla root `Ciao-GUI`, salvo diversa indicazione. Le primitive e gli strumenti di supporto riutilizzabili sono catalogati in [`tools/README.md`](../tools/README.md); gli entry point sotto `scripts/` possono invece contenere orchestrazione e assunzioni specifiche del repository. La distinzione tra primitive riutilizzabili, adattatori di piattaforma e conversioni ancora parallele è documentata nell'[audit delle sovrapposizioni](../docs/comuni/audit-duplicazioni-script.md).

| Directory | Contenuto |
|---|---|
| `build/` | Helper di compilazione, incluso `linux-native-cargo.py` per Native Linux. |
| `android/` | Diagnostica Android, inclusa la raccolta non distruttiva del warning SDK XML. |
| `configure/google-drive/` | Helper locali per credenziali OAuth Desktop, Web e iOS. |
| `diagnostics/` | Raccolta di report e informazioni per incidenti di test. |
| `lib/` | Helper riutilizzabili da task e launcher, ad esempio Bash moderno su macOS. |
| `run/` | Launcher per Desktop Linux/macOS/Windows, Web, Android e iOS. |
| `setup/` | Preparazione delle directory `build/` e aggiornamento delle toolchain. |
| `project-config/` | Validazione strutturale e semantica della configurazione descrittiva del progetto. |
| `test/` | Orchestratore e test automatici locali. |

La diagnostica Android SDK XML mantiene i dettagli nel report e stampa nel terminale una sola riga con esito e percorso.

### Wrapper Bash moderno macOS

`lib/with-modern-bash.py` è la conversione Python di `lib/with-modern-bash.sh`: individua Homebrew, risolve `brew --prefix bash`, verifica che l'eseguibile sia Bash major >= 4 e inoltra tutti gli argomenti allo script richiesto tramite `exec`. La suite `python3 scripts/lib/tests/test_with_modern_bash.py -v` ha restituito **8/8 PASS su host macOS (2026-12-29)**. Prova d'integrazione tramite wrapper completata con Bash Homebrew reale **5.3.20(1)-release**, eseguibile `/usr/local/opt/bash/bin/bash`, e argomenti `-c` inoltrati correttamente. Il wrapper Bash e le task VS Code che lo invocano restano invariati e disponibili come riferimento/fallback.

## Launcher principali

- Linux Desktop: `python3 scripts/run/run-linuxOS.py`
- macOS Desktop: `python3 scripts/run/run-macOS.py`
- Windows Desktop: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/windowsOS-run.ps1` (riferimento operativo); conversione Python `python scripts/run/windowsOS-run.py` **DA TESTARE su Windows**.
- Web Linux: `python3 scripts/run/run-webOS.py`. macOS: `bash scripts/run/run-webOS-macos.sh` (Python `run-webOS.py` disponibile ma da testare su macOS): su Linux `py_compile` e 17/17 test unitari PASS. Runtime Python/Bash Debug e Release: build backend/client e avvio Trunk completati per tutti e quattro i percorsi; Ctrl+C eseguito; cleanup PASS per tutti (backend non raggiungibile, processo assente, porte 8080/8081 libere). Browser verificato manualmente per Python Debug, Python Release, Bash Debug e Bash Release; confronto browser completato su Linux; macOS DA TESTARE.
- Web Windows: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1` (riferimento operativo); conversione Python `python scripts/run/webOS-run.py --profile Release|Debug` **DA TESTARE su Windows**.
- Android Python: `python3 scripts/run/run-androidOS.py`; aggiungere `--avd-name NOME` per scegliere esplicitamente l'AVD, altrimenti il launcher richiede la scelta a ogni run. La selezione non viene salvata in `project.json`. Le evidenze runtime storiche sono riportate nelle guide Android; la nuova selezione per-run è coperta da CI e resta da verificare su Linux.

- iOS: `bash scripts/run/run-iOS.sh` (riferimento operativo); conversione Python `python3 scripts/run/run-iOS.py` **DA TESTARE su macOS**.

### Launcher iOS Python

`run/run-iOS.py` è la conversione Python del launcher `run/run-iOS.sh`. Gestisce build Debug/Release per Simulator e iPhone, generazione progetto Xcode da `project.yml`, scheme LLDB, selezione dispositivi, provisioning profile e Team ID, archive/export IPA per Release su iPhone e installazione senza avvio. Il Bash e le task VS Code restano invariati e operativi. La suite `python3 scripts/run/tests/test_run_ios.py -v` contiene 23 test predisposti, **NON ESEGUITI**. Nessuna esecuzione Xcode, build Rust, firma, installazione o verifica Simulator/iPhone è stata eseguita. **DA TESTARE su macOS**, separatamente su Simulator e iPhone reale.

### Configurazione OAuth Desktop su macOS

`configure/google-drive/configure-google-drive-macos.py` è la conversione Python del configuratore Bash macOS. Salva Client ID e Client Secret in `~/Library/Application Support/com.Dave2K.Ciao-GUI/`, acquisisce il secret senza eco, mantiene i valori esistenti con Invio e applica permessi directory `700` e file `600`. Non contatta Google e non modifica il portachiavi o il refresh token. Suite `test_configure_google_drive_macos.py`: **15/15 PASS su host macOS (2026-12-29)**, inclusi mantenimento dei valori, preservazione di BOM/spazi e directory privata prima dei prompt. Nessuna verifica delle credenziali presso Google né esecuzione interattiva isolata. Il Bash resta il riferimento operativo.

### Configurazione OAuth iOS su macOS

`configure/google-drive/configure-google-drive-ios-macos.py` è la conversione Python del configuratore Bash: configura esclusivamente il Client ID OAuth di tipo iOS in `~/Library/Application Support/com.Dave2K.Ciao-GUI/google-drive-ios-client-id`. Verifica il suffisso `.apps.googleusercontent.com`, mantiene il valore esistente con Invio e applica permessi directory `700` e file `600`; non richiede né salva un Client Secret. Suite `test_configure_google_drive_ios_macos.py`: **14/14 PASS su host macOS (2026-12-29)**; verificati suffisso, mantenimento del valore, scrittura staged e permessi in directory temporanee. Nessuna autenticazione o verifica delle credenziali presso Google e nessuna esecuzione interattiva isolata. Il Bash resta il riferimento operativo fino alla verifica runtime.

`configure/google-drive/configure-google-drive-ios-macos.sh` resta il riferimento Bash operativo/fallback fino alla prova interattiva isolata della conversione Python su macOS.

I launcher shell che prima terminavano con `-run.sh` ora usano il prefisso `run-`. I nomi PowerShell restano invariati e sono nella stessa directory `run/`.

### Launcher Native macOS

`run/run-macOS.py` è il launcher operativo Native macOS, già verificato: seleziona Debug/Release, compila il package Native con Cargo `--locked`, genera il bundle `Ciao-GUI.app`, crea l'icona `.icns`, valida `Info.plist` e il binario Mach-O, registra il bundle tramite LaunchServices quando disponibile e lo avvia con `open -n -W`. Suite `test_run_macos.py`: **19/19 PASS**. Runtime Debug/Release: **PASS**; Cargo riutilizza gli artefatti esistenti (`Finished`, senza `Compiling`), bundle generato e `Info.plist` valido. `run-macOS.sh` resta come riferimento legacy, non come entrypoint operativo.

### Launcher Native Linux principale

`run/run-linuxOS.py` è il launcher Python Native Linux: seleziona Release/Debug, compila tramite l'helper Python `build/linux-native-cargo.py`, verifica l'eseguibile, registra la desktop entry Wayland/KDE, aggiorna la cache KDE quando disponibile e avvia l'app. Su Linux (2026-12-25), `py_compile` e la suite `python3 scripts/run/tests/test_run_linux_os.py -v` sono risultati **PASS (21/21)**; la suite helper `python3 scripts/build/tests/test_linux_native_cargo.py -v` è risultata **PASS (14/14)**. Runtime Debug e Release **PASS**: Cargo OK, desktop entry Wayland/KDE scritta, finestra Slint creata e ciclo eventi/app terminati regolarmente (exit code 0). La verifica copre i due profili e i casi unitari della suite, non tutti i possibili scenari runtime. Rimane il warning non bloccante di `desktop-file-validate` su `Categories=Utility;Development;`, da correggere separatamente. La task VS Code Linux invoca il launcher Python.

### Helper Native Linux

`scripts/linuxOS-run.py` è l'entry point diretto Python Native Linux e delega a `run/linuxOS-run.py`, che propone Release (predefinita) o Debug, prepara `CARGO_TARGET_DIR` e `CIAO_GUI_LOG_DIR` e invoca `build/linux-native-cargo.py`. Su Linux (2026-12-25), `py_compile` e la suite `python3 scripts/run/tests/test_linux_os_run.py -v` sono risultati **PASS (14/14)**; la suite helper `python3 scripts/build/tests/test_linux_native_cargo.py -v` è risultata **PASS (14/14)**. I runtime Debug e Release sono entrambi **PASS**: build Cargo completate, finestra Slint creata e cicli eventi/app terminati regolarmente (exit code 0). Il launcher diretto non registra la desktop entry Wayland/KDE; per il flusso desktop completo usare `python3 scripts/run/run-linuxOS.py`.

`run/linux-nativeOS-run.py` è il selettore Python Debug/Release per l'avvio diretto Native; è distinto dal launcher desktop completo `run/run-linuxOS.py`. La baseline del 2026-12-23 su Linux aveva superato `py_compile` e 16/16 test; il confronto runtime Python/Bash Debug e Release aveva completato i quattro avvii con exit code 0. Dopo la modifica della delega all'helper Python, il test del 2026-12-25 ha rilevato un fixture errato in `test_cli_delegates_to_helper_and_propagates_exit_code`; la correzione è nel commit `19fd3ee7`. Su Linux il 2026-12-25, `py_compile` e la suite `test_linux_native_os_run.py` sono risultati **PASS (16/16)**; la suite helper `test_linux_native_cargo.py` è risultata **PASS (14/14)**. Linux usa esclusivamente il selettore Python e l'helper Python.

`build/linux-native-cargo.py` è la conversione Python di `build/linux-native-cargo.sh`: inoltra gli argomenti a Cargo, delega a `tee` la duplicazione binaria di stdout/stderr nel log cumulativo e nel terminale, normalizza i return code negativi da segnale nella convenzione shell e propaga il codice di Cargo o di `tee` (con priorità a Cargo). Su Linux, la suite `test_linux_native_cargo.py` ha restituito **14/14 PASS**; il confronto runtime Bash/Python ha verificato la parità per stream misto stdout/stderr, byte UTF-8 non validi, apertura log impossibile, SIGTERM (143 per entrambi) e fallimento di `tee` (31 per entrambi). Le build Native Debug e Release sono state completate tramite il launcher diretto e quello desktop, con finestra Slint e terminazione regolare dell'applicazione (exit code 0). L'helper Python è usato da entrambi i launcher Native Linux.

### Diagnostica Android SDK XML

La ricerca dei log è circoscritta ai log di build Android e ai file `daemon-*.out.log` nelle directory Gradle note. Non esegue scansioni ricorsive indiscriminate di `build/android/`, `~/.gradle/` o `~/.android/`; considera al massimo 100 log di build e 20 log daemon, leggendo al massimo 2 MiB per file.

`android/diagnose-sdk-xml-warning.py` è la diagnostica Python non distruttiva del warning Android SDK XML versione 4. Raccoglie versioni host/SDK, configurazione Gradle, metadati XML, log Android/Gradle e installazioni Android Studio; salva il report completo e datato sotto `tmp/android-sdk-xml-warning/`. Per impostazione predefinita il terminale mostra soltanto l'avanzamento delle sezioni e il percorso del report; `--verbose` abilita la stampa integrale. Non installa, aggiorna o modifica componenti. La suite dedicata è `python3 scripts/android/tests/test_diagnose_sdk_xml_warning.py`; l'esito runtime della versione con output conciso è **DA ESEGUIRE su Linux**. La versione Python è l'implementazione Linux prevista.

### Configurazione Google Drive Desktop su Windows

`configure/google-drive/configure-google-drive-windows.py` converte il configuratore PowerShell Windows. Salva Client ID e Client Secret in `%APPDATA%/Dave2K/Ciao-GUI/config/`, acquisisce il secret senza eco, mantiene i valori esistenti con Invio e applica ACL non ereditate con Full Control soltanto all'utente corrente, SYSTEM e Administrators tramite `icacls.exe`. Non contatta Google e non modifica il portachiavi o il refresh token. Test isolati: `python scripts/configure/google-drive/tests/test_configure_google_drive_windows.py -v`; **14/14 PASS nel container Linux dell'assistente**, con chiamate a `whoami.exe` e `icacls.exe` simulate. **DA TESTARE su Windows** per verificare SID e ACL NTFS reali. Il PowerShell originale resta il riferimento operativo.

`configure/google-drive/configure-google-drive-web-windows.py` converte il configuratore OAuth Web Windows. Salva Client ID e Client Secret in `%APPDATA%/Dave2K/Ciao-GUI/config/`, verifica il suffisso del Client ID, acquisisce il secret senza eco, mantiene i valori esistenti con Invio e applica ACL non ereditate a directory e file per utente corrente, SYSTEM e Administrators tramite `icacls.exe`. Non contatta Google. Test predisposti: `python scripts/configure/google-drive/tests/test_configure_google_drive_web_windows.py -v` (**13 test**, non eseguiti); SID e ACL NTFS reali **DA TESTARE su Windows**. Il PowerShell originale è stato ripristinato dalla versione integra precedente alla riorganizzazione dei percorsi e resta il riferimento operativo.
`test/test-google-drive-oauth-windows.py` è la conversione Python del test isolato dell'helper OAuth Desktop Windows. Usa credenziali fittizie e APPDATA temporanea, invoca il configuratore Python reale e verifica contenuti e ACL NTFS tramite lettura `Get-Acl` in PowerShell. Non contatta Google. Esecuzione: `python scripts/test/test-google-drive-oauth-windows.py`; **DA TESTARE su Windows**. Il test PowerShell originale resta disponibile fino alla verifica di parità.

### Configurazione Google Drive Desktop su Linux

`configure/google-drive/configure-google-drive-linux.py` è la conversione Python del precedente script Bash `configure-google-drive/configure-google-drive-linux.sh`, ora rimosso. Salva localmente Client ID e Client Secret OAuth Desktop in `$XDG_CONFIG_HOME/ciao-gui/` quando `XDG_CONFIG_HOME` è assoluto, altrimenti in `~/.config/ciao-gui/`. Il Client Secret viene acquisito senza eco; directory e file sono impostati rispettivamente a `700` e `600`. Non contatta Google e non modifica il portachiavi o il refresh token. Test isolati: `python3 scripts/configure/google-drive/tests/test_configure_google_drive_linux.py -v`. Su Linux (2026-12-24), `py_compile`, suite 10/10 e verifiche runtime Python tramite PTY sono PASS. Il confronto con Bash è storico: il configuratore Bash Linux è stato rimosso e Python è l'unico percorso operativo. OAuth reale ed esportazione dall'app restano DA TESTARE.

### Configurazione Google Drive Web su Linux

`configure/google-drive/configure-google-drive-web-linux.py` converte il configuratore OAuth Web Linux. Salva Client ID e Client Secret nella directory utente `~/.config/ciao-gui/` oppure sotto `XDG_CONFIG_HOME/ciao-gui/` se la variabile è assoluta. Il secret viene acquisito con `getpass`, senza eco; directory e file hanno permessi rispettivamente `700` e `600`. Non contatta Google e non avvia il backend. Test isolati: `python3 scripts/configure/google-drive/tests/test_configure_google_drive_web_linux.py -v`. **8/8 test PASS su Linux (2026-12-24)**; runtime CLI Python PASS tramite PTY negli scenari documentati. Il confronto con Bash è storico: il configuratore Bash Linux è stato rimosso e Python è l'unico percorso operativo. OAuth reale, avvio backend e flusso di esportazione restano DA TESTARE.

### Launcher Android Python

`run/run-androidOS.py` è l'entry point Python Linux del launcher Android e delega l'intero flusso a `tools/android/app-test-runner/app-test-runner.py`, senza duplicare lifecycle, build, installazione, test o cleanup. La configurazione è centralizzata in `project.json` → `execution.tools.android.app_test_runner.profiles`: usare `--scenario run_debug` per compilare/installare/avviare Ciao-GUI senza test e lasciare app/AVD aperti; `--scenario pipeline` per la pipeline ordinaria Ciao-GUI oppure `--scenario ui_e2e` per UI E2E. `-c FILE` seleziona un progetto alternativo. Su Linux, `py_compile` e 5/5 test unitari sono PASS; pipeline ordinaria e UI E2E runtime sono PASS con JDK 17 (report UI E2E `app-test-runner-20261224-235005.json`). Non è previsto un launcher Bash alternativo su Linux.

### Launcher Web Windows Python

`run/webOS-run.py` converte il launcher PowerShell `run/webOS-run.ps1`: verifica la presenza di Trunk (senza pin esatto), Cargo, Rustup e target WASM, prepara gli output Windows, verifica/avvia il backend Google Drive locale, avvia Trunk in Debug/Release e gestisce log e cleanup del backend avviato. **Test automatici predisposti: 16; esecuzione non ancora effettuata.** Nessuna build Cargo, prova HTTP o sessione Trunk reale è stata eseguita. **DA TESTARE su Windows**. PowerShell e task VS Code restano il riferimento operativo.

### Launcher Native Windows Python

`run/windowsOS-run.py` converte il launcher PowerShell `run/windowsOS-run.ps1`: seleziona Release/Debug (default Release), verifica root Git, directory Cargo e `Cargo.lock`, prepara `CARGO_TARGET_DIR` e `CIAO_GUI_LOG_DIR`, quindi esegue `cargo run --locked -p ciao-gui-native --bin ciao-gui` propagando l'exit code. `py_compile` e **13/13 test unitari PASS nel container Linux dell'assistente**; non è stata eseguita una build Cargo né una prova runtime Windows. **DA TESTARE su Windows**. PowerShell e task VS Code restano il riferimento operativo.

### Launcher Web Python

`run/run-webOS.py` è il launcher Python Web per Linux e macOS; il launcher Bash residuo è `run/run-webOS-macos.sh` e accetta soltanto host macOS: controlla Trunk e il target WASM, seleziona Debug/Release, avvia Trunk e registra il log. Su Linux compila e avvia il backend locale Google Drive se non è già attivo, poi lo arresta quando termina Trunk; su macOS, come il Bash, non avvia il backend. `py_compile` e **17/17 test unitari PASS su Linux (2026-12-24)**. Runtime Python e Bash Debug/Release: build backend/client e avvio Trunk completati per tutti e quattro i percorsi; Ctrl+C eseguito; cleanup PASS (health backend non raggiungibile, processo assente, porte 8080/8081 libere). Browser verificato manualmente per Python Debug, Python Release, Bash Debug e Bash Release; confronto browser completato su Linux. Le task VS Code Web Debug/Release su Linux invocano `run/run-webOS.py`; Windows continua a usare PowerShell e macOS mantiene Bash finché il launcher Python non sarà testato. Compatibilità macOS **DA TESTARE**.

#### Pulizia metadati macOS

`setup/cleanup-macos-metadata.py` è l'implementazione Python multipiattaforma usata dal coordinatore workspace; il corrispondente Bash è stato rimosso. Rimuove esclusivamente file AppleDouble (`._*`) e `.DS_Store`, escludendo `.git` e i collegamenti/reparse point; accetta `-path DIRECTORY` oppure usa la root Git Ciao-GUI. Su Linux (2026-12-25), `py_compile` e la suite `python3 scripts/setup/tests/test_cleanup_macos_metadata.py -v` sono risultati **PASS (9/9)**; l'esecuzione reale dal coordinatore ha completato lo STEP 1/2. La prova isolata precedente su directory temporanea ha verificato la rimozione dei soli metadati previsti e la protezione di `.git`, file ordinari, symlink e file esterni. Windows/reparse point e macOS/symlink restano da verificare sui rispettivi host.

## Preparazione directory build

`setup/setup-build.py` è il preparatore Python multipiattaforma delle directory `build/`; il coordinatore `setup/workspace-startup.py` lo invoca come STEP 2/2. Predispone le directory per Linux, macOS, Windows, Android e iOS leggendo `project.json` → `execution.build_layout`; `-c FILE` consente fixture alternative. Su Linux (2026-12-25), `py_compile`, suite dedicata **14/14 PASS** ed esecuzione coordinata STEP 2/2 sono state verificate; la task VS Code `folderOpen` resta da verificare.

## Fase di conversione e orchestratore generale

Per Linux, la conversione Bash → Python elimina i corrispondenti launcher e aggiorna tutte le invocazioni e le guide; non vengono mantenuti fallback Bash. Le implementazioni specifiche macOS/iOS e Windows restano fuori dalla fase Linux.

L'orchestratore interattivo generale per selezionare e avviare gli strumenti sarà progettato e realizzato soltanto dopo il completamento delle conversioni e dei test su tutte le piattaforme e i target pertinenti. Non va confuso con l'orchestratore dedicato ai test Android. La sequenza e i criteri sono definiti in [Stato della conversione degli strumenti Python](../docs/comuni/stato-strumenti.md).

## Suite di test

L'entry point aggregato è `python3 scripts/test/test-suite.py`. Gli helper dei singoli step si trovano nella stessa directory `scripts/test/`. La suite viene eseguita localmente.

`test/test-native-logging.py` è la conversione Python del controllo mirato Native Logging Linux. Esegue i test Rust dei package condivisi/Native, i controlli statici MessageBox/logger, i test write/flush e una prova runtime su file e stderr. La suite Python dedicata è `python3 scripts/test/tests/test_native_logging.py -v`. La suite aggregata `test-suite.py` invoca il runner Python `test/test-native-logging.py`. Su Linux, il 2026-12-26, `--step native-logging` è stato ripetuto con esito **PASS=1, FAIL=0, BLOCKED=0, SKIP=0**. Restano da verificare manualmente MessageBox/rendering e il comportamento reale del filesystem nei casi write/flush.

## Strumenti Android

Gli strumenti generici e riutilizzabili sono raccolti in [`tools/`](../tools/README.md); ogni strumento ha la propria documentazione accanto al codice.

## Regole per i percorsi

Gli script sono annidati almeno un livello sotto `scripts/`. Gli script che individuano autonomamente la root del repository devono risalire due livelli dalla propria directory (`scripts/<categoria>/..`). Gli strumenti generici sotto `tools/<categoria>/` devono risalire due livelli (`tools/<categoria>/..`). I chiamanti devono riferirsi ai percorsi versionati completi, non a vecchi nomi o percorsi piatti sotto `scripts/`.

Verifica task VS Code Web su Linux (2026-12-24): `03 RUN - Web Debug` e `04 RUN - Web Release` eseguiti con esito positivo per invocazione del launcher Python, build client e avvio Trunk/backend. Arresto manuale con Ctrl+C (exit code 130 atteso); questa prova non costituisce una nuova verifica browser o cleanup.


### Validatore della configurazione del progetto

Il validatore legge lo schema Draft 2020-12 da `schemas/project.schema.json`, controlla i vincoli strutturali e applica le regole semantiche su identificatori, riferimenti, cardinalità e relazioni. La dipendenza Python è dichiarata in `scripts/project-config/requirements.txt`.

- Validazione: `python3 scripts/project-config/validate-project.py -c project.json`
- Test unitari: `python3 scripts/project-config/tests/test_validate_project.py -v`
- Se `-c` è omesso, viene usato `project.json` nella root del repository.

Gli esempi sintetici del contratto v1 sono in `schemas/examples/`. Non costituiscono la configurazione reale di Ciao-GUI.
