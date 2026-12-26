# Testing — Android

**Host:** Kubuntu/Linux. **Target:** Native Android. **Ambiente UI prioritario:** Android Virtual Device (AVD).

## Prerequisiti

La task 30 UPDATE su Kubuntu prepara e verifica la toolchain Android completa, inclusi Emulator, System Image per l'AVD, ADB, NDK, JDK, Gradle e target Rust. UPDATE non esegue i test UI: prepara gli strumenti necessari; gli step qui sotto verificano l'applicazione.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici invalidazione, rinnovo e retry token; nessuna chiamata Google reale |
| Google Authorization bridge | `python3 scripts/test/test-suite.py --step android-auth-bridge` | Test JVM di inoltro del gateway con proxy locale; nessun account o rete reali |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Il runner avvia automaticamente l'AVD configurato, compila, installa ed esegue il flusso UI Native Slint |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Avvio e sopravvivenza del processo installato; nel target aggregato riusa l'AVD avviato dall'E2E |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Diagnostica identificatori e controlli esposti; nel target aggregato riusa l'AVD avviato dall'E2E |
| Logging | `python3 scripts/test/test-suite.py --step native-logging` | Logger Native e sink Logcat |

Lo smoke test non sostituisce l'E2E; la probe è diagnostica, non certificazione funzionale.

## Gestione del ciclo di vita Android

Lo strumento generico multipiattaforma è documentato in tools/android/emulator-lifecycle.md. Gestisce AVD e dispositivi fisici tramite ADB. Le chiavi operative obbligatorie del lifecycle risiedono in tools/android/params.json; avd_name e avd_selection_confirmed sono facoltative. Il modello completo è tools/android/params.example.json. L'unico argomento CLI ammesso è -path FILE, facoltativo, per selezionare un JSON alternativo.

Esecuzione dalla root:

    python3 tools/android/emulator-lifecycle.py

Configurazione alternativa:

    python3 tools/android/emulator-lifecycle.py -path /percorso/params.json

Le modalità applicazione sono definite dal parametro JSON app_mode: restart, start, keep, stop e none. Il parametro serial seleziona un dispositivo specifico; null seleziona l'AVD indicato da avd_name. `keep_emulator_open` è un campo legacy mantenuto per compatibilità e non controlla lo spegnimento; `dry_run` e `verbose` controllano rispettivamente anteprima e diagnostica.

Non sono ammessi parametri operativi CLI, prompt o override tramite variabili d'ambiente. ANDROID_HOME, ANDROID_SDK_ROOT, ADB ed EMULATOR restano informazioni tecniche per individuare SDK ed eseguibili.

## Test dello strumento Android lifecycle

La suite dello strumento generico è separata dai test funzionali dell'app Ciao-GUI e non richiede un AVD:

    python3 tools/android/test_emulator_lifecycle.py

La suite lifecycle include test della policy di ownership (AVD preesistente non spento, AVD avviato dallo script spento, shutdown differito e dispositivo fisico mai spento), oltre a configurazione e primitive isolate. Su Kubuntu 26.10, il 26/12/2026, la suite ha superato **33/33 test**. Il messaggio argparse `unrecognized arguments: --serial emulator-5554` è output atteso del test `test_only_path_cli_argument_is_accepted`, che verifica il rifiuto delle opzioni CLI diverse da `-path`.

**Esito 22/12/2026 — Kubuntu:** dopo la correzione dei fixture, la suite aggiornata è stata rieseguita: **27/27 PASS** (`Ran 27 tests` / `OK`). I fixture dei test task nascosta e task visibile usano `LIFECYCLE.APP_PACKAGE`, coerentemente con il `setUp` della classe. Il messaggio argparse `unrecognized arguments: --serial emulator-5554` è output atteso del test `test_only_path_cli_argument_is_accepted`, che verifica il rifiuto delle opzioni CLI diverse da `-path`; il test termina `ok`. La suite è isolata: non avvia ADB o AVD e non sostituisce le prove runtime.

