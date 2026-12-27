# Testing — Android

**Host:** Kubuntu/Linux. **Target:** Native Android. **Ambiente UI prioritario:** Android Virtual Device (AVD).

## Prerequisiti

La task 30 UPDATE su Kubuntu prepara e verifica Emulator, System Image, ADB, NDK, JDK, Gradle e target Rust. UPDATE prepara gli strumenti, ma non esegue i test UI.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici invalidazione, rinnovo e retry token; nessuna chiamata Google reale |
| Google Authorization bridge | `python3 scripts/test/test-suite.py --step android-auth-bridge` | Test JVM del gateway con proxy locale; nessun account o rete reali |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Il runner usa il profilo `ui_e2e`, avvia l'AVD configurato se necessario, compila, installa ed esegue i flussi Slint |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Verifica avvio e sopravvivenza del processo installato |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Acquisisce screenshot e gerarchia UI; diagnostica, non certificazione funzionale |
| Logging | `python3 scripts/test/test-suite.py --step native-logging` | Logger Native e sink Logcat |
| Target aggregato | `python3 scripts/test/test-suite.py --target android` | Esegue in sequenza tutti gli step Android previsti |

## Selezione e riuso dell'AVD

Il target aggregato esegue UI E2E prima di smoke e probe.

1. UI E2E usa il profilo `execution.tools.android.app_test_runner.profiles.ui_e2e` di `project.json`. Il profilo corrente identifica `Medium_Phone_API_37.0`. Prima del nuovo avvio, il runner esegue `am force-stop` e verifica con `pidof` che il processo precedente di `com.dave2k.ciaogui` sia terminato; in caso contrario interrompe il test senza riutilizzare l'istanza.
2. Dopo il PASS dell'UI E2E, la suite individua il seriale ADB associato all'AVD dichiarato nel profilo e lo inserisce nell'ambiente condiviso dal coordinatore.
3. Ogni step successivo riceve una copia aggiornata dell'ambiente e riutilizza lo stesso seriale. Non viene consultato nuovamente il menu se il seriale è ancora valido.
4. Smoke arresta e verifica il processo precedente prima di avviare l'app per il controllo; al termine arresta nuovamente il processo. Probe applica lo stesso arresto/verifica prima del proprio avvio. Il coordinatore esegue inoltre un cleanup finale dopo tutti gli step, anche in caso di errore, e registra il risultato nel report aggregato. Al termine di UI E2E il cleanup rimuove la scheda Recenti quando presente, esegue sempre `am force-stop` e verifica che il processo sia assente. Il report registra anche la conferma di arresto precedente al lancio. Il profilo `ui_e2e` usa `emulator_policy: restore_initial`. Se eseguito da solo, il runner ripristina subito lo stato iniziale. Nel target aggregato, invece, il runner mantiene l'AVD disponibile per smoke e probe; il coordinatore ripristina lo stato iniziale soltanto dopo l'ultimo step. Se l'AVD era spento all'ingresso viene quindi spento alla fine dell'intero target; se era già acceso resta acceso. La regola vale anche in caso di errore.
5. Se il profilo non dichiara né `avd_name` né `serial`, è possibile proseguire automaticamente soltanto quando è attivo un unico AVD; con più AVD attivi la suite segnala una configurazione ambigua.
6. Nei singoli step smoke e probe, un seriale esplicito viene convalidato. In assenza di seriale, un unico AVD pronto viene selezionato automaticamente; se ne risultano attivi più di uno viene richiesta la scelta.

Sono considerati disponibili soltanto gli AVD installati e pronti su ADB. Un profilo installato ma spento non compare nell'elenco degli AVD già avviati. I dispositivi fisici USB non sono un fallback dei test.

## Suite coordinata dei sette file Android

Comando unico:

```bash
python3 scripts/test/test-suite.py --target android-tools
```

La suite coordina i sette file Android-specifici in un solo ciclo, nell'ordine seguente:

1. **Preparazione AVD:** rileva se l'AVD configurato era già attivo; se è spento lo avvia e lo mantiene acceso per tutta la suite.
2. `tools/android/test_android_app_process.py`
3. `tools/android/test_android_build.py`
4. `tools/android/test_avd_selection.py`
5. `tools/android/test_emulator_lifecycle.py`
6. `tools/android/app-test-runner/test_app_test_runner.py`
7. `scripts/run/tests/test_run_android_os.py`
8. **Test d'integrazione finale:** `tools/android/app-test-runner/test_android_settings.py`, eseguito tramite App Test Runner per avviare Android Settings e verificarne il foreground.

I sei file intermedi sono test unitari isolati; non richiedono ADB né un AVD. Il test Settings è l'unico test runtime della sequenza. Il cleanup finale arresta e verifica il processo Settings e ripristina lo stato dell'AVD: se la suite lo ha avviato, lo spegne; se era già acceso all'ingresso, lo lascia acceso. Il ripristino viene tentato anche se un test fallisce o viene interrotto. L'esito del target e i dettagli sono registrati nel report aggregato sotto `build/linux/test-reports/`.

Questa suite verifica gli strumenti Android e non sostituisce il target funzionale completo `--target android`, che esegue UI E2E, smoke e probe.

## Test unitari degli strumenti

Per eseguire singolarmente i sei file unitari, senza avviare un AVD:

```bash
python3 tools/android/test_android_app_process.py
python3 tools/android/test_android_build.py
python3 tools/android/test_avd_selection.py
python3 tools/android/test_emulator_lifecycle.py
python3 tools/android/app-test-runner/test_app_test_runner.py
python3 scripts/run/tests/test_run_android_os.py
```

Questi test verificano configurazione, selezione AVD, builder, runner, launcher e cleanup isolato. Non sostituiscono il test d'integrazione Settings né il target funzionale completo su Kubuntu con AVD reale.

## Evidenze runtime

- **26/12/2026 — Kubuntu, commit `f01343f`:** target aggregato Android PASS=5, FAIL=0, BLOCKED=0, SKIP=0. UI E2E, smoke e probe riusciti su `Medium_Phone_API_37.0`; in quella esecuzione l'AVD era già acceso. Report aggregato `build/linux/test-reports/test-suite-target-android.json`.
- **26/12/2026 — Kubuntu:** `lifecycle_only` con AVD inizialmente spento ha verificato autostart e cleanup con spegnimento effettivo. Report `app-test-runner-20261226-032345.json`. Questa prova non certifica la suite aggregata.
- **27/12/2026 — correzione seriale AVD:** PR #34 integrata in `main`; GitHub Actions CI PASS, inclusi i test unitari di propagazione seriale e selezione AVD. La nuova esecuzione runtime aggregata su Kubuntu resta necessaria per confermare il riuso sul dispositivo reale.
- **27/12/2026 — lifecycle processo app:** PR #38 integrata in `main`; CI GitHub Actions PASS 11/11 gruppi. La correzione verifica l'arresto del processo prima di UI E2E, smoke e probe e chiude l'app dopo il target aggregato. La conferma runtime su Kubuntu resta da eseguire.
- **27/12/2026 — runtime dopo PR #34:** target aggregato Kubuntu PASS=7, FAIL=0, BLOCKED=0, SKIP=0. L'esecuzione ha però lasciato acceso l'AVD avviato dalla suite: il profilo `ui_e2e` era configurato `keep_open`. La correzione della policy di ripristino dello stato iniziale è tracciata in AND-002; il nuovo runtime dovrà verificare sia l'AVD inizialmente spento sia quello inizialmente acceso.

La probe UI è diagnostica: la gerarchia UIAutomator acquisita in precedenza conteneva due nodi e non esponeva i controlli Slint cliccabili. Per i flussi funzionali fare riferimento alla suite UI E2E.

## Altri problemi Android

- I casi Activity/PendingIntent, annullamento ed errori Task del flusso Google AuthorizationClient sono registrati in [problemi Android](problemi.md).
- L'analisi del report sul warning Android SDK XML versione 4 è registrata nello stesso documento.

**Ultimo aggiornamento:** 2026-12-27.
