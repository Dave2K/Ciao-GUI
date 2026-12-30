# Orchestratore build e test Android

## Scopo e stato

La pipeline Python coordina lifecycle Android, build, installazione, avvio, test funzionale e cleanup. **Non è un orchestratore completamente indipendente dal progetto:** le modalità generali riusano componenti configurabili, ma il builder e la modalità `ui_e2e` includono assunzioni specifiche Ciao-GUI (root/Cargo, package, Activity, porta MCP e suite E2E). Per un altro progetto occorre sostituire o separare questi adattatori; non basta cambiare il nome dell'app in `project.json`.

**Stato corrente:** selezione AVD per singola esecuzione, propagazione della scelta ai processi figli, ripristino dello stato iniziale AVD e arresto verificato del processo app sono integrati. PR #42 ha introdotto `--avd-name NOME` e rimosso le selezioni AVD/seriali predefiniti; PR #43 ha allineato il registro documentale. CI PR #42 (run 218), PR #43 (run 219) e push su `main` (run 220) PASS, 11/11 gruppi, 0 FAIL. La prova runtime della nuova selezione Phone/Tablet resta da eseguire su Linux.

## Componenti e responsabilità

| Componente | Responsabilità | Configurazione |
|---|---|---|
| `tools/android/avd_selection.py` | Elenco AVD installati, selezione automatica del singolo AVD, menu tra più alternative e mapping nome/seriale | Android SDK/ADB; nome e seriale per-esecuzione |
| `tools/android/app_process.py` | Arresto forzato e verifica PID di un package | Parametri ADB, seriale e package; attesa fino alla scomparsa del PID |
| `tools/android/emulator-lifecycle.py` | SDK/ADB, selezione/avvio AVD, boot, stato app, Recenti e policy shutdown | `project.json` → `execution.tools.android.lifecycle` |
| `tools/android/android-build.py` | ABI, toolchain, Cargo, JNI, Gradle e APK | `project.json` → `execution.tools.android.builder`; attualmente legato alla root e al build layout Ciao-GUI |
| `tools/android/app-test-runner/app-test-runner.py` | Coordinamento fasi, report e cleanup | `project.json` → `execution.tools.android.app_test_runner.profiles`; alcune modalità restano Ciao-GUI-specifiche |
| Test funzionali | Verifica del comportamento specifico dell'app; non gestiscono AVD, build o installazione | Ricevono `--serial` e il contesto tramite ambiente |

Le sezioni lifecycle, builder e runner sono distinte nello stesso `project.json`; i parametri del singolo AVD non sono una preferenza persistente. I precedenti JSON `params.example.json` Android sono stati rimossi. Le primitive `avd_selection.py` e `app_process.py` sono indipendenti da package e nomi Ciao-GUI; lifecycle è configurabile ma conserva fallback dell'istanza; builder e modalità `ui_e2e` non sono ancora generici rispetto a un progetto arbitrario.

### Lifecycle

Il lifecycle è riutilizzato dall'orchestratore tramite `-c`, con file temporanei `project-test.json` completi e una sezione lifecycle sostituita per preparazione, avvio e cleanup. I file temporanei contengono soltanto parametri persistenti; `--avd-name` viene passato al preflight e `--serial` alle fasi successive. Il seriale selezionato viene incluso nella diagnostica già prima dell'attesa del boot, così l'orchestratore può tentare il cleanup anche se il boot non si completa.

Documentazione: [emulator-lifecycle.md](emulator-lifecycle.md).

### Builder

Il builder riceve il seriale ADB esclusivamente tramite `--serial`, per la singola esecuzione. L'orchestratore mantiene il seriale nello stato runtime e lo passa alla CLI; il file temporaneo `-c FILE` contiene soltanto la configurazione persistente del builder. Il seriale non compare in `project.json` né nei JSON temporanei. Il builder non avvia né spegne AVD, non installa APK e non avvia app. La build non scarica o aggiorna la toolchain: la preparazione resta responsabilità della task UPDATE.

