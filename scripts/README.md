# Scripts del repository

Gli script sono organizzati per responsabilità. Eseguire i comandi dalla root `Ciao-GUI`, salvo diversa indicazione.

| Directory | Contenuto |
|---|---|
| `build/` | Helper di compilazione condivisi, come `linux-native-cargo.sh` e la conversione `linux-native-cargo.py`. |
| `android/` | Diagnostica Android, inclusa la raccolta non distruttiva del warning SDK XML. |
| `check/` | Controlli non distruttivi dell'ambiente Linux/macOS e Windows. |
| `configure/google-drive/` | Helper locali per credenziali OAuth Desktop, Web e iOS. |
| `diagnostics/` | Raccolta di report e informazioni per incidenti di test. |
| `lib/` | Helper riutilizzabili da task e launcher, ad esempio Bash moderno su macOS. |
| `run/` | Launcher per Desktop Linux/macOS/Windows, Web, Android e iOS. |
| `setup/` | Preparazione delle directory `build/` e aggiornamento delle toolchain. |
| `test/` | Orchestratore e test automatici locali. |

### Wrapper Bash moderno macOS

`lib/with-modern-bash.py` è la conversione Python di `lib/with-modern-bash.sh`: individua Homebrew, risolve `brew --prefix bash`, verifica che l'eseguibile sia Bash major >= 4 e inoltra tutti gli argomenti allo script richiesto tramite `exec`. La suite `python3 scripts/lib/tests/test_with_modern_bash.py -v` ha restituito **8/8 PASS nel container Linux dell'assistente** (`py_compile` incluso). I comandi Homebrew/Bash sono simulati: nessuna verifica con Homebrew o Bash installato su macOS è stata effettuata. **DA TESTARE su macOS**. Il wrapper Bash e le task VS Code che lo invocano restano invariati e operativi.

## Launcher principali

- Linux Desktop: `bash scripts/run/run-linuxOS.sh`
- macOS Desktop: `bash scripts/run/run-macOS.sh`
- Windows Desktop: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/windowsOS-run.ps1` (riferimento operativo); conversione Python `python scripts/run/windowsOS-run.py` **DA TESTARE su Windows**.
- Web Linux/macOS: `bash scripts/run/run-webOS.sh` (riferimento operativo); conversione Python `python3 scripts/run/run-webOS.py`: su Kubuntu 26.10 `py_compile`, 17/17 test unitari e runtime Python Debug PASS; runtime Bash Debug ha completato build backend/client e avviato Trunk, con verifica browser non confermata separatamente e cleanup Bash Debug PASS (backend non raggiungibile, processo assente, porte 8080/8081 libere). Runtime Python Release: build backend/client completate, Trunk 0.22.3 avviato su 8080 e sessione interrotta con Ctrl+C; verifica browser non confermata separatamente; cleanup Python Release PASS (backend non raggiungibile, processo assente, porte 8080/8081 libere). Runtime Bash Release: backend compilato e avviato su 8081, client Release compilato con Trunk 0.22.3 e server avviato su 8080; Ctrl+C eseguito, pagina verificata nel browser e cleanup Bash Release PASS (backend non raggiungibile, processo assente, porte 8080/8081 libere). Build, avvio Trunk e cleanup PASS per Python/Bash in Debug e Release; browser confermato solo per Python Debug e Bash Release, non confermato per Python Release e Bash Debug.
- Web Windows: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1` (riferimento operativo); conversione Python `python scripts/run/webOS-run.py --profile Release|Debug` **DA TESTARE su Windows**.
- Android Python: `python3 scripts/run/run-androidOS.py` (nuovo entry point, DA TESTARE su Kubuntu).
- Android Bash: `bash scripts/run/run-androidOS.sh` (fallback operativo fino alla verifica di parità).
- iOS: `bash scripts/run/run-iOS.sh` (riferimento operativo); conversione Python `python3 scripts/run/run-iOS.py` **DA TESTARE su macOS**.

### Launcher iOS Python

`run/run-iOS.py` è la conversione Python del launcher `run/run-iOS.sh`. Gestisce build Debug/Release per Simulator e iPhone, generazione progetto Xcode da `project.yml`, scheme LLDB, selezione dispositivi, provisioning profile e Team ID, archive/export IPA per Release su iPhone e installazione senza avvio. Il Bash e le task VS Code restano invariati e operativi. La suite `python3 scripts/run/tests/test_run_ios.py -v` contiene 23 test predisposti, **NON ESEGUITI**. Nessuna esecuzione Xcode, build Rust, firma, installazione o verifica Simulator/iPhone è stata eseguita. **DA TESTARE su macOS**, separatamente su Simulator e iPhone reale.

