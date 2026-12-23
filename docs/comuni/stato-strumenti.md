# Stato della conversione degli strumenti Python

## Scopo e regole del registro

Questo documento è la fonte canonica per lo stato della conversione degli script e per l'adozione dello standard JSON. Viene aggiornato insieme a ogni fase significativa della migrazione.

La strategia multipiattaforma resta: **Kubuntu/Linux → Windows → macOS/iOS**. La logica condivisa viene implementata una volta in Python; le verifiche di compatibilità sono registrate separatamente per ogni piattaforma.

Gli esiti ammessi sono:
- **PASS** — prova eseguita e superata, con evidenza disponibile;
- **FAIL** — prova eseguita e non superata;
- **NON ESEGUITO** — prova non ancora effettuata;
- **DA TESTARE** — conversione disponibile, ma verifica sul target reale ancora da completare;
- **NON APPLICABILE** — prova non pertinente allo strumento o alla piattaforma.

Un test unitario simulato non equivale a una prova runtime. Un risultato su Kubuntu non certifica Windows o macOS.

## Regole della fase di conversione

Durante la migrazione Bash → Python, ogni conversione include automaticamente e nello stesso intervento:
1. implementazione Python e test automatici pertinenti;
2. aggiornamento della documentazione tecnica canonica dello strumento;
3. aggiornamento di questo inventario/trace con copertura, risultati effettivamente ottenuti e verifiche ancora da eseguire;
4. indicazione **DA TESTARE** per ogni piattaforma o target reale non ancora verificato.

I test eseguiti nell'ambiente di sviluppo dell'assistente sono registrati separatamente dalle verifiche sugli host reali. Fino alla verifica della parità, gli script Bash/PowerShell originali restano il riferimento operativo e non si spostano task o launcher sulla versione Python.

### Orchestratore interattivo generale

È prevista la realizzazione di un orchestratore interattivo generale per selezionare e avviare gli strumenti convertiti. La sua progettazione e implementazione sono **rinviate** fino a quando:
- le conversioni degli script pianificati sono completate;
- le verifiche di compatibilità e runtime sono state eseguite su tutte le piattaforme e su tutti i target pertinenti;
- gli esiti e le eventuali eccezioni sono stati consolidati nella documentazione.

L'orchestratore generale non va confuso con `tools/android/app-test-runner/`, che è specifico della pipeline di test Android e resta indipendente da questa decisione.

## Standard comune

| Requisito | Stato |
|---|---|
| Configurazione componenti in JSON; selezione platform/target e modalità output via CLI | IMPLEMENTATO IN update-environment |
| Un `params.json` effettivo per ogni strumento | DA APPLICARE |
| `params.example.json` per ogni strumento | DA APPLICARE |
| Argomenti CLI `--platform`, `--target`, `-path`, `--silent` | IMPLEMENTATI IN update-environment; gli altri strumenti mantengono il proprio contratto |
| Ricerca predefinita nella cartella dello strumento | IMPLEMENTATA NEL MODULO COMUNE; integrata in `update-environment` |
| Validazione rigorosa e diagnostica | IMPLEMENTATA NEL MODULO COMUNE |
| Test automatici del modulo comune | `config.py`: 13/13 PASS su Kubuntu; `interaction.py`: 11/11 PASS su Kubuntu (suite legacy) |

## Inventario strumenti