La build Debug reale già eseguita su Linux ha prodotto `build/android/artifacts/apk/app-debug.apk` con AVD Phone, ABI x86_64, JDK 17, NDK 30.0.16248370 e Gradle 9.3.1. Questa evidenza certifica la build del builder in quella configurazione, non l'orchestratore.

## Configurazione dell'orchestratore

I profili sono mantenuti in `project.json` → `execution.tools.android.app_test_runner.profiles`: `default`, `pipeline`, `run_debug`, `run_release`, `lifecycle_only`, `ui_e2e`, `android_smoke`, `android_ui_probe`, `android_suite_prepare` e `android_suite_settings`. Il profilo `run_debug` esegue build Debug, installazione e avvio senza test funzionali, lasciando app e AVD aperti; `run_release` ripete lo stesso flusso con build Release. Gli ultimi due profili sono riservati alla suite coordinata `python3 scripts/test/test-suite.py --target android-tools`: il primo avvia/riusa l'AVD senza spegnerlo; il secondo esegue il test d'integrazione Android Settings lasciando la gestione dello stato AVD al coordinatore. Selezionare il profilo con `--scenario ID`.

Avvio diretto dell'orchestratore dalla root della repository:

    python3 tools/android/app-test-runner/app-test-runner.py --scenario run_debug

Il profilo `run_debug` compila l'APK Debug; `run_release` compila l'APK Release. Entrambi installano e avviano Ciao-GUI senza eseguire test funzionali, lasciando app ed AVD aperti.

Entry point del launcher Android Linux:

    python3 scripts/run/run-androidOS.py

Il launcher delega all'orchestratore e inoltra gli argomenti CLI supportati, inclusi `-c FILE`, `--scenario ID` e `--avd-name NOME`.

Esempi di esecuzione:

```bash
# Selezione interattiva dell'AVD:
python3 tools/android/app-test-runner/app-test-runner.py --scenario pipeline

# Selezione esplicita, utile anche in automazione o senza terminale interattivo:
python3 tools/android/app-test-runner/app-test-runner.py --scenario pipeline --avd-name "Nome_AVD"

# Scenario UI E2E:
python3 tools/android/app-test-runner/app-test-runner.py --scenario ui_e2e
```

La CLI accetta `-c FILE` per un progetto alternativo, `--scenario ID` per selezionare un profilo e `--avd-name NOME` per indicare il dispositivo di questa singola esecuzione. Il file selezionato con `-c FILE` viene inoltrato anche alla suite UI E2E avviata internamente e da questa allo script `test-native-ui-e2e.py`: porta MCP, package e Activity sono letti dallo stesso documento. Il profilo `ui_e2e` dichiara `app_package` e `app_activity`; la porta resta in `execution.tools.native_ui_e2e.port`. Se `--avd-name` è omesso, l'orchestratore riusa automaticamente l'unico AVD già pronto; se ne trova più di uno mostra nel terminale la scelta tra quelli attivi. Se non ne trova nessuno già avviato, seleziona automaticamente l'unico profilo installato oppure chiede quale avviare quando i profili installati sono più di uno. Il nome viene passato al lifecycle tramite `--avd-name` e non viene mai scritto nel `project.json` o in configurazioni persistenti. Il seriale ADB viene acquisito dal lifecycle e passato ai componenti successivi tramite argomenti CLI o configurazioni temporanee dedicate al singolo tool. Se l'elenco è vuoto, l'esecuzione si interrompe prima del lifecycle, della build e delle altre operazioni; non crea AVD, non installa immagini e non modifica l'SDK. Se lo script è eseguito senza un terminale interattivo, l'omissione di `--avd-name` è valida quando la selezione è automatica (un solo AVD attivo oppure un solo profilo installato). Se sono disponibili più alternative, l'automazione deve specificare `--avd-name`. Le variabili tecniche possono individuare SDK, ADB ed Emulator.