### Configurazione OAuth Desktop su macOS

`configure/google-drive/configure-google-drive-macos.py` è la conversione Python del configuratore Bash macOS. Salva Client ID e Client Secret in `~/Library/Application Support/com.Dave2K.Ciao-GUI/`, acquisisce il secret senza eco, mantiene i valori esistenti con Invio e applica permessi directory `700` e file `600`. Non contatta Google e non modifica il portachiavi o il refresh token. Sono predisposti 14 test unitari, **NON ESEGUITI**; nessun test o controllo permessi su macOS reale è stato eseguito. **DA TESTARE su macOS**. Il Bash resta il riferimento operativo fino alla verifica di parità.

### Configurazione OAuth iOS su macOS

`configure/google-drive/configure-google-drive-ios-macos.py` è la conversione Python del configuratore Bash: configura esclusivamente il Client ID OAuth di tipo iOS in `~/Library/Application Support/com.Dave2K.Ciao-GUI/google-drive-ios-client-id`. Verifica il suffisso `.apps.googleusercontent.com`, mantiene il valore esistente con Invio e applica permessi directory `700` e file `600`; non richiede né salva un Client Secret. Sono predisposti 14 test unitari, **NON ESEGUITI**. Runtime, permessi e parità su macOS **DA TESTARE**. Il Bash resta il riferimento operativo. Esecuzione suite: `python3 scripts/configure/google-drive/tests/test_configure_google_drive_ios_macos.py -v`.

`configure/google-drive/configure-google-drive-ios-macos.sh` è il riferimento Bash operativo/fallback fino alla verifica di parità della conversione Python descritta sopra.

I launcher shell che prima terminavano con `-run.sh` ora usano il prefisso `run-`. I nomi PowerShell restano invariati e sono nella stessa directory `run/`.

### Launcher Native macOS

`run/run-macOS.py` è la conversione Python del launcher `run/run-macOS.sh`: seleziona Debug/Release, compila il package Native con Cargo `--locked`, genera il bundle `Ciao-GUI.app`, crea l'icona `.icns`, valida `Info.plist` e il binario Mach-O, registra il bundle tramite LaunchServices quando disponibile e lo avvia con `open -n -W`. Sono predisposti 19 test unitari; **NON ESEGUITI**. Nessuna build Cargo, generazione bundle o verifica runtime macOS è stata eseguita. **DA TESTARE su macOS**. Bash e task VS Code restano invariati e operativi.

### Launcher Native Linux principale

`run/run-linuxOS.py` è la conversione Python del launcher `run/run-linuxOS.sh`: seleziona Release/Debug, compila tramite l'helper Bash `build/linux-native-cargo.sh`, verifica l'eseguibile, registra la desktop entry Wayland/KDE, aggiorna la cache KDE quando disponibile e avvia l'app. Su Kubuntu 26.10, il 2026-12-23, `py_compile` e la suite `python3 scripts/run/tests/test_run_linux_os.py -v` sono risultati PASS (20/20). Il confronto runtime positivo Python/Bash è stato completato in Debug e Release: tutti e quattro gli avvii hanno completato Cargo, scritto la desktop entry, creato la finestra Slint e terminato regolarmente il ciclo eventi e l'applicazione (exit code 0). La parità è confermata per il percorso positivo in entrambi i profili, non per tutti i casi limite. Rimane un warning non bloccante di `desktop-file-validate` su `Categories=Utility;Development;`, da correggere separatamente. La versione Python non è collegata alle task VS Code; Bash e task restano invariati e operativi.

### Helper Native Linux

`run/linuxOS-run.py` è la conversione di `scripts/linuxOS-run.sh`, il launcher diretto legacy con scelta Release (predefinita) o Debug. Verifica host Linux, root e `Cargo.lock`, prepara `CARGO_TARGET_DIR` e `CIAO_GUI_LOG_DIR`, quindi invoca l'helper Python `build/linux-native-cargo.py`. Su Kubuntu 26.10 (2026-12-23), `py_compile` e la suite `python3 scripts/run/tests/test_linux_os_run.py -v` sono risultati PASS (**14/14**). Le prove runtime Python Debug e Release hanno eseguito build reali tramite l'helper Python, creato la finestra Slint e terminato regolarmente i cicli eventi. Il confronto runtime positivo con `scripts/linuxOS-run.sh` Bash ha superato entrambi i profili: build e avvio/chiusura regolari, exit code 0 per Bash e Python. Restano da confrontare streaming, logging e casi limite; il Bash resta il riferimento operativo fino alla verifica complessiva.