Nel test `test_only_path_cli_argument_is_accepted` compare intenzionalmente anche il messaggio argparse `unrecognized arguments: --serial emulator-5554`: il test verifica il rifiuto delle opzioni CLI diverse da `-path` e termina comunque `ok`. Questo messaggio è quindi output atteso del test, non un fallimento della suite.

Non è disponibile un help CLI: i parametri e le modalità sono descritti in tools/android/emulator-lifecycle.md. L'unico argomento ammesso è -path FILE.

## Orchestrazione lifecycle, build e test

L'orchestratore Python coordina il ciclo completo:

    python3 tools/android/app-test-runner/app-test-runner.py

Il modello generale è `tools/android/app-test-runner/params.example.json`; per la pipeline Ciao-GUI usare `tools/android/app-test-runner/params.ciao-pipeline.example.json`, per UI E2E `tools/android/app-test-runner/params.ui-e2e.example.json`, per la verifica lifecycle senza build/app `tools/android/app-test-runner/params.lifecycle-only.example.json`. È possibile passare direttamente il modello scelto con `-path FILE`, senza sovrascrivere il `params.json` locale. L'unico argomento CLI ammesso è `-path FILE`.

Le modalità sono:
- `installed_app`: avvia un'app già installata, esegue il test funzionale e applica il cleanup. La configurazione di esempio usa Android Settings come primo test d'integrazione.
- `pipeline`: esegue lifecycle, build Cargo/Gradle, installazione APK, avvio, test e cleanup.
- `existing_apk`: installa un APK esistente, avvia, testa e pulisce.
- `lifecycle_only`: verifica ADB/AVD senza avviare l'app.
- `ui_e2e`: build con feature `ui-testing`, arresto dell'eventuale istanza precedente, avvio pulito di CiaoActivity con MCP su AVD, port forwarding 8091 ed esecuzione della suite canonica `scripts/test/test-suite.py --step android-ui-e2e`. Richiede package Ciao-GUI, `test_script=null`, `test_args=[]` e `keep_app_open=false`. Il valore legacy `keep_emulator_open` non condiziona più la modalità. La suite e il cleanup arrestano l'app e rimuovono il port forwarding. **L'AVD resta sempre acceso**, anche se avviato dal runner e anche in caso di errore.

Il builder ha configurazione separata in `tools/android/build/params.json`; il lifecycle usa `tools/android/params.json`. Non copiare lo stesso JSON tra i tre strumenti: ogni `params.example.json` ha uno schema distinto.

Il target aggregato `--target android` esegue prima UI E2E: il runner seleziona il profilo `Medium_Phone_API_37.0` dalla configurazione, lo avvia se spento e compila/installa/esegue il test senza interventi manuali. Il seriale rilevato viene propagato agli step smoke e probe, che riutilizzano lo stesso AVD. L'AVD resta acceso al termine perché la modalità UI E2E lo mantiene intenzionalmente aperto. L'esecuzione di un singolo step `android-ui-e2e` usa lo stesso runner automatico. In tutte le modalità il cleanup viene tentato anche dopo errori successivi alla selezione/avvio del dispositivo. Nelle modalità ordinarie l'orchestratore spegne soltanto un AVD avviato da lui; la modalità UI E2E è l'eccezione e non lo spegne. Il cleanup dell'app resta indipendente dall'ownership dell'AVD. Per UI E2E vengono inoltre rimossi il port forwarding e l'eventuale processo app residuo. Il report separa lifecycle, build, installazione, avvio, test e cleanup in `build/android/test-reports/`. Il launcher Linux è Python e delega la policy ownership all'orchestratore. La prova runtime ownership 2/2 documentata sotto riguarda il runner Python.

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

