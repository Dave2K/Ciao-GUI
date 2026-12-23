# Orchestratore build e test Android

## Scopo e stato

La pipeline Python coordina lifecycle Android, build, installazione, avvio, test funzionale e cleanup. È generica: non contiene verifiche funzionali specifiche di Ciao-GUI.

**Stato corrente:** implementati l'orchestratore, il test d'integrazione Android Settings, la modalità dedicata `ui_e2e` per la suite Slint MCP e la separazione dei file di configurazione. Il nuovo entry point `scripts/run/run-androidOS.py` delega all'orchestratore ed è coperto da 5 test isolati PASS nel container Linux dell'assistente; resta **DA TESTARE su Kubuntu**. La modalità `ui_e2e` resta **DA TESTARE su Kubuntu/AVD**. Fino alla verifica runtime e alla parità, il launcher Bash resta il riferimento operativo. Il runtime `installed_app` con Android Settings è stato verificato con esito PASS completo su AVD Phone e Tablet in Kubuntu, incluso cleanup e spegnimento degli emulatori. La prova Tablet conferma il calcolo del gesto Recenti con UI ruotata tramite bounds UIAutomator. La baseline storica della suite dell'orchestratore è PASS 14/14, precedente all'aggiunta di `ui_e2e`; la suite aggiornata (22 test previsti) è **NON ESEGUITA**. La suite del builder è PASS 28/28. La pipeline completa Ciao-GUI è stata verificata su AVD Phone con esito **PASS completo**, inclusi build, installazione, avvio, smoke test, cleanup e spegnimento dell'AVD. Il problema di classificazione delle task `mHiddenTasks` è stato corretto e la pipeline è stata ripetuta con successo. Il launcher Bash resta disponibile fino alla verifica di parità della pipeline Python.

## Componenti e responsabilità

| Componente | Responsabilità | Configurazione |
|---|---|---|
| `tools/android/emulator-lifecycle.py` | SDK/ADB, selezione e avvio AVD, boot, stato app, chiusura app e spegnimento AVD | `tools/android/params.json` |
| `tools/android/android-build.py` | ABI, toolchain, Cargo, JNI, Gradle e produzione APK | `tools/android/build/params.json` |
| `tools/android/app-test-runner/app-test-runner.py` | Coordinamento delle fasi, report e cleanup garantito | `tools/android/app-test-runner/params.json` |
| Test funzionali | Verifica del comportamento specifico dell'app; non gestiscono AVD, build o installazione | Ricevono `--serial` e il contesto tramite ambiente |

Ogni componente ha un proprio `params.example.json`. La separazione delle cartelle di configurazione è necessaria perché i tre strumenti hanno schemi diversi e non devono condividere lo stesso `params.json`.

### Lifecycle

Il lifecycle è riutilizzato dall'orchestratore tramite `-path`, con JSON temporanei specifici per preparazione, avvio e cleanup. Il seriale selezionato viene incluso nella diagnostica già prima dell'attesa del boot, così l'orchestratore può tentare il cleanup anche se il completamento del boot va in timeout.

Documentazione: [emulator-lifecycle.md](emulator-lifecycle.md).

### Builder

Il builder riceve un seriale ADB già pronto e non avvia né spegne AVD, non installa APK e non avvia app. Il suo JSON predefinito è separato in `tools/android/build/params.json`; il modello è `tools/android/build/params.example.json`. La build non scarica o aggiorna la toolchain: la preparazione resta responsabilità della task UPDATE.

La build Debug reale già eseguita su Kubuntu ha prodotto `build/android/artifacts/apk/app-debug.apk` con AVD Phone, ABI x86_64, JDK 17, NDK 30.0.16248370 e Gradle 9.3.1. Questa evidenza certifica la build del builder in quella configurazione, non l'orchestratore.

## Configurazione dell'orchestratore

Percorso modello generale: `tools/android/app-test-runner/params.example.json`. Per avviare Ciao-GUI dalla pipeline ordinaria usare `tools/android/app-test-runner/params.ciao-pipeline.example.json`; per UI E2E usare `tools/android/app-test-runner/params.ui-e2e.example.json`. Copiare il modello scelto in `params.json` nella stessa directory.

Avvio diretto dell'orchestratore dalla root della repository:

    python3 tools/android/app-test-runner/app-test-runner.py

Entry point del launcher Android Linux:

    python3 scripts/run/run-androidOS.py

Il launcher delega all'orchestratore e inoltra l'eventuale `-path FILE`.

Configurazione alternativa:

    python3 tools/android/app-test-runner/app-test-runner.py -path /percorso/params.json

L'unico argomento CLI ammesso è `-path FILE`. Tutti i parametri operativi sono obbligatori nel JSON. Non sono ammessi prompt, override CLI o parametri operativi da variabili d'ambiente. Le variabili d'ambiente tecniche possono essere usate per individuare SDK e ADB.

