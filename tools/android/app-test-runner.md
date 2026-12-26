# Orchestratore build e test Android

## Scopo e stato

La pipeline Python coordina lifecycle Android, build, installazione, avvio, test funzionale e cleanup. È generica: non contiene verifiche funzionali specifiche di Ciao-GUI.

**Stato corrente:** orchestratore, modalità `ui_e2e`, configurazioni separate e launcher Python implementati. Su Kubuntu il 26/12/2026 la suite App Test Runner ha superato **29/29 test**, la selezione AVD **11/11** e la suite lifecycle **33/33**. La policy ownership è verificata a runtime: il 24/12 sono passati 2/2 scenari (AVD preesistente mantenuto acceso; AVD avviato dal runner spento); il 26/12 è stato ripetuto con AVD inizialmente spento e il runner ha restituito `SUCCESS`, `avd_started_by_runner=true`, cleanup `PASS` e AVD spento. Il target Android aggregato del 26/12 è PASS 5/5; in quella esecuzione l'AVD era già acceso e la modalità `ui_e2e` lo ha lasciato acceso intenzionalmente.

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

Percorso modello generale: `tools/android/app-test-runner/params.example.json`. Per la pipeline ordinaria usare `tools/android/app-test-runner/params.ciao-pipeline.example.json`; per UI E2E usare `tools/android/app-test-runner/params.ui-e2e.example.json`. Il modello UI E2E può essere passato direttamente con `-path`, senza sovrascrivere il `params.json` locale.

Avvio diretto dell'orchestratore dalla root della repository:

    python3 tools/android/app-test-runner/app-test-runner.py

Entry point del launcher Android Linux:

    python3 scripts/run/run-androidOS.py

Il launcher delega all'orchestratore e inoltra l'eventuale `-path FILE`.

Configurazione alternativa:

    python3 tools/android/app-test-runner/app-test-runner.py -path /percorso/params.json

L'unico argomento CLI ammesso è `-path FILE`. I parametri operativi sono definiti nel JSON; `avd_name` è facoltativo e non impone un profilo. Durante un'esecuzione reale, prima di avviare il lifecycle l'orchestratore mostra l'elenco di `emulator -list-avds` e richiede la scelta dell'utente. Se l'elenco è vuoto, comunica che non esiste alcun AVD installato e interrompe l'esecuzione prima del lifecycle, della build e delle altre operazioni; non crea AVD, non installa immagini e non modifica l'SDK. Il menu viene eseguito nel processo principale, così la richiesta resta visibile anche quando il lifecycle è lanciato come processo figlio. Non sono ammessi override CLI o parametri operativi tramite variabili d'ambiente. Le variabili tecniche possono individuare SDK, ADB ed Emulator.

| Chiave | Tipo | Significato |
|---|---|---|
| `mode` | stringa | `pipeline`, `existing_apk`, `installed_app`, `lifecycle_only`, `ui_e2e` |
| `app_name`, `app_package` | stringhe | Nome e package Android |
| `avd_name` | stringa/null | Campo interno per il profilo scelto dal menu; nei JSON di esempio è null |
| `serial` | stringa/null | Serial ADB esplicito; null mostra la lista degli AVD installati e avvia quello scelto |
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
| `keep_app_open` | booleano | Mantiene aperta l'app al cleanup dove previsto; non controlla lo shutdown AVD |
| `keep_emulator_open` | booleano | Campo legacy; non determina la policy di spegnimento AVD |
| `dry_run`, `verbose` | booleani | Anteprima senza operazioni e diagnostica dettagliata |

Tutti i timeout devono essere positivi; `wait_time` può essere zero. Il seriale può essere null o una stringa non vuota. Se è specificato, deve appartenere a un AVD installato e già pronto su ADB; i dispositivi fisici non sono target ammessi dall'orchestratore di test. I tipi booleani sono rigorosi.

## Modalità operative

- **pipeline:** lifecycle, build APK, installazione, avvio, test funzionale e cleanup.
- **existing_apk:** lifecycle, installazione dell'APK indicato, avvio, test e cleanup.
- **installed_app:** usa un'app già installata, la avvia, esegue il test e applica il cleanup. È la modalità della prima prova d'integrazione con Android Settings.
- **lifecycle_only:** verifica preparazione e disponibilità del dispositivo senza avviare l'app o un test funzionale.
- **ui_e2e:** build Debug/Release con feature Slint `ui-testing`, installazione APK, avvio di `CiaoActivity` con extra `ciao_gui_ui_testing=true`, port forwarding ADB `tcp:8091`, esecuzione della suite canonica `scripts/test/test-suite.py --step android-ui-e2e`. Richiede package `com.dave2k.ciaogui`, `test_script=null`, `test_args=[]` e `keep_app_open=false`. `keep_emulator_open` è legacy e non determina lo shutdown: la modalità `ui_e2e` lascia sempre acceso l'AVD selezionato, sia che fosse già attivo sia che sia stato avviato dal runner. Questo vale anche dopo errori di build, installazione, avvio o test. La suite chiude l'app tramite la voce UI **Esci** e gestisce i riavvii interni; il cleanup arresta l'eventuale processo app residuo e rimuove il port forwarding MCP senza spegnere l'AVD.

