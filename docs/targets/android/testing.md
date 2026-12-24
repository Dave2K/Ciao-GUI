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

Le modalità applicazione sono definite dal parametro JSON app_mode: restart, start, keep, stop e none. Il parametro serial seleziona un dispositivo specifico; null seleziona l'AVD indicato da avd_name. `keep_emulator_open` è un campo legacy mantenuto per compatibilità e non controlla lo spegnimento; `dry_run` e `verbose` controllano rispettivamente anteprima e diagnostica.

Non sono ammessi parametri operativi CLI, prompt o override tramite variabili d'ambiente. ANDROID_HOME, ANDROID_SDK_ROOT, ADB ed EMULATOR restano informazioni tecniche per individuare SDK ed eseguibili.

## Test dello strumento Android lifecycle

La suite dello strumento generico è separata dai test funzionali dell'app Ciao-GUI e non richiede un AVD:

    python3 tools/android/test_emulator_lifecycle.py

La suite lifecycle include test della policy di ownership (AVD preesistente non spento, AVD avviato dallo script spento, shutdown differito e dispositivo fisico mai spento), oltre a configurazione e primitive isolate. Su Kubuntu 26.10, il 24/12/2026, la suite aggiornata ha superato **33/33 test**; la baseline precedente era 27/27.

**Esito 22/12/2026 — Kubuntu:** dopo la correzione dei fixture, la suite aggiornata è stata rieseguita: **27/27 PASS** (`Ran 27 tests` / `OK`). I fixture dei test task nascosta e task visibile usano `LIFECYCLE.APP_PACKAGE`, coerentemente con il `setUp` della classe. Il messaggio argparse `unrecognized arguments: --serial emulator-5554` è output atteso del test `test_only_path_cli_argument_is_accepted`, che verifica il rifiuto delle opzioni CLI diverse da `-path`; il test termina `ok`. La suite è isolata: non avvia ADB o AVD e non sostituisce le prove runtime.

Nel test `test_only_path_cli_argument_is_accepted` compare intenzionalmente anche il messaggio argparse `unrecognized arguments: --serial emulator-5554`: il test verifica il rifiuto delle opzioni CLI diverse da `-path` e termina comunque `ok`. Questo messaggio è quindi output atteso del test, non un fallimento della suite.

Non è disponibile un help CLI: i parametri e le modalità sono descritti in tools/android/emulator-lifecycle.md. L'unico argomento ammesso è -path FILE.

## Orchestrazione lifecycle, build e test

L'orchestratore Python coordina il ciclo completo:

    python3 tools/android/app-test-runner/app-test-runner.py

Il modello generale è `tools/android/app-test-runner/params.example.json`; per la pipeline Ciao-GUI usare `tools/android/app-test-runner/params.ciao-pipeline.example.json`, per UI E2E `tools/android/app-test-runner/params.ui-e2e.example.json`. Copiare il modello scelto in `tools/android/app-test-runner/params.json` e modificare i parametri. L'unico argomento CLI ammesso è `-path FILE`.

Le modalità sono:
- `installed_app`: avvia un'app già installata, esegue il test funzionale e applica il cleanup. La configurazione di esempio usa Android Settings come primo test d'integrazione.
- `pipeline`: esegue lifecycle, build Cargo/Gradle, installazione APK, avvio, test e cleanup.
- `existing_apk`: installa un APK esistente, avvia, testa e pulisce.
- `lifecycle_only`: verifica ADB/AVD senza avviare l'app.
- `ui_e2e`: build con feature `ui-testing`, arresto dell'eventuale istanza precedente, avvio pulito di CiaoActivity con MCP su AVD, port forwarding 8091 ed esecuzione della suite canonica `scripts/test/test-suite.py --step android-ui-e2e`. Richiede package Ciao-GUI, `test_script=null`, `test_args=[]` e `keep_app_open=false`. Il valore legacy `keep_emulator_open` non condiziona più la modalità. La suite e il cleanup arrestano l'app e rimuovono il port forwarding. L'AVD viene spento soltanto se avviato dal runner; se era già acceso prima dell'esecuzione resta acceso.

