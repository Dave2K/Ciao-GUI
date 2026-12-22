# Testing — Android

**Host:** Kubuntu/Linux. **Target:** Native Android. **Ambiente UI prioritario:** Android Virtual Device (AVD).

## Prerequisiti

La task 30 UPDATE su Kubuntu prepara e verifica la toolchain Android completa, inclusi Emulator, System Image per l'AVD, ADB, NDK, JDK, Gradle e target Rust. UPDATE non esegue i test UI: prepara gli strumenti necessari; gli step qui sotto verificano l'applicazione.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici invalidazione, rinnovo e retry token; nessuna chiamata Google reale |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Flusso UI Native Slint su AVD |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Avvio e sopravvivenza del processo installato |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Diagnostica identificatori e controlli esposti |
| Logging | `python3 scripts/test/test-suite.py --step native-logging` | Logger Native e sink Logcat |

Lo smoke test non sostituisce l'E2E; la probe è diagnostica, non certificazione funzionale.

## Gestione del ciclo di vita Android

Lo strumento generico multipiattaforma è documentato in tools/android/emulator-lifecycle.md. Gestisce AVD e dispositivi fisici tramite ADB. Tutti i parametri operativi sono obbligatori in tools/android/params.json; il modello completo è tools/android/params.example.json. L'unico argomento CLI ammesso è -path FILE, facoltativo, per selezionare un JSON alternativo.

Esecuzione dalla root:

    python3 tools/android/emulator-lifecycle.py

Configurazione alternativa:

    python3 tools/android/emulator-lifecycle.py -path /percorso/params.json

Le modalità applicazione sono definite dal parametro JSON app_mode: restart, start, keep, stop e none. Il parametro serial seleziona un dispositivo specifico; null seleziona l'AVD indicato da avd_name. keep_emulator_open, dry_run e verbose controllano rispettivamente spegnimento, anteprima e diagnostica.

Non sono ammessi parametri operativi CLI, prompt o override tramite variabili d'ambiente. ANDROID_HOME, ANDROID_SDK_ROOT, ADB ed EMULATOR restano informazioni tecniche per individuare SDK ed eseguibili.

## Test dello strumento Android lifecycle

La suite dello strumento generico è separata dai test funzionali dell'app Ciao-GUI e non richiede un AVD:

    python3 tools/android/test_emulator_lifecycle.py

La suite aggiornata contiene 27 test di configurazione e primitive isolate: caricamento e validazione JSON, chiavi mancanti/duplicate/sconosciute, tipi e limiti, rifiuto delle opzioni CLI legacy, rilevamento SDK, comandi ADB, timeout, dry-run, riconoscimento della scheda Pixel Launcher e apertura gestuale verificata di Recenti. Non avvia ADB o emulatori e non modifica dispositivi Android.

**Esito 22/12/2026 — Kubuntu: PASS 25/25.** Dopo il pull del commit `a3e4dd0`, l'utente ha eseguito la suite aggiornata: tutti i 25 test sono `ok` (`Ran 25 tests` / `OK`). La copertura include configurazione JSON, apertura gestuale di Recenti, conferma di `overview_panel`, riconoscimento delle schede Pixel Launcher tramite etichetta localizzata, mancata selezione di schede appartenenti ad altre app e calcolo delle coordinate del gesto in UI ruotata. La suite è isolata: non avvia ADB o AVD e non sostituisce le prove runtime. I 35 test simulati precedenti erano riferiti alla versione pre-migrazione e non certificano la versione attuale.

Nel test `test_only_path_cli_argument_is_accepted` compare intenzionalmente anche il messaggio argparse `unrecognized arguments: --serial emulator-5554`: il test verifica il rifiuto delle opzioni CLI diverse da `-path` e termina comunque `ok`. Questo messaggio è quindi output atteso del test, non un fallimento della suite.

Non è disponibile un help CLI: i parametri e le modalità sono descritti in tools/android/emulator-lifecycle.md. L'unico argomento ammesso è -path FILE.

## Orchestrazione lifecycle, build e test

L'orchestratore Python coordina il ciclo completo:

    python3 tools/android/app-test-runner/app-test-runner.py

Il modello di configurazione è `tools/android/app-test-runner/params.example.json`; copiare il modello in `tools/android/app-test-runner/params.json` e modificare i parametri. L'unico argomento CLI ammesso è `-path FILE`.

Le modalità sono:
- `installed_app`: avvia un'app già installata, esegue il test funzionale e applica il cleanup. La configurazione di esempio usa Android Settings come primo test d'integrazione.
- `pipeline`: esegue lifecycle, build Cargo/Gradle, installazione APK, avvio, test e cleanup.
- `existing_apk`: installa un APK esistente, avvia, testa e pulisce.
- `lifecycle_only`: verifica ADB/AVD senza avviare l'app.

Il builder ha configurazione separata in `tools/android/build/params.json`; il lifecycle usa `tools/android/params.json`. Non copiare lo stesso JSON tra i tre strumenti: ogni `params.example.json` ha uno schema distinto.

Il test funzionale riceve il seriale con `--serial`; il cleanup viene tentato dopo ogni errore successivo alla selezione del seriale. Il report separa lifecycle, build, installazione, avvio, test e cleanup in `build/android/test-reports/`.

Suite automatica dell'orchestratore:

    python3 tools/android/app-test-runner/test_app_test_runner.py

La suite verifica configurazione e primitive isolate; non sostituisce la prova runtime su AVD.

## Esiti documentati