Le fasi saltate vengono riportate esplicitamente come `SKIP`. La modalità `dry_run` mostra il piano e produce un report senza eseguire operazioni ADB. Il file `params.ui-e2e.example.json` imposta un timeout E2E di 900 secondi. Esecuzione diretta dalla root: `python3 tools/android/app-test-runner/app-test-runner.py -path tools/android/app-test-runner/params.ui-e2e.example.json`.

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
8. Nel blocco `finally`, le modalità standard invocano il lifecycle per chiudere l'app e gestire l'AVD. `ui_e2e` conserva sempre l'AVD acceso, anche se avviato dal runner e anche in caso di errore; arresta l'eventuale processo app residuo e rimuove il port forwarding MCP residuo.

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

Il test runner seleziona e avvia un profilo AVD dall'elenco installato. Gli step autonomi smoke, probe UI ed E2E selezionano invece un AVD già avviato e pronto tramite un menu. Un seriale esplicito deve corrispondere a uno degli AVD installati e collegati; i dispositivi fisici non vengono usati come fallback.

Le suite unitarie non richiedono un AVD:

    python3 tools/android/test_avd_selection.py
    python3 tools/android/test_emulator_lifecycle.py
    python3 tools/android/test_android_build.py
    python3 tools/android/app-test-runner/test_app_test_runner.py
    python3 scripts/run/tests/test_run_android_os.py

Le suite del lifecycle e dell'orchestratore verificano configurazione e primitive isolate; non sostituiscono le prove runtime.

Verifiche successive:
1. ripetere `python3 tools/android/test_emulator_lifecycle.py` per la suite unitaria lifecycle (la baseline corrente è 33/33 del 24/12);
2. eseguire la prova runtime con `mode=lifecycle_only` e il modello `params.lifecycle-only.example.json`, partendo da AVD spento: il report deve indicare `avd_started_by_runner=true`, cleanup PASS e AVD disconnesso;
3. non usare `mode=ui_e2e` per verificare lo shutdown: questa modalità lascia deliberatamente acceso l'AVD;
4. mantenere distinti i risultati runtime dalla copertura delle suite unitarie.

**Esiti runtime 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0`:** modalità `installed_app`, seriale `emulator-5554`; preflight PASS, launch PASS, test `test_android_settings.py` PASS, cleanup PASS. La chiusura app ha riconosciuto la scheda Recenti e verificato `in_recents=false`, `foreground=false`, `process_running=false`; l'AVD è stato spento e la chiusura confermata. Report `build/android/test-reports/app-test-runner-20261222-215838.json`, durata 34,58 s, risultato `SUCCESS`.

**Esito runtime 22/12/2026 — Kubuntu, AVD Tablet `Small_Tablet`:** la precedente prova con cleanup FAIL (report `build/android/test-reports/app-test-runner-20261222-221322.json`) è stata superata dopo la correzione delle coordinate Recenti. Nella nuova esecuzione `installed_app`, preflight ADB/AVD, avvio `com.android.settings`, test `test_android_settings.py`, cleanup tramite riconoscimento scheda Recenti e swipe, diagnostica finale (`in_recents=false`, `foreground=false`, `process_running=false`), spegnimento AVD e verifica chiusura sono tutti PASS. Orchestratore `SUCCESS`, report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s.

**Verifiche aggiornate — Kubuntu, 26/12/2026:** suite App Test Runner 29/29 PASS; selezione AVD 11/11 PASS; lifecycle 33/33 PASS. La prova runtime `lifecycle_only` con AVD inizialmente spento ha restituito `SUCCESS`, ownership `avd_started_by_runner=true`, cleanup PASS e AVD spento (report `app-test-runner-20261226-032345.json`).


**Pipeline Ciao-GUI 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0` (prima esecuzione):** preflight ADB/AVD, build Cargo/Gradle Debug (ABI x86_64, JDK 17.0.21.1, NDK 30.0.16248370, Gradle 9.3.1), installazione APK, avvio `CiaoActivity` e smoke test PASS. Il cleanup restituì FAIL perché il lifecycle classificò erroneamente una task presente in `mHiddenTasks` come scheda Recenti visibile. Report storico `build/android/test-reports/app-test-runner-20261222-222127.json`, durata 44,12 s. **Questa prova negativa è superata dalla ripetizione seguente.**

**Pipeline Ciao-GUI 22/12/2026 — Kubuntu, AVD Phone `Medium_Phone_API_37.0` (ripetizione dopo la correzione):** preflight ADB/AVD, build Cargo/Gradle Debug, installazione APK, avvio `CiaoActivity`, smoke test, cleanup tramite Recenti e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica finale: `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La suite lifecycle aggiornata è stata rieseguita con esito 27/27 PASS.

## Verifica runtime lifecycle senza build/app

Configurazione dedicata: `tools/android/app-test-runner/params.lifecycle-only.example.json`. Il modello seleziona `Medium_Phone_API_37.0`, imposta `mode=lifecycle_only`, non avvia l'app e non esegue build, installazione o test funzionali. Se l'AVD è spento all'ingresso, il runner lo avvia e lo spegne nel cleanup; se è già acceso, per la policy di ownership lo lascia acceso. Per provare lo shutdown occorre quindi far partire la procedura con l'AVD spento. La modalità `ui_e2e` è un'eccezione esplicita: lascia sempre acceso l'AVD, anche quando lo avvia il runner. Prima della prova, se il profilo è già acceso, arrestarlo in modo controllato con ADB (`adb -s <seriale> emu kill`); poi lanciare `python3 tools/android/app-test-runner/app-test-runner.py -path tools/android/app-test-runner/params.lifecycle-only.example.json`. Il risultato atteso è `avd_started_by_runner=true`, `phases.cleanup.status=PASS` e AVD non più presente tra i dispositivi ADB. Il controllo finale dello stato ADB va eseguito separatamente: `lifecycle_only` non include una verifica post-run esterna al runner.