Genera un report datato in `tmp/android-sdk-xml-warning/` senza modificare SDK, toolchain o configurazioni. La ricerca log legge al massimo 100 log di build Android e 20 file `daemon-*.out.log` nelle directory Gradle note, con un limite di 2 MiB per file. Non scandisce ricorsivamente tutti i file di `build/android/`, `~/.gradle/` o `~/.android/`.

Test isolati:

    python3 scripts/android/tests/test_diagnose_sdk_xml_warning.py

La suite è stata estesa per verificare il limite di lettura e la selezione mirata dei log daemon; l'esecuzione su Kubuntu e la raccolta report reale restano da verificare.

## Esiti documentati

- **22/12/2026 — suite Android Builder:** `python3 tools/android/test_android_build.py`, eseguita su Kubuntu: **PASS 28/28** (`Ran 28 tests` / `OK`). La suite copre ABI, validazione JSON, preparazione build, host e rilevamento toolchain; non esegue una build reale.
- **22/12/2026 — suite App Test Runner:** `python3 tools/android/app-test-runner/test_app_test_runner.py`, eseguita su Kubuntu: **PASS 14/14** (`Ran 14 tests` / `OK`). La suite copre configurazione, modalità e primitive dell'orchestratore; non avvia ADB/AVD e non sostituisce la prova runtime.

- **25/12/2026 — tentativo UI E2E su Kubuntu (superato dalla verifica del 26/12):** preflight lifecycle PASS e AVD `Medium_Phone_API_37.0` avviato. Build bloccata dal controllo preventivo del builder: rilevati Java/Javac 25, mentre la toolchain corrente richiede major 17; Gradle e la suite UI non sono stati eseguiti. Report `build/android/test-reports/app-test-runner-20261225-114446.json`.
- **24/12/2026 — launcher Android Python:** su Kubuntu `py_compile` e `test_run_android_os.py` **5/5 PASS**. Suite automatiche aggiornate: orchestratore 24/24, lifecycle 33/33, Native UI E2E 6/6; totale **68 test PASS**. Pipeline ordinaria runtime PASS con JDK 17 (report `app-test-runner-20261224-232533.json`). UI E2E dedicata runtime PASS con JDK 17 (report `app-test-runner-20261224-235005.json`).
- **24/12/2026 — orchestratore Android:** `py_compile` e suite aggiornata **24/24 PASS**. Copertura: validazione `ui_e2e`, feature builder, avvio Activity MCP, raccolta Logcat e cleanup idempotente del port forwarding. I test unitari Native UI E2E sono **6/6 PASS**, inclusi i due test di regressione per l'identificatore canonico `TodoPage::mobile-rows-list`. La successiva prova runtime su AVD ha superato tutti gli scenari funzionali e il cleanup.