`run/linux-nativeOS-run.py` è la conversione Python del selettore Debug/Release del precedente `linux-nativeOS-run.sh`; non è collegato al launcher principale `run-linuxOS.sh`. Su Kubuntu 26.10 (2026-12-23), `py_compile` e la suite `scripts/run/tests/test_linux_native_os_run.py` hanno restituito **16/16 PASS**. Il confronto runtime Python/Bash è stato completato in Debug e Release: tutti e quattro gli avvii hanno completato Cargo, creato la finestra Slint e terminato regolarmente l'applicazione (exit code 0). La parità di base è confermata per il percorso positivo Debug/Release; Bash resta il riferimento operativo fino alle verifiche degli altri casi limite.

`build/linux-native-cargo.py` è la conversione Python di `build/linux-native-cargo.sh`: inoltra gli argomenti a Cargo, delega a `tee` la duplicazione binaria di stdout/stderr nel log cumulativo e nel terminale, normalizza i return code negativi da segnale nella convenzione shell e propaga il codice di Cargo o di `tee` (con priorità a Cargo). Su Kubuntu 26.10 (2026-12-23), `py_compile` e la suite `test_linux_native_cargo.py` sono risultati **PASS (14/14)**. Il confronto runtime Bash/Python ha verificato la parità per stream misto stdout/stderr, byte UTF-8 non validi, apertura log impossibile, SIGTERM (143 per entrambi) e fallimento di `tee` (31 per entrambi). Dopo l'ultima modifica dell'helper, le build Native Debug e Release sono state ripetute su Kubuntu 26.10 tramite `run/linuxOS-run.py`: entrambe hanno completato Cargo, creato la finestra Slint e terminato regolarmente l'applicazione (exit code 0). Il Bash resta il riferimento operativo fino a ulteriori verifiche di parità. `run/linux-nativeOS-run.py` continua temporaneamente a usare l'helper Bash; `run/linuxOS-run.py` usa invece l'helper Python. Il Bash resta il riferimento operativo fino alla nuova verifica di parità.

### Diagnostica Android SDK XML

`android/diagnose-sdk-xml-warning.py` è la conversione Python della diagnostica non distruttiva del warning SDK XML versione 4. Raccoglie versioni host/SDK, configurazione Gradle, metadati XML, log Android/Gradle e installazioni Android Studio; salva un report datato sotto `tmp/android-sdk-xml-warning/`. Non installa, aggiorna o modifica componenti. La suite dedicata è `python3 scripts/android/tests/test_diagnose_sdk_xml_warning.py`; l'esito è ancora **DA ESEGUIRE**. Il Bash originale resta disponibile come fallback.

### Configurazione Google Drive Desktop su Windows

`configure/google-drive/configure-google-drive-windows.py` converte il configuratore PowerShell Windows. Salva Client ID e Client Secret in `%APPDATA%/Dave2K/Ciao-GUI/config/`, acquisisce il secret senza eco, mantiene i valori esistenti con Invio e applica ACL non ereditate con Full Control soltanto all'utente corrente, SYSTEM e Administrators tramite `icacls.exe`. Non contatta Google e non modifica il portachiavi o il refresh token. Test isolati: `python scripts/configure/google-drive/tests/test_configure_google_drive_windows.py -v`; **14/14 PASS nel container Linux dell'assistente**, con chiamate a `whoami.exe` e `icacls.exe` simulate. **DA TESTARE su Windows** per verificare SID e ACL NTFS reali. Il PowerShell originale resta il riferimento operativo.