Il builder ha configurazione separata in `tools/android/build/params.json`; il lifecycle usa `tools/android/params.json`. Non copiare lo stesso JSON tra i tre strumenti: ogni `params.example.json` ha uno schema distinto.

Il test funzionale ordinario riceve il seriale con `--serial`; la modalità `ui_e2e` invoca invece lo step aggregato `android-ui-e2e` con `CIAO_GUI_ANDROID_SERIAL` e `ADB` nell'ambiente. In tutte le modalità il cleanup viene tentato anche dopo errori successivi alla selezione/avvio del dispositivo. L'orchestratore registra se l'AVD era già acceso o se lo ha avviato; soltanto nel secondo caso ne richiede lo spegnimento. Il cleanup dell'app resta indipendente dall'ownership dell'AVD. Per UI E2E vengono inoltre rimossi il port forwarding e l'eventuale processo app residuo. Il report separa lifecycle, build, installazione, avvio, test e cleanup in `build/android/test-reports/`. Il launcher Bash legacy applica la stessa policy ownership tramite il trap EXIT. Su Kubuntu 26.10, il 24/12/2026, `bash -n scripts/run/run-androidOS.sh` è PASS; la prova runtime ownership 2/2 documentata sotto riguarda il runner Python, non il launcher Bash.

Suite automatiche dell'orchestratore, del launcher e del riavvio UI E2E:

    python3 tools/android/app-test-runner/test_app_test_runner.py
    python3 scripts/run/tests/test_run_android_os.py
    python3 -m unittest discover -s scripts/test/tests -p 'test_native_ui_e2e.py' -v

La suite verifica configurazione e primitive isolate; non sostituisce la prova runtime su AVD.

## Verifica runtime della policy ownership AVD — 24/12/2026

Su Kubuntu 26.10, AVD `Medium_Phone_API_37.0`, l'utente ha eseguito due scenari consecutivi tramite `app-test-runner.py` in modalità `lifecycle_only` con `APP_MODE=none`:

- **AVD preesistente:** trovato già collegato (`emulator-5554`); runner `SUCCESS`, `avd_started_by_runner=false`; shutdown saltato e AVD verificato ancora acceso.
- **AVD inizialmente spento:** runner `SUCCESS`, `avd_started_by_runner=true`; AVD avviato dal runner e arrestato nel cleanup; disconnessione verificata.

**Esito runtime: 2/2 scenari PASS.** Commit del codice testato: `615b9db` (branch `da-sistemare`). Procedura: `app-test-runner.py`, modalità `lifecycle_only`, `APP_MODE=none`; evidenza: output di esecuzione Kubuntu riportato dall'utente. La verifica copre esclusivamente avvio/rilevamento, ownership e shutdown dell'AVD. La configurazione `lifecycle_only` con `APP_MODE=none` non esegue build, installazione APK, avvio app, smoke test o UI E2E. Non va quindi interpretata come verifica runtime della pipeline applicativa.

## Diagnostica warning SDK XML

La raccolta non distruttiva è disponibile in Python:

    python3 scripts/android/diagnose-sdk-xml-warning.py

Genera un report datato in `tmp/android-sdk-xml-warning/` senza modificare SDK, toolchain o configurazioni. Test isolati:

    python3 scripts/android/tests/test_diagnose_sdk_xml_warning.py

La conversione e la suite sono ancora da verificare su Kubuntu; il Bash `scripts/android/diagnose-sdk-xml-warning.sh` resta disponibile come fallback.

## Esiti documentati

- **22/12/2026 — suite Android Builder:** `python3 tools/android/test_android_build.py`, eseguita su Kubuntu: **PASS 28/28** (`Ran 28 tests` / `OK`). La suite copre ABI, validazione JSON, preparazione build, host e rilevamento toolchain; non esegue una build reale.
- **22/12/2026 — suite App Test Runner:** `python3 tools/android/app-test-runner/test_app_test_runner.py`, eseguita su Kubuntu: **PASS 14/14** (`Ran 14 tests` / `OK`). La suite copre configurazione, modalità e primitive dell'orchestratore; non avvia ADB/AVD e non sostituisce la prova runtime.