| Strumento / area | Implementazione attuale | Standard JSON | Test Kubuntu/Linux | Windows | macOS/iOS | Prossimo lavoro |
|---|---|---|---|---|---|---|
| `tools/common/config.py` | Prima versione implementata | Nativo | PASS: 13/13 test unitari | NON ESEGUITO | NON ESEGUITO | Integrare nei tool |
| `tools/common/interaction.py` | Primitive prompt precedenti | LEGACY, da superare | PASS: 11/11 test della suite legacy; non certifica la conformità allo standard JSON | NON ESEGUITO | NON ESEGUITO | Rimuovere solo dopo aver verificato che nessun consumer la usi |
| `tools/android/emulator-lifecycle.py` | Python lifecycle AVD/app; apertura Recenti tramite gesto verificato; riconoscimento schede Pixel Launcher tramite etichetta accessibile localizzata | JSON implementato; configurazione obbligatoria e solo `-path`; params in `tools/android/params.json` | Suite 27/27 PASS su Kubuntu. Runtime Android Settings Phone/Tablet e pipeline completa Ciao-GUI su AVD Phone PASS | NON ESEGUITO | NON ESEGUITO | Verificare lifecycle, builder e orchestratore su Windows e macOS/iOS |
| `tools/android/android-build.py` | Builder Python; configurazione dedicata in `tools/android/build/params.json` e modello in `build/params.example.json` | JSON implementato; solo `-path` | PASS: build Debug reale su AVD Phone (ABI x86_64; Cargo e Gradle completati); suite 28/28 PASS | NON ESEGUITO | NON ESEGUITO | Eseguire pipeline Ciao-GUI su Kubuntu; poi verificare Windows e macOS/iOS |
| `tools/android/app-test-runner/app-test-runner.py` | Orchestratore Python; modalità `ui_e2e` aggiunta per build con feature Slint, avvio MCP, suite Android UI E2E e cleanup forwarding | JSON implementato; solo `-path`; `params.example.json` disponibile | Baseline precedente 14/14 PASS; suite aggiornata **NON ESEGUITA**; modalità `ui_e2e` **DA TESTARE** su Kubuntu/AVD. Runtime storico `installed_app` e pipeline standard PASS | NON ESEGUITO | NON ESEGUITO | Eseguire suite aggiornata e runtime `ui_e2e` su Kubuntu/AVD; poi verificare Windows e macOS/iOS |
| `scripts/setup/update-environment` | CLI Python per selezione platform/target, validazione, controlli enabled, inclusione common e visualizzazione dei moduli configurati; nessuna installazione o verifica runtime. | `--platform` e `--target` obbligatori (`--target` accetta uno o più target); `-path FILE` opzionale; `--silent` opzionale; `enabled` applicato a piattaforma, target, moduli e componenti annidati; `common` incluso una sola volta prima dei target selezionati quando abilitato | **PASS: 29/29 test su Kubuntu (2026-12-23)**; CLI multi-target `desktop web android` exit code 0, selezione `common` una volta e ordine target corretto; sola visualizzazione | NON ESEGUITO | NON ESEGUITO | PARCHEGGIATO (2026-12-23, su richiesta utente: non al PC). Alla ripresa: definire il contratto diagnostico e le dipendenze Linux common; poi implementare gli adapter Python per gruppi, mantenendo Bash/PowerShell fino alla parità |
| `scripts/run/linux-nativeOS-run.py` | Conversione Python del selettore profilo Native Linux; delega ancora a `linux-native-cargo.sh` | N/A | **DA TESTARE**: 16/16 test unitari/integrati nel container Linux; test Kubuntu non eseguito | NON APPLICABILE | NON APPLICABILE | Verificare su Kubuntu; mantenere Bash come riferimento fino alla verifica |
| `scripts/build/linux-native-cargo.py` | Conversione Python dell'helper Cargo Linux; non ancora collegata ai launcher | N/A | **DA TESTARE**: 11/11 test unitari e integrazione con eseguibile Cargo simulato nel container Linux dell'assistente; nessun test Cargo reale o Kubuntu | NON APPLICABILE | NON APPLICABILE | Verificare log, streaming e propagazione exit code su Kubuntu; poi valutare il collegamento dal runner Python |
| `scripts/setup/setup-build.py` | Conversione Python multipiattaforma; non collegata alla task `40 SUPPORTO` | N/A — nessun file di configurazione o percorso esterno; root Git derivata dallo script | **DA TESTARE**: 14/14 test unitari e integrazione Git reale nel container Linux dell'assistente; nessuna verifica Kubuntu reale | DA TESTARE | DA TESTARE | Verificare creazione e sicurezza delle directory sui tre host; solo dopo valutare il passaggio della task VS Code |
| `scripts/run/run-androidOS.py` | Entry point Python Linux che delega a `tools/android/app-test-runner/app-test-runner.py`; non duplica lifecycle/build/test | Riusa `tools/android/app-test-runner/params.json`; `-path FILE` inoltrato all'orchestratore | **PASS: 5/5 test isolati nel container Linux dell'assistente**; **DA TESTARE su Kubuntu** (nessun runtime Android avviato) | NON APPLICABILE | NON APPLICABILE | Verificare wrapper e pipeline ordinaria/UI E2E su Kubuntu; mantenere Bash come fallback fino alla parità |
| `scripts/configure/google-drive/configure-google-drive-linux.py` | Configurazione locale credenziali OAuth Google Drive Desktop su Linux; Client Secret senza eco, XDG config, directory `700`, file `600`; nessuna chiamata di rete | N/A — configurazione interattiva locale, nessun JSON | **DA TESTARE**: 10/10 test unitari PASS nel container Linux dell'assistente; esecuzione reale su Kubuntu non effettuata | NON APPLICABILE | NON APPLICABILE | Confrontare con `configure-google-drive-linux.sh` su Kubuntu; mantenere Bash come riferimento fino alla parità |
| `scripts/configure/google-drive/configure-google-drive-web-linux.py` | Configurazione locale credenziali OAuth Google Drive Web su Linux; Client Secret senza eco, XDG config, directory `700`, file `600`; nessuna chiamata di rete | N/A — configurazione interattiva locale, nessun JSON | **DA TESTARE**: 8/8 test unitari PASS nel container Linux dell'assistente; esecuzione reale su Kubuntu non effettuata | NON APPLICABILE | NON APPLICABILE | Confrontare con `configure-google-drive-web-linux.sh` su Kubuntu; mantenere Bash come riferimento fino alla parità |
| `scripts/test/test-native-logging.py` | Conversione Python del test mirato Native Linux: test Rust workspace, controlli statici MessageBox/logger, test write/flush e prova runtime file/stderr | N/A — nessuna configurazione JSON | **DA TESTARE**: 7/7 test unitari Python PASS nel container Linux dell'assistente; runner completo non eseguito (Cargo/rustc assenti nel container); Kubuntu DA TESTARE | NON APPLICABILE | NON APPLICABILE | Confrontare con `test-native-logging.sh` su Kubuntu; solo dopo valutare il collegamento allo step `native-logging` |
| `scripts/android/diagnose-sdk-xml-warning.py` | Diagnostica non distruttiva SDK XML v4: versioni host/SDK, metadati, log Gradle/Android e installazioni Android Studio; report datato in `tmp/` | N/A — nessun parametro operativo; SDK rilevato da `ANDROID_SDK_ROOT`/`ANDROID_HOME` o percorso predefinito | **DA ESEGUIRE**: suite isolata predisposta; nessuna esecuzione o raccolta report reale ancora verificata | NON APPLICABILE | NON APPLICABILE | Eseguire suite nel container e poi diagnosi su Kubuntu; mantenere Bash come fallback |