`configure/google-drive/configure-google-drive-web-windows.py` converte il configuratore OAuth Web Windows. Salva Client ID e Client Secret in `%APPDATA%/Dave2K/Ciao-GUI/config/`, verifica il suffisso del Client ID, acquisisce il secret senza eco, mantiene i valori esistenti con Invio e applica ACL non ereditate a directory e file per utente corrente, SYSTEM e Administrators tramite `icacls.exe`. Non contatta Google. Test predisposti: `python scripts/configure/google-drive/tests/test_configure_google_drive_web_windows.py -v` (**13 test**, non eseguiti); SID e ACL NTFS reali **DA TESTARE su Windows**. Il PowerShell originale è stato ripristinato dalla versione integra precedente alla riorganizzazione dei percorsi e resta il riferimento operativo.
`test/test-google-drive-oauth-windows.py` è la conversione Python del test isolato dell'helper OAuth Desktop Windows. Usa credenziali fittizie e APPDATA temporanea, invoca il configuratore Python reale e verifica contenuti e ACL NTFS tramite lettura `Get-Acl` in PowerShell. Non contatta Google. Esecuzione: `python scripts/test/test-google-drive-oauth-windows.py`; **DA TESTARE su Windows**. Il test PowerShell originale resta disponibile fino alla verifica di parità.

### Configurazione Google Drive Desktop su Linux

`configure/google-drive/configure-google-drive-linux.py` è la conversione Python di `configure-google-drive/configure-google-drive-linux.sh`. Salva localmente Client ID e Client Secret OAuth Desktop in `$XDG_CONFIG_HOME/ciao-gui/` quando `XDG_CONFIG_HOME` è assoluto, altrimenti in `~/.config/ciao-gui/`. Il Client Secret viene acquisito senza eco; directory e file sono impostati rispettivamente a `700` e `600`. Non contatta Google e non modifica il portachiavi o il refresh token. Test isolati: `python3 scripts/configure/google-drive/tests/test_configure_google_drive_linux.py -v`. La conversione è **DA TESTARE su Kubuntu**; il Bash originale resta il riferimento operativo fino alla verifica di parità.

### Configurazione Google Drive Web su Linux

`configure/google-drive/configure-google-drive-web-linux.py` converte il configuratore OAuth Web Linux. Salva Client ID e Client Secret nella directory utente `~/.config/ciao-gui/` oppure sotto `XDG_CONFIG_HOME/ciao-gui/` se la variabile è assoluta. Il secret viene acquisito con `getpass`, senza eco; directory e file hanno permessi rispettivamente `700` e `600`. Non contatta Google e non avvia il backend. Test isolati: `python3 scripts/configure/google-drive/tests/test_configure_google_drive_web_linux.py -v`. **8/8 test PASS nel container Linux dell'assistente**; esecuzione su Kubuntu **DA TESTARE**. Il Bash resta il riferimento operativo fino alla verifica di parità.

### Launcher Android Python

`run/run-androidOS.py` è l'entry point Python Linux del launcher Android e delega l'intero flusso a `tools/android/app-test-runner/app-test-runner.py`, senza duplicare lifecycle, build, installazione, test o cleanup. La configurazione è `tools/android/app-test-runner/params.json`: usare `params.ciao-pipeline.example.json` per la pipeline ordinaria Ciao-GUI oppure `params.ui-e2e.example.json` per UI E2E. L'argomento `-path FILE` viene inoltrato all'orchestratore. I test isolati del launcher sono 5/5 PASS nel container Linux dell'assistente; il test su Kubuntu è **DA TESTARE**. Il launcher Bash resta il fallback operativo.

### Launcher Web Windows Python

`run/webOS-run.py` converte il launcher PowerShell `run/webOS-run.ps1`: verifica la presenza di Trunk (senza pin esatto), Cargo, Rustup e target WASM, prepara gli output Windows, verifica/avvia il backend Google Drive locale, avvia Trunk in Debug/Release e gestisce log e cleanup del backend avviato. **Test automatici predisposti: 16; esecuzione non ancora effettuata.** Nessuna build Cargo, prova HTTP o sessione Trunk reale è stata eseguita. **DA TESTARE su Windows**. PowerShell e task VS Code restano il riferimento operativo.

### Launcher Native Windows Python

`run/windowsOS-run.py` converte il launcher PowerShell `run/windowsOS-run.ps1`: seleziona Release/Debug (default Release), verifica root Git, directory Cargo e `Cargo.lock`, prepara `CARGO_TARGET_DIR` e `CIAO_GUI_LOG_DIR`, quindi esegue `cargo run --locked -p ciao-gui-native --bin ciao-gui` propagando l'exit code. `py_compile` e **13/13 test unitari PASS nel container Linux dell'assistente**; non è stata eseguita una build Cargo né una prova runtime Windows. **DA TESTARE su Windows**. PowerShell e task VS Code restano il riferimento operativo.