| Chiave | Tipo | Significato |
|---|---|---|
| `mode` | stringa | `run`, `pipeline`, `existing_apk`, `installed_app`, `lifecycle_only`, `ui_e2e` |
| `app_name`, `app_package` | stringhe | Nome e package Android |
| `app_activity` | stringa | Componente Activity avviato dalla modalità `ui_e2e`, relativo al package (per esempio `.CiaoActivity`) |
| `--avd-name` | argomento CLI facoltativo | Nome AVD per questa esecuzione; se omesso applica la selezione automatica dell'unico AVD attivo/installato o il menu quando ci sono più alternative. Non viene scritto nel file di progetto |
| `--serial` | argomento CLI interno | Serial ADB assegnato dal lifecycle e passato alle fasi figlie; resta nello stato runtime e nei report |
| `profile` | stringa | `Debug` o `Release` |
| `apk_path` | stringa/null | APK esistente, obbligatorio solo per `existing_apk` |
| `test_script` | stringa/null | Script funzionale relativo alla root; obbligatorio per `pipeline`, `existing_apk` e `installed_app`; deve essere null per `run`, `lifecycle_only` e `ui_e2e` (che usa la suite canonica) |
| `test_args` | array di stringhe | Argomenti specifici del test funzionale; deve essere vuoto per `run` e `ui_e2e` |
| `keep_app_open` | booleano | Mantiene aperta l'app al cleanup dove previsto; non controlla lo shutdown AVD |
| `emulator_policy` | stringa | `keep_open` mantiene acceso l'AVD; `close_after` lo spegne anche se era già acceso; `restore_initial` (runner) ripristina lo stato iniziale in base a `avd_started_by_runner` |
| `dry_run`, `verbose` | booleani | Anteprima senza operazioni e diagnostica dettagliata |

Il flag `--verbose` viene propagato come argomento CLI ai processi figli che lo supportano: lifecycle (preflight, avvio e cleanup), builder, suite UI E2E e script funzionale del profilo. La configurazione temporanea mantiene anche il valore `verbose`, così CLI e JSON restano coerenti. I test funzionali configurati devono accettare `--verbose`; il runner evita di aggiungere il flag una seconda volta se è già presente in `test_args`.

I comandi e le attese del runner non hanno limiti temporali automatici. Ogni comando controlla l'exit code; quando è disponibile una postcondizione, il runner verifica anche lo stato risultante: package installato tramite `pm path`, Activity in primo piano tramite `dumpsys`, scomparsa del PID dopo `force-stop` e presenza/rimozione del port forwarding tramite `adb forward --list`. Le attese di boot, Activity, PID e shutdown proseguono fino alla conferma; `Ctrl+C` consente l'interruzione manuale e attiva il cleanup previsto. Nello scenario `run_debug` il cleanup non avvia una vecchia istanza dell'app. I profili non contengono identificativi di dispositivi: il runner acquisisce una sola scelta AVD per run tramite `--avd-name`, la converte nel seriale ADB effettivo e lo propaga ai componenti figli; i dispositivi fisici non sono target ammessi dall'orchestratore di test. I tipi booleani sono rigorosi.

## Modalità operative