- **22/12/2026 — suite Android Builder:** `python3 tools/android/test_android_build.py`, eseguita su Kubuntu: **PASS 28/28** (`Ran 28 tests` / `OK`). La suite copre ABI, validazione JSON, preparazione build, host e rilevamento toolchain; non esegue una build reale.
- **22/12/2026 — suite App Test Runner:** `python3 tools/android/app-test-runner/test_app_test_runner.py`, eseguita su Kubuntu: **PASS 14/14** (`Ran 14 tests` / `OK`). La suite copre configurazione, modalità e primitive dell'orchestratore; non avvia ADB/AVD e non sostituisce la prova runtime.

- **22/12/2026 — lifecycle automatico:** `tools/android/test_emulator_lifecycle.py` PASS 25/25 su Kubuntu dopo il pull del commit `a3e4dd0`; output `Ran 25 tests` / `OK`. La prova copre le primitive isolate, non l'interazione runtime con un AVD.
- **22/12/2026 — prima prova runtime Android Settings su AVD Tablet `Small_Tablet`:** preflight, avvio app e test funzionale PASS; cleanup FAIL perché il gesto Recenti usava dimensioni fisiche non coerenti con la rotazione (`wm size=1920x1200`, `mRotation=3`, UI/task 1200x1920). Report storico `build/android/test-reports/app-test-runner-20261222-221322.json`, durata 14,01 s, risultato `FAIL`. Il difetto è stato corretto usando i bounds UIAutomator correnti. **Questa prova negativa è superata** dalla successiva esecuzione completa PASS descritta sotto.
- **22/12/2026 — runtime Android Settings dopo la correzione:** orchestratore `app-test-runner.py`, modalità `installed_app`, su Kubuntu e AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`): **PASS completo**. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; `test_android_settings.py` PASS (package installato e Activity in primo piano); cleanup PASS. Il lifecycle ha aperto Recenti tramite gesto, riconosciuto la scheda Impostazioni e l'ha rimossa con swipe. Diagnostica finale app: `in_recents=false`, `foreground=false`, `process_running=false`. Spegnimento AVD e verifica di chiusura PASS. Report: `build/android/test-reports/app-test-runner-20261222-215838.json`; durata 34,58 s; `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La precedente prova con cleanup FAIL è superata da questa verifica.
- **22/12/2026 — runtime Android Settings su AVD Tablet `Small_Tablet`, dopo la correzione delle coordinate ruotate:** orchestratore `app-test-runner.py`, modalità `installed_app`, seriale `emulator-5554`: **PASS completo**. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; `test_android_settings.py` PASS; cleanup PASS. Il gesto Recenti ha identificato la scheda Impostazioni e lo swipe l'ha rimossa. Diagnostica finale: `in_recents=false`, `foreground=false`, `process_running=false`; spegnimento AVD e verifica chiusura PASS. Report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. Questo runtime verifica la correzione su Tablet ruotato.
- **21/12/2026 — logging:** step `native-logging` superato su Kubuntu; build Android Debug x86_64 installata e avviata su AVD `Medium_Phone_API_37.0`. Logcat ha mostrato inizializzazione dell'app e della finestra principale. Non è un test UI E2E.
- **21/12/2026 — UI probe:** esito `BLOCKED`, nessun dispositivo ADB autorizzato; vedere [UI probe](ui-probe.md).
- **22/12/2026 — UI E2E Android:** build Debug e installazione APK riuscite su AVD `Medium_Phone_API_37.0` (x86_64); tutti gli scenari UI e la persistenza superati (`PASS=1`, `FAIL=0`, `BLOCKED=0`). Il flusso di test avvia l'istanza con MCP Slint e gestisce tutte le chiusure, inclusa quella iniziale, i riavvii interni e l'uscita finale, tramite la voce UI **Esci**. Il launcher non esegue un preflight sull'istanza preesistente: una build ordinaria non espone MCP, quindi il test non tenta di collegarsi a un'istanza precedente. I riavvii successivi sono gestiti dal runner E2E; il port forwarding viene rimosso al termine.

Preferire AVD; i dispositivi fisici non sono vietati ma non sostituiscono automaticamente il test prioritario su AVD. Gli scenari funzionali Native condivisi con Desktop (navigazione, Indovinello, To Do/CRUD e persistenza) sono il riferimento per allineare la copertura mobile; mantenere l'esecuzione Android distinta da Linux Desktop e pianificare analoghi adattamenti per iOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — comandi e stato Android estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-22 — suite lifecycle baseline 25/25, builder 28/28 e orchestratore 14/14 PASS su Kubuntu; runtime Android Settings `installed_app` PASS completo su AVD Phone e Tablet. Pipeline Ciao-GUI eseguita: build, installazione, avvio e smoke test PASS; cleanup FAIL per task conservata in `mHiddenTasks`. Parser corretto; due test di regressione e pipeline da rieseguire.


## Pipeline completa Ciao-GUI — 22/12/2026

Su Kubuntu, AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`), la pipeline `pipeline` ha completato con PASS preflight ADB/AVD, build Cargo/Gradle Debug (ABI x86_64), installazione APK, avvio di `CiaoActivity` e smoke test (package installato, intent launcher inviato, processo attivo). Il cleanup ha eseguito lo swipe sulla scheda Recenti e terminato il processo (`foreground=false`, `process_running=false`, `pid=null`), ma la verifica ha restituito FAIL perché `dumpsys activity recents` riportava la task nella sola sezione `mHiddenTasks`. Questa voce non corrisponde a una scheda visibile nella schermata Recenti. Report `build/android/test-reports/app-test-runner-20261222-222127.json`, durata 44,12 s. Corretto il parser lifecycle per ignorare `mHiddenTasks` e aggiunti due test di regressione; la suite aggiornata e la pipeline completa devono ancora essere eseguite. Non dichiarare la pipeline PASS prima della ripetizione runtime.