- **24/12/2026 — primo runtime UI E2E dopo la correzione MCP:** JDK 17; build, installazione APK, avvio AVD e inizializzazione Slint/MCP riusciti. Il flusso ha raggiunto To Do e si è fermato perché quattro call site usavano l'identificatore errato `mobile-rows_list`, mentre Slint espone `TodoPage::mobile-rows-list`. Cleanup AVD e port forwarding PASS; Logcat raccolto. Correzione del test harness applicata centralizzando gli ID in `TODO_LIST_HINTS`; aggiunti due test di regressione. I due nuovi test e il runtime UI E2E dopo la correzione sono **DA ESEGUIRE**. Il fallimento non indica un errore di build o avvio dell'app.
- **24/12/2026 — runtime UI E2E Android dopo la correzione:** su Kubuntu 26.10, AVD `Medium_Phone_API_37.0`, JDK 17, build Cargo/Gradle Debug x86_64, installazione APK, avvio MCP e suite funzionale tutti PASS. Scenari verificati: Indovinello, navigazione e moduli, creazione gruppo/attività, completamento e riapertura, persistenza dopo riavvio, eliminazione attività e gruppo con persistenza, uscita UI. Suite `android-ui-e2e`: 2 PASS, 0 FAIL; test unitari inclusi 6/6 PASS. Cleanup PASS: port forwarding rimosso, app non attiva e AVD avviato dal runner spento. Orchestratore `SUCCESS`, durata 40,19 s; report `build/android/test-reports/app-test-runner-20261224-235005.json`.
- **24/12/2026 — pipeline ordinaria Ciao-GUI su Kubuntu 26.10:** JDK/Javac 17; AVD `Medium_Phone_API_37.0`, seriale `emulator-5554`, ABI x86_64. Build Cargo Android e Gradle 9.3.1 `BUILD SUCCESSFUL`; installazione APK PASS; `CiaoActivity` verificata in foreground e processo attivo; smoke test Android PASS; cleanup app e spegnimento AVD PASS. Runner `mode=pipeline`, `ui_testing=false`, test `scripts/test/test-android-smoke.py`; risultato `SUCCESS`, exit code 0, durata 51,06 s. Report `build/android/test-reports/app-test-runner-20261224-232533.json`. Questa evidenza non certifica la suite UI E2E.
- **22/12/2026 — lifecycle automatico:** suite aggiornata **27/27 PASS** su Kubuntu dopo la correzione dei fixture; la copertura resta limitata a primitive isolate e non sostituisce il runtime su AVD.
- **22/12/2026 — prima prova runtime Android Settings su AVD Tablet `Small_Tablet`:** preflight, avvio app e test funzionale PASS; cleanup FAIL perché il gesto Recenti usava dimensioni fisiche non coerenti con la rotazione (`wm size=1920x1200`, `mRotation=3`, UI/task 1200x1920). Report storico `build/android/test-reports/app-test-runner-20261222-221322.json`, durata 14,01 s, risultato `FAIL`. Il difetto è stato corretto usando i bounds UIAutomator correnti. **Questa prova negativa è superata** dalla successiva esecuzione completa PASS descritta sotto.
- **22/12/2026 — runtime Android Settings dopo la correzione:** orchestratore `app-test-runner.py`, modalità `installed_app`, su Kubuntu e AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`): **PASS completo**. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; `test_android_settings.py` PASS (package installato e Activity in primo piano); cleanup PASS. Il lifecycle ha aperto Recenti tramite gesto, riconosciuto la scheda Impostazioni e l'ha rimossa con swipe. Diagnostica finale app: `in_recents=false`, `foreground=false`, `process_running=false`. Spegnimento AVD e verifica di chiusura PASS. Report: `build/android/test-reports/app-test-runner-20261222-215838.json`; durata 34,58 s; `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La precedente prova con cleanup FAIL è superata da questa verifica.
- **22/12/2026 — runtime Android Settings su AVD Tablet `Small_Tablet`, dopo la correzione delle coordinate ruotate:** orchestratore `app-test-runner.py`, modalità `installed_app`, seriale `emulator-5554`: **PASS completo**. Preflight ADB/AVD PASS; avvio `com.android.settings` PASS; `test_android_settings.py` PASS; cleanup PASS. Il gesto Recenti ha identificato la scheda Impostazioni e lo swipe l'ha rimossa. Diagnostica finale: `in_recents=false`, `foreground=false`, `process_running=false`; spegnimento AVD e verifica chiusura PASS. Report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. Questo runtime verifica la correzione su Tablet ruotato.
- **21/12/2026 — logging:** step `native-logging` superato su Kubuntu; build Android Debug x86_64 installata e avviata su AVD `Medium_Phone_API_37.0`. Logcat ha mostrato inizializzazione dell'app e della finestra principale. Non è un test UI E2E.
- **21/12/2026 — UI probe:** esito `BLOCKED`, nessun dispositivo ADB autorizzato; vedere [UI probe](ui-probe.md).
- **22/12/2026 — UI E2E Android:** build Debug e installazione APK riuscite su AVD `Medium_Phone_API_37.0` (x86_64); tutti gli scenari UI e la persistenza superati (`PASS=1`, `FAIL=0`, `BLOCKED=0`). Il flusso di test avvia l'istanza con MCP Slint e gestisce tutte le chiusure, inclusa quella iniziale, i riavvii interni e l'uscita finale, tramite la voce UI **Esci**. Il launcher non esegue un preflight sull'istanza preesistente: una build ordinaria non espone MCP, quindi il test non tenta di collegarsi a un'istanza precedente. I riavvii successivi sono gestiti dal runner E2E; il port forwarding viene rimosso al termine.