- **run_debug:** build APK Ciao-GUI Debug, installazione e avvio standard senza test funzionali o smoke test. Richiede `test_script=null`, `test_args=[]`, `keep_app_open=true` ed `emulator_policy=keep_open`; è la modalità della task VS Code `05 RUN - Android Debug (Linux)`. La task `06 RUN - Android Release (Linux)` usa `run_release` per lo stesso flusso con build Release.
- **pipeline:** lifecycle, build APK, installazione, avvio, test funzionale e cleanup.
- **existing_apk:** lifecycle, installazione dell'APK indicato, avvio, test e cleanup.
- **installed_app:** usa un'app già installata, la avvia, esegue il test e applica il cleanup. È la modalità della prima prova d'integrazione con Android Settings.
- **lifecycle_only:** verifica preparazione e disponibilità del dispositivo senza avviare l'app o un test funzionale.
- **ui_e2e:** build Debug/Release con feature Slint `ui-testing`, installazione APK, avvio dell'Activity dichiarata da `app_activity` con extra `ciao_gui_ui_testing=true`, port forwarding ADB sulla porta `execution.tools.native_ui_e2e.port`, esecuzione della suite canonica `scripts/test/test-suite.py --step android-ui-e2e`. Richiede `app_package` e `app_activity` non vuoti, `test_script=null`, `test_args=[]` e `keep_app_open=false`. La modalità `ui_e2e` usa `emulator_policy: restore_initial`: se eseguita autonomamente, il runner applica `close_after` quando ha avviato l'AVD e `keep_open` quando lo ha trovato già attivo. Se è invocata dal target aggregato, mantiene temporaneamente l'AVD acceso per consentire i successivi smoke e probe; il coordinatore esegue il ripristino dello stato iniziale al termine dell'intero target. Il cleanup viene gestito anche dopo errori di build, installazione, avvio o test. La suite chiude l'app tramite la voce UI **Esci** e gestisce i riavvii interni; il cleanup rimuove la scheda Recenti quando presente, esegue sempre `am force-stop` e verifica `in_recents=false` e `process_running=false`; il report include la fase `prelaunch_cleanup` con PID precedente e conferma di terminazione. Rimuove inoltre il port forwarding MCP; la gestione dell'AVD è affidata alla policy `emulator_policy`.

Le fasi saltate vengono riportate esplicitamente come `SKIP`. La modalità `dry_run` mostra il piano e produce un report senza eseguire operazioni ADB. Il profilo `ui_e2e` non impone un limite temporale alla build, al test E2E o al cleanup. Esecuzione diretta dalla root: `python3 tools/android/app-test-runner/app-test-runner.py --scenario ui_e2e`.

## Test funzionali

Gli script `test-android-smoke.py` e `test-android-ui-probe.py` sono eseguibili anche singolarmente: senza seriale ricevuto da un orchestratore delegano rispettivamente ai profili `android_smoke` e `android_ui_probe`. Entrambi usano `emulator_policy: restore_initial`, quindi conservano un AVD già attivo e spengono quello avviato dal runner. `test-native-ui-e2e.py --target android` delega invece al target `android-ui-e2e`, che usa il profilo `ui_e2e`. Se ricevono il seriale dal target aggregato, gli script eseguono soltanto il test e non effettuano una seconda selezione.

Gli script funzionali:
- ricevono il seriale selezionato tramite `--serial`;
- ricevono `ADB`, package, nome app, APK e profilo tramite variabili d'ambiente dedicate;
- verificano soltanto il comportamento applicativo di propria competenza;
- non avviano né spengono emulatori;
- non compilano né installano APK;
- restituiscono un codice di uscita affidabile.

Il primo test è `tools/android/app-test-runner/test_android_settings.py`: verifica che il package Android Settings sia installato e che la sua Activity sia in primo piano. Non modifica né reinstalla l'app di sistema.

Per la pipeline Ciao-GUI è disponibile `scripts/test/test-android-smoke.py`, che accetta `--serial` e usa il package ricevuto dall'orchestratore. Questo test e la suite E2E sono adattatori del progetto, non componenti generici da riutilizzare senza sostituzione.

## Sequenza e cleanup