### Launcher Web Python

`run/run-webOS.py` converte `run/run-webOS.sh` per Linux e macOS: controlla Trunk e il target WASM, seleziona Debug/Release, avvia Trunk e registra il log. Su Linux compila e avvia il backend locale Google Drive se non è già attivo, poi lo arresta quando termina Trunk; su macOS, come il Bash, non avvia il backend. `py_compile` e **17/17 test unitari PASS su Kubuntu 26.10 (2026-12-24)**. Runtime Python e Bash Debug/Release: build backend/client e avvio Trunk completati per tutti e quattro i percorsi; Ctrl+C eseguito; cleanup PASS (health backend non raggiungibile, processo assente, porte 8080/8081 libere). Browser confermato per Python Debug e Bash Release; non confermato separatamente per Python Release e Bash Debug. La parità visiva browser resta parziale. Compatibilità macOS **DA TESTARE**. Le task VS Code continuano a richiamare gli script Bash, che restano il riferimento operativo.

#### Pulizia metadati macOS

`setup/cleanup-macos-metadata.py` è la conversione Python multipiattaforma degli script `setup/cleanup-macos-metadata.sh` e `setup/cleanup-macos-metadata.ps1`. Rimuove esclusivamente file AppleDouble (`._*`) e `.DS_Store`, escludendo `.git` e i collegamenti/reparse point; accetta `-path DIRECTORY` oppure usa la root Git Ciao-GUI. Suite predisposta: `python scripts/setup/tests/test_cleanup_macos_metadata.py -v` (**8 test, NON ESEGUITI**). Bash e PowerShell restano i riferimenti operativi; la conversione è **DA TESTARE su Kubuntu, Windows e macOS**.

## Preparazione directory build

`setup/setup-build.py` è la conversione Python multipiattaforma di `setup/setup-build.sh` e `setup-build.ps1`. Predispone le 70 directory locali `build/` per Linux, macOS, Windows, Android e iOS, senza compilare o rimuovere file. È **DA TESTARE sugli host reali**; la task VS Code `40 SUPPORTO - Prepara directory build` continua a usare gli script originali. Non usa `-path`: non legge configurazioni o file esterni, ma ricava la root Git dalla posizione dello script.

## Fase di conversione e orchestratore generale

Durante la conversione Bash → Python, ogni script viene accompagnato automaticamente dall'aggiornamento della documentazione tecnica e dello stato/trace, con distinzione esplicita tra test automatici e verifiche reali ancora **DA TESTARE**. Gli script originali restano operativi fino alla verifica della parità.

L'orchestratore interattivo generale per selezionare e avviare gli strumenti sarà progettato e realizzato soltanto dopo il completamento delle conversioni e dei test su tutte le piattaforme e i target pertinenti. Non va confuso con l'orchestratore dedicato ai test Android. La sequenza e i criteri sono definiti in [Stato della conversione degli strumenti Python](../docs/comuni/stato-strumenti.md).

## Suite di test

L'entry point aggregato è `python3 scripts/test/test-suite.py`. Gli helper dei singoli step si trovano nella stessa directory `scripts/test/`. La suite viene eseguita localmente.

`test/test-native-logging.py` è la conversione Python del controllo mirato Native Logging Linux. Esegue i test Rust dei package condivisi/Native, i controlli statici MessageBox/logger, i test write/flush e una prova runtime su file e stderr. La suite Python dedicata è `python3 scripts/test/tests/test_native_logging.py -v`. La conversione è stata eseguita su Kubuntu 26.10 il 2026-12-24 e non è ancora collegata a `test-suite.py`; `test/test-native-logging.sh` resta il riferimento operativo fino alla verifica di parità.

## Strumenti Android

Gli strumenti generici e riutilizzabili sono raccolti in [`tools/`](../tools/README.md); ogni strumento ha la propria documentazione accanto al codice.

## Regole per i percorsi

Gli script sono annidati almeno un livello sotto `scripts/`. Gli script che individuano autonomamente la root del repository devono risalire due livelli dalla propria directory (`scripts/<categoria>/..`). Gli strumenti generici sotto `tools/<categoria>/` devono risalire due livelli (`tools/<categoria>/..`). I chiamanti devono riferirsi ai percorsi versionati completi, non a vecchi nomi o percorsi piatti sotto `scripts/`.