- **24/12/2026 — launcher Android Python:** `scripts/run/run-androidOS.py` delega ad `app-test-runner.py` e inoltra `-path`; su Kubuntu `py_compile` e `test_run_android_os.py` hanno restituito **5/5 PASS**. I test coprono costruzione comando, inoltro argomenti, rifiuto host non Linux, runner mancante, propagazione exit code ed errore di avvio. Il confronto statico Bash/Python è stato completato dall'assistente; la selezione interattiva Bash rispetto alla configurazione JSON Python è intenzionale e la raccolta Logcat diagnostica è inclusa nei 24 test unitari aggiornati. La pipeline applicativa completa era già PASS il 22/12; l'ownership aggiornata è stata verificata separatamente 2/2. Il tentativo UI E2E del 24/12 è stato bloccato prima della build dal JDK 25 selezionato al posto del JDK 17 richiesto. Launcher Bash ancora operativo.
- **24/12/2026 — orchestratore Android aggiornato:** `py_compile` di `app-test-runner.py` e `test_app_test_runner.py` PASS su Kubuntu; suite aggiornata **24/24 PASS**. Sono inclusi i test di validazione `ui_e2e`, selezione feature builder, avvio Activity MCP e cleanup idempotente del port forwarding. L'esito riguarda test automatici isolati: prima prova runtime `ui_e2e` su AVD del 24/12 BLOCKED per timeout MCP (report `build/android/test-reports/app-test-runner-20261224-195412.json`). La seconda prova runtime UI E2E è stata ancora BLOCKED. La diagnostica Logcat ha mostrato `Slint MCP server listening` seguito dalla chiusura della NativeActivity; la suite riavviava quindi l'Activity nello stesso processo Android e la nuova istanza falliva il bind con `Address already in use`. Il `force-stop` iniziale dell'orchestratore non copriva questi riavvii interni. È stato corretto `test-native-ui-e2e.py` per terminare il processo con `am force-stop` prima di ogni riavvio e anche nel cleanup finale, così il listener MCP non resta attivo dopo l'uscita UI. Sono stati aggiunti quattro test unitari, superati **4/4 PASS su Kubuntu il 24/12/2026**. La nuova prova runtime UI E2E resta da eseguire. La precedente baseline 14/14 non rappresenta la suite aggiornata.