| Chiave | Tipo | Significato |
|---|---|---|
| `mode` | stringa | `pipeline`, `existing_apk`, `installed_app`, `lifecycle_only`, `ui_e2e` |
| `app_name`, `app_package` | stringhe | Nome e package Android |
| `avd_name` | stringa | AVD da avviare se non è indicato un seriale |
| `serial` | stringa/null | Dispositivo esplicito; null seleziona l'AVD per nome |
| `profile` | stringa | `Debug` o `Release` |
| `apk_path` | stringa/null | APK esistente, obbligatorio solo per `existing_apk` |
| `test_script` | stringa/null | Script funzionale relativo alla root; obbligatorio salvo `lifecycle_only` e `ui_e2e` (che usa la suite canonica) |
| `test_args` | array di stringhe | Argomenti specifici del test funzionale |
| `adb_timeout` | numero | Timeout dei comandi ADB |
| `boot_timeout` | numero | Timeout collegamento e avvio Android |
| `build_timeout` | numero | Timeout build Cargo/Gradle |
| `install_timeout` | numero | Timeout installazione APK |
| `app_timeout` | numero | Timeout avvio e verifica app |
| `test_timeout` | numero | Timeout test funzionale |
| `cleanup_timeout` | numero | Timeout cleanup |
| `wait_time` | numero | Attesa programmata dopo l'avvio |
| `keep_app_open` | booleano | Mantiene aperta l'app; richiede anche keep_emulator_open |
| `keep_emulator_open` | booleano | Non spegne l'AVD al cleanup |
| `dry_run`, `verbose` | booleani | Anteprima senza operazioni e diagnostica dettagliata |

Tutti i timeout devono essere positivi; `wait_time` può essere zero. Il seriale può essere null o una stringa non vuota. I tipi booleani sono rigorosi.

## Modalità operative

- **pipeline:** lifecycle, build APK, installazione, avvio, test funzionale e cleanup.
- **existing_apk:** lifecycle, installazione dell'APK indicato, avvio, test e cleanup.
- **installed_app:** usa un'app già installata, la avvia, esegue il test e applica il cleanup. È la modalità della prima prova d'integrazione con Android Settings.
- **lifecycle_only:** verifica preparazione e disponibilità del dispositivo senza avviare l'app o un test funzionale.
- **ui_e2e:** build Debug/Release con feature Slint `ui-testing`, installazione APK, avvio di `CiaoActivity` con extra `ciao_gui_ui_testing=true`, port forwarding ADB `tcp:8091`, esecuzione della suite canonica `scripts/test/test-suite.py --step android-ui-e2e`. Richiede package `com.dave2k.ciaogui`, `test_script=null`, `test_args=[]`, `keep_app_open=false` e `keep_emulator_open=true`. La suite chiude l'app tramite la voce UI **Esci** e gestisce i riavvii interni; l'orchestratore rimuove il port forwarding residuo e lascia acceso l'AVD.

Le fasi saltate vengono riportate esplicitamente come `SKIP`. La modalità `dry_run` mostra il piano e produce un report senza eseguire operazioni ADB. Il file `params.ui-e2e.example.json` imposta un timeout E2E di 900 secondi; copiarlo in `params.json` prima dell'esecuzione.

## Test funzionali

Gli script funzionali:
- ricevono il seriale selezionato tramite `--serial`;
- ricevono `ADB`, package, nome app, APK e profilo tramite variabili d'ambiente dedicate;
- verificano soltanto il comportamento applicativo di propria competenza;
- non avviano né spengono emulatori;
- non compilano né installano APK;
- restituiscono un codice di uscita affidabile.

Il primo test è `tools/android/app-test-runner/test_android_settings.py`: verifica che il package Android Settings sia installato e che la sua Activity sia in primo piano. Non modifica né reinstalla l'app di sistema.

Per la pipeline Ciao-GUI è disponibile `scripts/test/test-android-smoke.py`, che accetta `--serial` e usa il package ricevuto dall'orchestratore.

## Sequenza e cleanup

1. Carica e valida integralmente il JSON prima di avviare processi.
2. Invoca il lifecycle in modalità `none` per selezionare/avviare l'AVD e attenderne il boot.
3. Per `existing_apk`, verifica il file APK configurato.
4. Per `pipeline` e `ui_e2e`, invoca il builder con il seriale selezionato e il JSON specifico; solo `ui_e2e` abilita la feature `ui-testing`.
5. Installa l'APK quando previsto.
6. Per `ui_e2e`, avvia l'Activity con l'extra MCP e prepara il port forwarding; per le altre modalità usa il lifecycle per l'avvio standard.
7. Esegue lo script funzionale selezionato oppure la suite `android-ui-e2e`.
8. Nel blocco `finally`, le modalità standard invocano il lifecycle per chiudere l'app e gestire l'AVD. `ui_e2e` conserva invece l'AVD acceso, lascia alla suite la chiusura UI dell'app e rimuove il solo port forwarding MCP residuo.

