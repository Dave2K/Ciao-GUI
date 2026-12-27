# Testing — Android

**Host:** Kubuntu/Linux. **Target:** Native Android. **Ambiente UI prioritario:** Android Virtual Device (AVD).

## Prerequisiti

La task 30 UPDATE su Kubuntu prepara e verifica Emulator, System Image, ADB, NDK, JDK, Gradle e target Rust. UPDATE prepara gli strumenti, ma non esegue i test UI.

## Comandi

| Step | Comando | Scopo |
|---|---|---|
| Google Drive 401 | `python3 scripts/test/test-suite.py --step android-cloud-auth` | Test deterministici invalidazione, rinnovo e retry token; nessuna chiamata Google reale |
| Google Authorization bridge | `python3 scripts/test/test-suite.py --step android-auth-bridge` | Test JVM del gateway con proxy locale; nessun account o rete reali. La versione Gradle è letta da `project.json` → `execution.environment.shared.gradle_version` |
| UI E2E Android | `python3 scripts/test/test-suite.py --step android-ui-e2e` | Il runner chiede l'AVD se non è passato `--avd-name`, compila, installa ed esegue i flussi Slint; `-c FILE` mantiene la stessa configurazione fino allo script E2E |
| Smoke ADB | `python3 scripts/test/test-suite.py --step android-smoke` | Chiede un AVD già avviato se non è passato `--avd-name`; verifica avvio e sopravvivenza del processo |
| Probe UI ADB | `python3 scripts/test/test-suite.py --step android-ui-probe` | Chiede un AVD già avviato se non è passato `--avd-name`; acquisisce screenshot e gerarchia UI |
| Logging | `python3 scripts/test/test-suite.py --step native-logging` | Logger Native e sink Logcat |
| Target aggregato | `python3 scripts/test/test-suite.py --target android` | Esegue UI E2E, smoke e probe sullo stesso AVD scelto una sola volta |
| Target aggregato su AVD esplicito | `python3 scripts/test/test-suite.py --target android --avd-name Small_Tablet` | Usa l'AVD indicato senza menu |
| Suite strumenti Android | `python3 scripts/test/test-suite.py --target android-tools` | Test unitari e integrazione Settings, con una sola scelta AVD per la suite |
| Suite strumenti su AVD esplicito | `python3 scripts/test/test-suite.py --target android-tools --avd-name Small_Tablet` | Usa l'AVD indicato senza menu |

## Selezione e riuso dell'AVD

Il target aggregato esegue UI E2E prima di smoke e probe.

1. All'avvio del target viene richiesto di scegliere un solo AVD dall'elenco degli AVD installati. La scelta può essere fornita con `--avd-name NOME`; se omessa, il menu compare anche quando è disponibile un solo AVD.
2. Il coordinatore passa lo stesso nome AVD al runner UI E2E e conserva il seriale associato per gli step successivi. La selezione non viene scritta in `project.json`, in variabili persistenti o in altri file di configurazione.
3. Smoke e probe riutilizzano il seriale dello stesso dispositivo senza riproporre la scelta. Eseguiti singolarmente, chiedono invece una scelta tra gli AVD già avviati e pronti, anche quando ce n'è uno solo; accettano anche `--avd-name NOME`.
4. Prima di ogni nuovo avvio applicativo, il processo precedente viene arrestato e la terminazione verificata. Il cleanup finale chiude l'app e ripristina lo stato iniziale dell'AVD: se era spento all'ingresso viene spento al termine, se era già acceso resta acceso. La regola vale anche in caso di errore.

Per il target `android`, il menu contiene gli AVD installati e il runner avvia quello scelto se è spento. Per smoke e probe eseguiti singolarmente, il menu contiene invece soltanto AVD già avviati e pronti su ADB: un profilo installato ma spento non compare. La selezione è sempre esplicita anche con un solo elemento. I dispositivi fisici USB non sono un fallback dei test.

## Suite coordinata dei sette file Android

Comando unico:

```bash
python3 scripts/test/test-suite.py --target android-tools
```

La suite coordina i sette file Android-specifici in un solo ciclo, nell'ordine seguente:

1. **Preparazione AVD:** usa il dispositivo scelto all'avvio del target; rileva se era già attivo e, se spento, lo avvia e lo mantiene acceso per tutta la suite.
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
- **27/12/2026 — selezione AVD per-esecuzione:** PR #42 integrata; CI PR e main PASS 11/11 gruppi. PR #43 ha aggiornato il registro e la CI main è PASS 11/11. La prova runtime su Kubuntu con scelta Phone e Tablet in due esecuzioni separate resta da eseguire.

La probe UI è diagnostica: la gerarchia UIAutomator acquisita in precedenza conteneva due nodi e non esponeva i controlli Slint cliccabili. Per i flussi funzionali fare riferimento alla suite UI E2E.

## Altri problemi Android

- I casi Activity/PendingIntent, annullamento ed errori Task del flusso Google AuthorizationClient sono registrati in [problemi Android](problemi.md).
- L'analisi del report sul warning Android SDK XML versione 4 è registrata nello stesso documento.

**Ultimo aggiornamento:** 2026-12-27 — allineati comandi e contratto AVD per-esecuzione.