## Evidenze di verifica

- `scripts/configure/google-drive/configure-google-drive-web-linux.py` — conversione del configuratore OAuth Web Linux, ripristinato dal contenuto integro precedente alla riorganizzazione dei percorsi. `py_compile` completato e **8/8 test unitari PASS nel container Linux dell'assistente** (2026-12-23): selezione XDG/HOME, validazione Client ID/Secret, mantenimento dei valori esistenti, scrittura privata e permessi `700`/`600`, nessuna esposizione del secret nell'output e conservazione delle credenziali se il Client ID non è valido. Nessun account o servizio Google contattato. Esecuzione su Kubuntu e confronto runtime con il Bash **DA TESTARE**; Bash resta il riferimento operativo.

- `scripts/configure/google-drive/configure-google-drive-linux.py` — conversione del configuratore OAuth Desktop Linux. `py_compile` completato e **10/10 test unitari PASS nel container Linux dell'assistente** (2026-12-23): selezione directory XDG/HOME, lettura valori esistenti, validazione, mantenimento dei valori con Invio, mancata esposizione del Client Secret nell'output, permessi `700`/`600`, sostituzione dei file e pulizia dei temporanei. Nessun accesso a Google o uso di credenziali reali. Esecuzione su Kubuntu **DA TESTARE**; lo script Bash resta il riferimento operativo.

- `scripts/test/test-native-logging.py` — conversione Python del collaudo mirato Native Linux: mantiene i quattro blocchi di verifica del Bash (test Rust workspace, cablaggio statico MessageBox/logger, test Rust write/flush e prova runtime del logger su file/stderr), aggiungendo 7 test unitari Python sulle funzioni di controllo e diagnostica. `py_compile` e **7/7 test unitari PASS nel container Linux dell'assistente** (2026-12-23). Il runner completo non è stato eseguito perché nel container non sono disponibili Cargo e rustc; nessuna verifica Kubuntu è stata eseguita. **DA TESTARE su Kubuntu**. `test-native-logging.sh` resta il riferimento operativo e lo step `native-logging` della suite aggregata non è stato modificato.