I test Android previsti dalle suite usano esclusivamente AVD installati e pronti su ADB. Il lifecycle generico può ancora essere usato separatamente con un dispositivo fisico esplicitamente selezionato, ma un telefono USB non è un fallback dei test. Gli scenari funzionali Native condivisi con Desktop (navigazione, Indovinello, To Do/CRUD e persistenza) sono il riferimento per allineare la copertura mobile; mantenere l'esecuzione Android distinta da Linux Desktop e pianificare analoghi adattamenti per iOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — comandi e stato Android estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-26 — registrato il superamento del target Android aggregato e aggiornato lo stato dei test UI E2E, smoke e probe.


## Pipeline completa Ciao-GUI — 22/12/2026

Su Kubuntu, AVD Phone `Medium_Phone_API_37.0` (seriale `emulator-5554`), la pipeline `pipeline` ha restituito `APP_TEST_RUNNER_RESULT.result=SUCCESS`. Preflight ADB/AVD, build Cargo/Gradle Debug (ABI x86_64), installazione APK, avvio di `CiaoActivity`, smoke test, cleanup tramite Recenti e spegnimento/verifica chiusura AVD tutti PASS. La diagnostica finale dell'app conferma `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s. La suite lifecycle aggiornata è stata rieseguita dopo la correzione dei fixture e ha restituito 27/27 PASS.


## Target Android aggregato — 26/12/2026

Su Kubuntu, commit `f01343f70e50c00d44eaf470be0ceaad54c7c8f1`, `python3 scripts/test/test-suite.py --target android` ha restituito **PASS=5 FAIL=0 BLOCKED=0 SKIP=0**. `android-cloud-auth` e `android-auth-bridge` PASS; `android-ui-e2e` PASS con build Rust Android x86_64, Gradle `:app:assembleDebug`, installazione APK, avvio Activity/MCP e scenari funzionali Slint; `android-smoke` PASS; `android-ui-probe` PASS. L'AVD `Medium_Phone_API_37.0` era già attivo (`emulator-5554`) e non è stato avviato dal runner in questa esecuzione. Cleanup app e port forwarding PASS; AVD mantenuto acceso. La probe ha acquisito screenshot e gerarchia UI a 2 nodi: è diagnostica e non certifica l'interazione dei singoli controlli Slint. L'autostart da AVD spento non è stato verificato in questa esecuzione; la policy ownership dispone di una precedente prova runtime 2/2 del 24/12.


## Verifiche unitari aggiornate — 26/12/2026

Su Kubuntu sono stati eseguiti `python3 tools/android/test_avd_selection.py` (**11/11 PASS**), `python3 tools/android/app-test-runner/test_app_test_runner.py` (**29/29 PASS**) e `python3 scripts/android/tests/test_diagnose_sdk_xml_warning.py` (**13/13 PASS**). Questi test non avviano ADB o AVD. La suite `python3 tools/android/test_emulator_lifecycle.py` resta il controllo unitario separato da ripetere; la baseline documentata è 33/33 del 24/12. Per una verifica runtime dello shutdown usare il modello `tools/android/app-test-runner/params.lifecycle-only.example.json` con AVD spento all'ingresso: `ui_e2e` non è adatta a questo controllo perché mantiene sempre acceso l'AVD.