Il cleanup viene tentato dopo ogni errore successivo alla selezione del seriale, inclusi errori di build, installazione, avvio e test. Se il boot va in timeout dopo che il seriale è stato rilevato, viene tentato ugualmente. Un errore di cleanup resta distinto dall'errore primario e non trasforma un test fallito in PASS. Se il dispositivo non è mai comparso su ADB, non esiste ancora un seriale su cui effettuare il cleanup.

## Report ed esiti

Il report JSON viene salvato in `build/android/test-reports/` e distingue:
- lifecycle/preparazione ADB e AVD;
- build;
- installazione;
- avvio app;
- test funzionale;
- cleanup;
- errore primario e errore cleanup;
- durata, host, seriale, modalità e profilo.

Codice di uscita 0 indica pipeline completata; 1 indica errore operativo o cleanup fallito. `DRY_RUN` è un esito distinto dalla pipeline reale. Per `ui_e2e`, il timeout della suite deve essere dimensionato sul tempo complessivo degli scenari (consigliati almeno 300 secondi).

## Test automatici e piano di verifica

Le suite non richiedono un AVD:

    python3 tools/android/test_emulator_lifecycle.py
    python3 tools/android/test_android_build.py
    python3 tools/android/app-test-runner/test_app_test_runner.py
    python3 scripts/run/tests/test_run_android_os.py

Le suite del lifecycle e dell'orchestratore verificano configurazione e primitive isolate; non sostituiscono le prove runtime.

Sequenza di verifica:
1. baseline precedente lifecycle 27/27, builder 28/28 e orchestratore 14/14 PASS su Kubuntu; la suite aggiornata dell'orchestratore dopo l'introduzione di `ui_e2e` (22 test) resta da eseguire;
2. pipeline completa Ciao-GUI ripetuta su AVD Phone con build Debug, installazione, avvio, smoke test e cleanup tutti PASS;
3. registrare separatamente eventuali prove su dispositivo fisico;
4. solo dopo la parità funzionale, aggiornare task e launcher per usare la pipeline Python al posto del launcher Bash.

**Esiti runtime 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0`:** modalità `installed_app`, seriale `emulator-5554`; preflight PASS, launch PASS, test `test_android_settings.py` PASS, cleanup PASS. La chiusura app ha riconosciuto la scheda Recenti e verificato `in_recents=false`, `foreground=false`, `process_running=false`; l'AVD è stato spento e la chiusura confermata. Report `build/android/test-reports/app-test-runner-20261222-215838.json`, durata 34,58 s, risultato `SUCCESS`.

**Esito runtime 22/12/2026 — Kubuntu, AVD Tablet `Small_Tablet`:** la precedente prova con cleanup FAIL (report `build/android/test-reports/app-test-runner-20261222-221322.json`) è stata superata dopo la correzione delle coordinate Recenti. Nella nuova esecuzione `installed_app`, preflight ADB/AVD, avvio `com.android.settings`, test `test_android_settings.py`, cleanup tramite riconoscimento scheda Recenti e swipe, diagnostica finale (`in_recents=false`, `foreground=false`, `process_running=false`), spegnimento AVD e verifica chiusura sono tutti PASS. Orchestratore `SUCCESS`, report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s.

**Stato test orchestratore:** baseline storica suite automatica 14/14 PASS su Kubuntu; la suite aggiornata dopo l'introduzione di `ui_e2e` è **DA ESEGUIRE**. Il launcher `run-androidOS.py` ha superato 5/5 test isolati nel container Linux dell'assistente; test Kubuntu **DA TESTARE**. La modalità `ui_e2e` è **DA TESTARE su Kubuntu/AVD**; suite builder 28/28 PASS; runtime `installed_app` Settings su Phone e Tablet PASS completo; pipeline Ciao-GUI PASS completo dopo la correzione del parser delle task `mHiddenTasks`.


**Pipeline Ciao-GUI 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0` (prima esecuzione):** preflight ADB/AVD, build Cargo/Gradle Debug (ABI x86_64, JDK 17.0.21.1, NDK 30.0.16248370, Gradle 9.3.1), installazione APK, avvio `CiaoActivity` e smoke test PASS. Il cleanup restituì FAIL perché il lifecycle classificò erroneamente una task presente in `mHiddenTasks` come scheda Recenti visibile. Report storico `build/android/test-reports/app-test-runner-20261222-222127.json`, durata 44,12 s. **Questa prova negativa è superata dalla ripetizione seguente.**

**Pipeline Ciao-GUI 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0` (ripetizione dopo la correzione):** preflight ADB/AVD, build Cargo/Gradle Debug, installazione APK, avvio `CiaoActivity`, smoke test, cleanup tramite Recenti e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica finale: `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La suite lifecycle aggiornata è stata rieseguita con esito 27/27 PASS.