- `scripts/android/diagnose-sdk-xml-warning.py` — conversione Python non distruttiva della raccolta diagnostica K13; legge configurazione e metadati Android/Gradle, ricerca i warning nei log, censisce le installazioni Android Studio e scrive un report in `tmp/android-sdk-xml-warning/`. Suite dedicata `scripts/android/tests/test_diagnose_sdk_xml_warning.py` predisposta, **NON ESEGUITA**; nessun report reale raccolto. Kubuntu **DA TESTARE**. Lo script Bash originale resta fallback.
- `scripts/run/run-androidOS.py` — conversione del launcher Android come entry point sottile che inoltra `-path FILE` e il controllo del flusso a `app-test-runner.py`; non duplica selezione AVD/seriale, toolchain, build, installazione, smoke test o UI E2E. Configurazione Ciao-GUI ordinaria aggiunta in `tools/android/app-test-runner/params.ciao-pipeline.example.json`; resta disponibile `params.ui-e2e.example.json`. `py_compile` completato e **5/5 test PASS nel container Linux dell'assistente** (2026-12-23): costruzione comando, inoltro argomenti, rifiuto host non Linux, runner mancante, propagazione exit code ed errore di avvio. Nessun AVD/ADB/build reale avviato; **DA TESTARE su Kubuntu**. `scripts/run/run-androidOS.sh` resta il fallback operativo.

- `tools/android/app-test-runner/app-test-runner.py` — modalità `ui_e2e` aggiunta al runner Android: riutilizza `android-build.py` con `ui_testing=true`, avvia `CiaoActivity` con l'extra MCP, prepara `adb forward tcp:8091`, invoca la suite canonica `android-ui-e2e` e rimuove il forwarding residuo lasciando acceso l'AVD. Configurazione vincolata al package Ciao-GUI, senza script/argomenti di test personalizzati; chiusura app demandata alla suite tramite UI «Esci». Aggiunti test unitari per validazione della modalità, avvio MCP e cleanup idempotente. **Verifiche automatiche NON ESEGUITE**; runtime Kubuntu/AVD **DA TESTARE**. Launcher Bash invariato e ancora operativo.

- `scripts/setup/setup-build.py` — conversione Python di `setup-build.sh`/`setup-build.ps1`. `py_compile` completato e **14/14 test PASS** nel container Linux dell'assistente (2026-12-23): root repository, prerequisiti Git/Cargo, rifiuto di root errata, path traversal, file al posto di directory, symlink/reparse point, idempotenza e conservazione dei file esistenti. Integrazione separata con repository Git temporaneo reale: **70/70 directory create**, seconda esecuzione senza errori. Nessun test su Kubuntu, Windows o macOS reali. **DA TESTARE** su tutti gli host; gli script originali e la task VS Code restano invariati. `-path` non applicabile perché non esiste un file di configurazione da caricare.