1. Carica e valida integralmente il JSON prima di avviare processi.
2. Invoca il lifecycle in modalità `none` per selezionare/avviare l'AVD e attenderne il boot.
3. Per `existing_apk`, verifica il file APK configurato.
4. Per `pipeline`, `run_debug` e `ui_e2e`, invoca il builder con il seriale selezionato e il JSON specifico; solo `ui_e2e` abilita la feature `ui-testing`.
5. Installa l'APK quando previsto.
6. Per `ui_e2e`, prima esegue `am force-stop` sul package e interroga `pidof` fino a confermare che il processo precedente sia terminato; solo dopo avvia l'Activity con l'extra MCP e prepara il port forwarding. Se il processo resta attivo o la verifica ADB fallisce, l'Activity non viene avviata e la fase fallisce. Per le altre modalità usa il lifecycle per l'avvio standard.
7. Esegue lo script funzionale selezionato oppure la suite `android-ui-e2e`; `run_debug` salta esplicitamente questa fase.
8. Nel blocco `finally`, il runner invoca il lifecycle per chiudere l'app secondo `keep_app_open` e applicare la policy AVD effettiva. Per `run_debug`, il cleanup mantiene l'app in esecuzione e non spegne l'AVD; se build, installazione o avvio falliscono, non tenta di rilanciare un'eventuale versione precedente dell'app. Per `app_mode=stop`, il lifecycle rimuove la scheda Recenti quando presente, esegue sempre `am force-stop` e verifica l'assenza del processo. Anche smoke e probe arrestano e verificano il processo prima di avviare l'app; smoke lo arresta anche dopo il controllo. Il coordinatore aggregato esegue un ultimo cleanup dopo tutti gli step, così il target non lascia Ciao-GUI in esecuzione. Per `restore_initial`, in esecuzione autonoma traduce `avd_started_by_runner=true` in `close_after` e `false` in `keep_open`; nel target aggregato mantiene l'AVD acceso e delega il ripristino al coordinatore dopo smoke e probe. Il report registra policy configurata, policy applicata e ownership rilevata. Per `ui_e2e` viene inoltre rimosso il port forwarding MCP residuo.

Il cleanup viene tentato dopo ogni errore successivo alla selezione del seriale, inclusi errori di build, installazione, avvio e test. Le fasi attendono il completamento dei comandi e la conferma delle condizioni operative senza un limite temporale applicativo. `Ctrl+C` interrompe manualmente il processo attivo; il runner registra l'interruzione e tenta il cleanup. Un errore di cleanup resta distinto dall'errore primario e non trasforma un test fallito in PASS. Se il dispositivo non è mai comparso su ADB, non esiste ancora un seriale su cui effettuare il cleanup.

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

Codice di uscita 0 indica pipeline completata; 1 indica errore operativo o cleanup fallito. `DRY_RUN` è un esito distinto dalla pipeline reale. Le soglie `timeout-minutes` della CI sono guardrail del job GitHub Actions e non vengono trasferite all'orchestratore.

## Test automatici e piano di verifica

Il runner seleziona un solo AVD per esecuzione. Senza `--avd-name NOME`, riusa l'unico AVD già avviato; se gli AVD attivi sono più di uno mostra la scelta nel terminale. Se nessuno è attivo, seleziona automaticamente l'unico profilo installato oppure mostra il menu tra più profili installati. Il lifecycle avvia l'AVD scelto e il runner registra se lo ha avviato: a fine esecuzione chiude soltanto l'AVD di propria creazione e lascia acceso quello preesistente. La scelta viene passata temporaneamente a lifecycle, builder e test figli e non viene salvata in `project.json`. Gli script smoke, UI probe e Native UI E2E, se avviati direttamente senza seriale fornito da un coordinatore, delegano all'orchestratore: i profili `android_smoke` e `android_ui_probe` gestiscono la selezione e il ripristino dello stato iniziale; la UI E2E passa dal target aggregato. Nei target aggregati la selezione viene eseguita una sola volta e il seriale viene propagato agli step figli.

Le suite unitarie non richiedono un AVD:

    python3 tools/android/test_avd_selection.py
    python3 tools/android/test_emulator_lifecycle.py
    python3 tools/android/test_android_build.py
    python3 tools/android/app-test-runner/test_app_test_runner.py
    python3 scripts/run/tests/test_run_android_os.py

Le suite del lifecycle e dell'orchestratore verificano configurazione e primitive isolate; non sostituiscono le prove runtime.

Le prove runtime registrate il 26/12/2026 si riferiscono alla precedente policy di ownership. Il target aggregato del 27/12 ha restituito PASS=7 ma ha evidenziato la policy errata `keep_open` del profilo `ui_e2e`; la PR #36 introduce `restore_initial`. Restano da verificare a runtime entrambi gli stati iniziali dell'AVD.