- **24/12/2026 — nuovo tentativo runtime UI E2E su Kubuntu 26.10:** suite orchestratore **24/24 PASS**, inclusi i due test di raccolta Logcat. Il runner ha avviato l'AVD `Medium_Phone_API_37.0` (`emulator-5554`); la fase build è stata interrotta da `android-build.py` perché ha rilevato `java 25` e `javac 25` invece di JDK 17. Cleanup PASS: AVD avviato dal runner arrestato e port forwarding rimosso. Report `build/android/test-reports/app-test-runner-20261224-223307.json`. Nessuna build Cargo/Gradle, installazione APK, avvio app o esecuzione della suite UI E2E è avvenuta. Prossimo e unico test runtime necessario: ripetere UI E2E con `ANDROID_JAVA_HOME` impostato al JDK 17.
- **22/12/2026 — lifecycle automatico:** suite aggiornata **27/27 PASS** su Kubuntu dopo la correzione dei fixture; la copertura resta limitata a primitive isolate e non sostituisce il runtime su AVD.
- **22/12/2026 — prima prova runtime Android Settings su AVD Tablet `Small_Tablet`:** preflight, avvio app e test funzionale PASS; cleanup FAIL perché il gesto Recenti usava dimensioni fisiche non coerenti con la rotazione (`wm size=1920x1200`, `mRotation=3`, UI/task 1200x1920). Report storico `build/android/test-reports/app-test-runner-20261222-221322.json`, durata 14,01 s, risultato `FAIL`. Il difetto è stato corretto usando i bounds UIAutomator correnti. **Questa prova negativa è superata** dalla successiva esecuzione completa PASS descritta sotto.
- **22/12/2026 — runtime Android Settings dopo la correzione:** orchestratore `app-test-runner.py`, modalità `installed_app`, su Kubuntu e AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`): **PASS completo**. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; `test_android_settings.py` PASS (package installato e Activity in primo piano); cleanup PASS. Il lifecycle ha aperto Recenti tramite gesto, riconosciuto la scheda Impostazioni e l'ha rimossa con swipe. Diagnostica finale app: `in_recents=false`, `foreground=false`, `process_running=false`. Spegnimento AVD e verifica di chiusura PASS. Report: `build/android/test-reports/app-test-runner-20261222-215838.json`; durata 34,58 s; `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La precedente prova con cleanup FAIL è superata da questa verifica.
- **22/12/2026 — runtime Android Settings su AVD Tablet `Small_Tablet`, dopo la correzione delle coordinate ruotate:** orchestratore `app-test-runner.py`, modalità `installed_app`, seriale `emulator-5554`: **PASS completo**. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; `test_android_settings.py` PASS; cleanup PASS. Il gesto Recenti ha identificato la scheda Impostazioni e lo swipe l'ha rimossa. Diagnostica finale: `in_recents=false`, `foreground=false`, `process_running=false`; spegnimento AVD e verifica chiusura PASS. Report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. Questo runtime verifica la correzione su Tablet ruotato.
- **21/12/2026 — logging:** step `native-logging` superato su Kubuntu; build Android Debug x86_64 installata e avviata su AVD `Medium_Phone_API_37.0`. Logcat ha mostrato inizializzazione dell'app e della finestra principale. Non è un test UI E2E.
- **21/12/2026 — UI probe:** esito `BLOCKED`, nessun dispositivo ADB autorizzato; vedere [UI probe](ui-probe.md).
- **22/12/2026 — UI E2E Android:** build Debug e installazione APK riuscite su AVD `Medium_Phone_API_37.0` (x86_64); tutti gli scenari UI e la persistenza superati (`PASS=1`, `FAIL=0`, `BLOCKED=0`). Il flusso di test avvia l'istanza con MCP Slint e gestisce tutte le chiusure, inclusa quella iniziale, i riavvii interni e l'uscita finale, tramite la voce UI **Esci**. Il launcher non esegue un preflight sull'istanza preesistente: una build ordinaria non espone MCP, quindi il test non tenta di collegarsi a un'istanza precedente. I riavvii successivi sono gestiti dal runner E2E; il port forwarding viene rimosso al termine.

Preferire AVD; i dispositivi fisici non sono vietati ma non sostituiscono automaticamente il test prioritario su AVD. Gli scenari funzionali Native condivisi con Desktop (navigazione, Indovinello, To Do/CRUD e persistenza) sono il riferimento per allineare la copertura mobile; mantenere l'esecuzione Android distinta da Linux Desktop e pianificare analoghi adattamenti per iOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — comandi e stato Android estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-24 — su Kubuntu 26.10: compilazione Python PASS; suite lifecycle 33/33, orchestratore 24/24, launcher 5/5 e Native UI E2E 4/4 test unitari PASS (66 test complessivi); sintassi Bash PASS. Policy ownership AVD verificata a runtime in modalità `lifecycle_only`: 2/2 scenari PASS (AVD preesistente conservato; AVD avviato dal runner arrestato). Questa prova non include build/installazione/avvio app. Il tentativo UI E2E del 24/12 è stato bloccato prima della build per JDK 25 invece di JDK 17; cleanup AVD e port forwarding PASS. Confronto statico Bash/Python completato dall'assistente; diagnostica Logcat coperta dalla suite orchestratore 24/24. Baseline precedenti: builder 28/28, orchestratore 14/14 e lifecycle 27/27 PASS su Kubuntu; runtime Android Settings `installed_app` PASS completo su AVD Phone e Tablet; pipeline completa Ciao-GUI PASS su AVD Phone.


## Pipeline completa Ciao-GUI — 22/12/2026

Su Kubuntu, AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`), la pipeline `pipeline` ha restituito `APP_TEST_RUNNER_RESULT.result=SUCCESS`. Preflight ADB/AVD, build Cargo/Gradle Debug (ABI x86_64), installazione APK, avvio di `CiaoActivity`, smoke test, cleanup tramite Recenti e spegnimento/verifica chiusura AVD tutti PASS. La diagnostica finale dell'app conferma `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s. La suite lifecycle aggiornata è stata rieseguita dopo la correzione dei fixture e ha restituito 27/27 PASS.