- `scripts/build/linux-native-cargo.py` — conversione dell'helper Cargo Linux. `py_compile` completato e **11/11 test PASS** nel container Linux dell'assistente (2026-12-23): selezione directory log Debug/Release, override `CIAO_GUI_LOG_DIR`, streaming stdout/stderr, log cumulativo, errori di preparazione log e priorità dell'exit code Cargo. I test unitari simulano il processo Cargo; un controllo d'integrazione separato con eseguibile Cargo fittizio ha verificato streaming stdout/stderr, log e propagazione degli exit code 0 e 19. Nessuna invocazione del Cargo reale né verifica su Kubuntu. **DA TESTARE su Kubuntu**; il Bash resta operativo e il runner Python non è ancora collegato al nuovo helper.
- `scripts/run/linux-nativeOS-run.py` — conversione del selettore profilo Debug/Release. `py_compile` completato e **16/16 test PASS** nel container Linux dell'assistente (2026-12-23), inclusa un'integrazione con helper Cargo simulato che verifica directory, argomenti e propagazione dell'exit code. **DA TESTARE su Kubuntu**: nessun avvio Cargo reale né verifica sul workspace dell'utente. Il Bash originale resta il riferimento operativo; il Python delega ancora a `scripts/build/linux-native-cargo.sh`.
- Baseline precedente `scripts/setup/update-environment/tests/test_update_environment.py`: **24/24 test PASS su Kubuntu il 2026-12-23** (`Ran 24 tests` / `OK`, durata 0,963 s).
- Le prime due esecuzioni multi-target su Kubuntu il 2026-12-23 avevano restituito rispettivamente **25/28 PASS** e **25/29 PASS**. Dopo la correzione della forma singolare/plurale dei messaggi per target sconosciuti e della diagnostica dei target disabilitati, la riesecuzione della suite `scripts/setup/update-environment/tests/test_update_environment.py -v` ha restituito **29/29 PASS** (`Ran 29 tests` / `OK`).
- I tre test sulla configurazione reale invocano la CLI con `scripts/setup/update-environment/params.example.json` e verificano l'elenco completo dei moduli selezionati per Linux `desktop`, `web` e `android`; ogni scenario controlla inoltre che `common/apt` compaia una sola volta e che l'output dichiari la modalità di sola visualizzazione. La baseline 24/24 li aveva superati.
- CLI `update-environment.py` su Kubuntu, 2026-12-23: eseguita con `--platform linux --target desktop -path scripts/setup/update-environment/params.example.json`; exit code 0. Selezionati nell'ordine `common/apt`, `common/executables`, `common/components`, `common/vscode`, `desktop/apt`. L'output dichiara modalità di sola visualizzazione e nessuna installazione o modifica eseguita.
- CLI `update-environment.py` su Kubuntu, 2026-12-23: invocazione multi-target `--platform linux --target desktop web android -path scripts/setup/update-environment/params.example.json`; exit code 0. `common` è stato selezionato una sola volta, seguito dai moduli `desktop`, `web` e `android` nell'ordine richiesto. L'output dichiara modalità di sola visualizzazione e nessuna installazione o modifica eseguita.
- `update-environment` — attività parcheggiata su richiesta dell'utente il 2026-12-23 perché non è al PC. Il confronto statico funzionale Bash/Python Linux è completato e documentato; la parità non è raggiunta. Nessuna implementazione operativa o verifica runtime è stata avviata. Alla ripresa: definire il contratto diagnostico e le dipendenze Linux `common`, poi procedere con gli adapter Python.
- Confronto statico Bash/Python Linux, branch `da-sistemare` (2026-12-23): revisione di `scripts/setup/update-environment.sh`, `scripts/setup/update-environment/update-environment.py`, `params.example.json` e test. Esito: Python implementa soltanto parsing/validazione/selezione/visualizzazione; non esegue diagnostica, APT, Rust/Rustup, Trunk, Playwright, Marketplace VS Code, Android SDK/NDK/JDK o Gradle. Bash esegue invece precheck, correzioni mirate e postcheck per l'intero ambiente Linux, senza selezione target. Disallineamenti di modello e sequenza di conversione sono dettagliati nel README canonico di `update-environment`.
- `tools/common/test_config.py`: 13/13 test PASS su Kubuntu, confermati il 2026-12-22.
- `tools/common/test_interaction.py`: 11/11 test PASS su Kubuntu, confermati il 2026-12-22; suite delle primitive legacy.
- `tools/android/test_emulator_lifecycle.py`: **27/27 test PASS su Kubuntu il 2026-12-22** (`Ran 27 tests` / `OK`), dopo l'allineamento dei fixture di task nascosta e task visibile a `LIFECYCLE.APP_PACKAGE`. Il messaggio argparse sul rifiuto di `--serial` è previsto dal test CLI. La suite non avvia ADB o AVD e non sostituisce le prove runtime.
- Orchestratore Android Settings, modalità `installed_app`, su Kubuntu/AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`), 2026-12-22: PASS completo. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; test funzionale `test_android_settings.py` PASS; cleanup tramite gesto Recenti e swipe sulla scheda PASS; diagnostica finale `in_recents=false`, `foreground=false`, `process_running=false`; spegnimento AVD e verifica chiusura PASS. Report `build/android/test-reports/app-test-runner-20261222-215838.json`; durata 34,58 s; risultato orchestratore `SUCCESS`. La precedente prova con cleanup FAIL è superata da questa nuova evidenza.
- Le prove runtime Phone e Tablet di ciclo lifecycle completo PASS sono precedenti alla migrazione JSON e non certificano da sole la versione attuale.
- `tools/android/test_android_build.py`: 28/28 test PASS su Kubuntu il 2026-12-22 (`Ran 28 tests` / `OK`). Copertura unitaria di configurazione JSON, ABI, host/toolchain, preparazione build e linker; nessuna build reale è eseguita dalla suite.
- `tools/android/app-test-runner/test_app_test_runner.py`: 14/14 test PASS su Kubuntu il 2026-12-22 (`Ran 14 tests` / `OK`). Copertura di configurazione JSON, modalità, timeout e primitive dell'orchestratore; non avvia ADB/AVD e non sostituisce il runtime.
- `tools/android/app-test-runner/test_android_settings.py`: PASS nel runtime `installed_app` Android Settings su AVD Phone del 2026-12-22.
- AVD Phone `Medium_Phone_API_37.0`: ciclo lifecycle completo PASS (avvio, boot, app, chiusura app da Recenti, spegnimento), confermato il 2026-12-22.
- AVD Tablet `Small_Tablet`: runtime integrato `installed_app` Android Settings del 2026-12-22 PASS completo. Preflight ADB/AVD, avvio `com.android.settings`, test `test_android_settings.py`, cleanup tramite gesto Recenti e swipe sulla scheda, verifica finale `in_recents=false`, `foreground=false`, `process_running=false`, spegnimento AVD e verifica chiusura tutti PASS. Orchestratore `SUCCESS`, durata 41,52 s; report `build/android/test-reports/app-test-runner-20261222-221635.json`. La prova conferma a runtime la correzione delle coordinate per UI ruotata.
- `tools/android/android-build.py`: build Debug reale PASS su Kubuntu il 2026-12-22, con AVD Phone `Medium_Phone_API_37.0`, seriale `emulator-5554`, ABI `x86_64`, target Rust `x86_64-linux-android`, JDK 17.0.21.1, NDK 30.0.16248370 e Gradle 9.3.1. Cargo ha completato la compilazione e Gradle ha restituito `BUILD SUCCESSFUL`; APK generato in `build/android/artifacts/apk/app-debug.apk`.
- La suite aggiornata di `tools/android/test_android_build.py` è stata eseguita su Kubuntu il 2026-12-22: 28/28 PASS. La build reale documentata resta un'evidenza distinta.
- La pipeline coordinata Ciao-GUI su AVD Phone `Medium_Phone_API_37.0` è stata ripetuta il 2026-12-22 e ha restituito `APP_TEST_RUNNER_RESULT.result=SUCCESS`: preflight, build Cargo/Gradle Debug (ABI x86_64), installazione, avvio, smoke test, cleanup dell'app e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica finale app `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s. La suite lifecycle è stata rieseguita dopo la correzione del fixture e ha restituito 27/27 PASS.