**Esiti runtime 22/12/2026 — Linux, AVD Phone `Medium_Phone_API_37.0`:** modalità `installed_app`, seriale `emulator-5554`; preflight PASS, launch PASS, test `test_android_settings.py` PASS, cleanup PASS. La chiusura app ha riconosciuto la scheda Recenti e verificato `in_recents=false`, `foreground=false`, `process_running=false`; l'AVD è stato spento e la chiusura confermata. Report `build/android/test-reports/app-test-runner-20261222-215838.json`, durata 34,58 s, risultato `SUCCESS`.

**Esito runtime 22/12/2026 — Linux, AVD Tablet `Small_Tablet`:** la precedente prova con cleanup FAIL (report `build/android/test-reports/app-test-runner-20261222-221322.json`) è stata superata dopo la correzione delle coordinate Recenti. Nella nuova esecuzione `installed_app`, preflight ADB/AVD, avvio `com.android.settings`, test `test_android_settings.py`, cleanup tramite riconoscimento scheda Recenti e swipe, diagnostica finale (`in_recents=false`, `foreground=false`, `process_running=false`), spegnimento AVD e verifica chiusura sono tutti PASS. Orchestratore `SUCCESS`, report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s.

**Verifiche aggiornate — Linux, 26/12/2026:** suite App Test Runner 29/29 PASS; selezione AVD 11/11 PASS; lifecycle 33/33 PASS. La prova runtime `lifecycle_only` con AVD inizialmente spento ha restituito `SUCCESS`, ownership `avd_started_by_runner=true`, cleanup PASS e AVD spento (report `app-test-runner-20261226-032345.json`).


**Pipeline Ciao-GUI 22/12/2026 — Linux, AVD Phone `Medium_Phone_API_37.0` (prima esecuzione):** preflight ADB/AVD, build Cargo/Gradle Debug (ABI x86_64, JDK 17.0.21.1, NDK 30.0.16248370, Gradle 9.3.1), installazione APK, avvio `CiaoActivity` e smoke test PASS. Il cleanup restituì FAIL perché il lifecycle classificò erroneamente una task presente in `mHiddenTasks` come scheda Recenti visibile. Report storico `build/android/test-reports/app-test-runner-20261222-222127.json`, durata 44,12 s. **Questa prova negativa è superata dalla ripetizione seguente.**

**Pipeline Ciao-GUI 22/12/2026 — Linux, AVD Phone `Medium_Phone_API_37.0` (ripetizione dopo la correzione):** preflight ADB/AVD, build Cargo/Gradle Debug, installazione APK, avvio `CiaoActivity`, smoke test, cleanup tramite Recenti e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica finale: `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`. Report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La suite lifecycle aggiornata è stata rieseguita con esito 27/27 PASS.

## Verifica runtime lifecycle senza build/app

Configurazione dedicata: profilo `lifecycle_only` in `project.json`; il dispositivo viene selezionato per run con `--avd-name Medium_Phone_API_37.0`, non dal profilo. La modalità imposta `mode=lifecycle_only`, non avvia l'app e non esegue build, installazione o test funzionali. Il runner avvia l'AVD soltanto se è spento e lo riutilizza se è già acceso. Lo stato finale è deciso dal campo `emulator_policy` del profilo: `keep_open` lo lascia acceso; `close_after` lo spegne anche se era già acceso all'ingresso. Non esistono eccezioni legate a `ui_e2e`. Prima della prova, se il profilo è già acceso, arrestarlo in modo controllato con ADB (`adb -s <seriale> emu kill`); poi lanciare `python3 tools/android/app-test-runner/app-test-runner.py --scenario lifecycle_only --avd-name Medium_Phone_API_37.0`. Il risultato atteso è `avd_started_by_runner=true`, `phases.cleanup.status=PASS` e AVD non più presente tra i dispositivi ADB. Il controllo finale dello stato ADB va eseguito separatamente: `lifecycle_only` non include una verifica post-run esterna al runner.