## Decisioni e limiti

1. Inventario e impostazioni dei componenti risiedono nel JSON; `--platform` e uno o più valori `--target` selezionano il contesto dalla CLI; `common` viene incluso una sola volta prima dei target specificati.
2. `-path FILE` seleziona un JSON alternativo; in assenza del parametro si usa `params.json` accanto allo strumento.
3. `--silent` sopprime l'output ordinario e lascia visibili gli errori.
4. I flag `enabled` presenti sono booleani; gli elementi senza flag sono abilitati per default.
5. I target abilitati sono elaborati nell'ordine CLI; `common`, se presente e abilitato e se è richiesto almeno un altro target effettivamente abilitato, viene incluso una sola volta per primo. I target disabilitati sono saltati individualmente; se tutti i target richiesti sono disabilitati, `common` non viene selezionato.
6. La configurazione effettiva `params.json` non deve essere confusa con il modello versionabile `params.example.json`.
7. La conversione procede per strumenti; il vecchio launcher non viene rimosso prima che la sostituzione Python abbia coperto responsabilità e verifiche.
8. La struttura dedicata per codice, test, documentazione e configurazione va applicata durante la riorganizzazione progressiva, senza spostare file in blocco prima di aver aggiornato import, invocazioni e riferimenti.
9. Le variabili d'ambiente usate per individuare toolchain installate (per esempio `JAVA_HOME`) descrivono l'ambiente tecnico e non sostituiscono il JSON come fonte dei parametri operativi. La build Kubuntu è stata eseguita impostando temporaneamente `JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64`, perché la variabile preesistente puntava al JBR di Android Studio (Java 25).

## Prossimi passi

1. Confrontare la copertura degli strumenti Python con il launcher Bash, mantenendo quest'ultimo fino alla parità verificata.
2. Adattare e verificare lifecycle, builder e orchestratore su Windows, poi macOS/iOS.
3. Completare la struttura dedicata dei singoli strumenti e proseguire con le altre famiglie secondo la sequenza Linux, Windows, macOS/iOS.

**Ultimo aggiornamento:** 2026-12-23 — definite la procedura automatica di aggiornamento documentazione/trace per ogni conversione e la fase differita dell'orchestratore interattivo generale.

