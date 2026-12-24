# Build e avvio — Android

**Host:** Kubuntu/Linux. **Target:** Native / Slint Android.

## Avvio

```bash
python3 scripts/run/run-androidOS.py
```

Il launcher Python usa `tools/android/app-test-runner/params.json`. Per la pipeline ordinaria usare `params.ciao-pipeline.example.json`; per la UI E2E usare `params.ui-e2e.example.json`. È possibile passare direttamente il modello UI E2E con `-path tools/android/app-test-runner/params.ui-e2e.example.json`, senza sovrascrivere il `params.json` locale. Il launcher Bash resta il fallback operativo fino alla verifica di parità:

```bash
bash scripts/run/run-androidOS.sh
```

La task VS Code `05 RUN - Android (Kubuntu)` è definita nel workspace Kubuntu.

La procedura Python usa i parametri di `tools/android/app-test-runner/params.json`:
1. legge dal JSON il profilo Debug/Release, l'AVD oppure il seriale USB e la modalità (`pipeline` o `ui_e2e`);
2. individua Android SDK/NDK e richiede JDK 17;
3. verifica Gradle 9.3.1 già predisposto dalla task 30 UPDATE; la build non scarica né installa la toolchain;
4. rileva se l'AVD configurato è già acceso; soltanto se è spento lo avvia e ne acquisisce l'ownership;
5. legge l'ABI e seleziona il target Rust;
6. compila la libreria Rust con NDK e genera l'APK tramite Gradle;
7. installa e avvia `com.dave2k.ciaogui`, esegue lo smoke test oppure la suite UI E2E e applica il cleanup dell'app;
8. spegne l'AVD soltanto se lo ha avviato il runner; lascia acceso un AVD preesistente e non spegne mai dispositivi fisici.

Per la pipeline ordinaria usare `mode=pipeline`, `test_script=scripts/test/test-android-smoke.py` e la policy app desiderata tramite `keep_app_open`. Per UI E2E usare `mode=ui_e2e`, che abilita la feature Slint `ui-testing`, richiede un AVD, arresta un'eventuale istanza precedente, avvia `CiaoActivity` con l'extra MCP e inoltra la porta 8091. La suite chiude l'Activity tramite **Esci**; prima di ogni riavvio interno termina il processo Android con `am force-stop`, così il listener MCP precedente viene rilasciato prima di riaprire Slint; al termine arresta anche il processo residuo dopo l'uscita UI. Il runner rimuove il port forwarding e applica la policy di ownership: AVD già acceso lasciato acceso; AVD avviato dal runner spento al termine, anche in caso di errore. I dispositivi fisici non vengono mai spenti. `keep_emulator_open` è legacy e non controlla più questa policy. Anche il launcher Bash di fallback `scripts/run/run-androidOS.sh` conserva l'ownership dell'AVD e applica lo stesso criterio nel trap di uscita. La modalità è selezionata dal JSON, non dalla variabile `CIAO_GUI_UI_TESTING`.

## Nuova pipeline Python

Il nuovo entry point `scripts/run/run-androidOS.py` delega all'orchestratore Android condiviso. Su Kubuntu 26.10 ha superato `py_compile` e **5/5 test unitari**. La suite aggiornata dell'orchestratore è **24/24 PASS**, quella lifecycle **33/33 PASS** e quella Native UI E2E **4/4 PASS**; insieme ai 5 test del launcher sono **66 test automatici PASS**. La policy ownership AVD ha superato 2/2 scenari runtime. La pipeline applicativa ordinaria è stata verificata nuovamente il 24/12 con JDK 17: build Rust/Gradle Debug, installazione APK, avvio in foreground, smoke test e cleanup PASS. Il confronto statico Bash/Python è stato completato dall'assistente; la selezione interattiva Bash rispetto alla configurazione JSON Python è intenzionale. La raccolta Logcat in caso di errore è coperta dai test dell'orchestratore. Il launcher Bash non è stato sostituito.

L'orchestratore Python supporta la modalità `ui_e2e`: abilita la feature Slint `ui-testing`, avvia `CiaoActivity` con l'extra MCP, inoltra la porta 8091 e richiama `scripts/test/test-suite.py --step android-ui-e2e`. Il riavvio del listener MCP è coperto dai test unitari. Il primo runtime UI E2E successivo alla correzione, eseguito il 24/12 su AVD con JDK 17, ha completato build, installazione e avvio, ma si è fermato nel flusso To Do: alcuni call site passavano `mobile-rows_list` invece dell'ID Slint `mobile-rows-list`. Corretto il test harness centralizzando gli identificatori della lista mobile in `TODO_LIST_HINTS`; aggiunti due test di regressione, ancora da eseguire. La UI E2E runtime completa resta quindi da confermare.

È stato aggiunto l'orchestratore generico `tools/android/app-test-runner/app-test-runner.py`, che coordina lifecycle, build, installazione, avvio, test funzionale e cleanup. La configurazione è separata in `tools/android/app-test-runner/params.json`; il modello e le modalità sono documentati in [Orchestratore Android](../../../../tools/android/app-test-runner.md).

La pipeline Python è implementata. Su Kubuntu 26.10, il 24/12/2026, la baseline automatica ha superato orchestratore **24/24**, lifecycle **33/33**, launcher **5/5** e Native UI E2E **4/4** (66 test complessivi); successivamente sono stati aggiunti due test di regressione per l'identificatore della lista mobile, non ancora eseguiti. La policy ownership AVD ha superato 2/2 scenari runtime. La pipeline Ciao-GUI ordinaria è stata eseguita il 24/12 con `mode=pipeline`, JDK 17 e AVD Phone `Medium_Phone_API_37.0`: build Cargo/Gradle Debug (ABI x86_64), installazione APK, avvio `CiaoActivity` in primo piano, smoke test e cleanup dell'app/AVD tutti PASS. Report `build/android/test-reports/app-test-runner-20261224-232533.json`, durata 51,06 s, `APP_TEST_RUNNER_RESULT.result=SUCCESS`. La UI E2E dedicata ha raggiunto il runtime il 24/12, ma è fallita per un identificatore errato nel test harness; la correzione è applicata e attende la verifica mirata su AVD. Fino al completamento delle prove di parità multipiattaforma, la task VS Code e il launcher Bash restano operativi.

## AVD e dispositivo

Il nome AVD predefinito nel modello JSON è `Medium_Phone_API_37.0`; modificarlo in `avd_name` in `params.json`. Per un dispositivo fisico impostare `serial` al seriale ADB e lasciare `avd_name` valorizzato (viene ignorato quando il seriale è esplicito). La task 30 UPDATE installa/aggiorna la System Image API 37 associata al profilo AVD selezionato (Google APIs x86_64 come fallback) e verifica la presenza dell'AVD. Lo script non crea né ricrea AVD: il profilo va creato una volta in Android Studio Device Manager, così da preservare le impostazioni personali.

Un dispositivo fisico USB deve essere autorizzato in ADB e avere un'ABI supportata.

## Profili e firma

Debug usa il profilo Cargo predefinito; Release usa `--release`. Se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script usa `build/android/cache/signing/debug.keystore` per installazioni locali di test. Non è una chiave di distribuzione. Non inserire keystore personali o password nel repository.

Variabili tecniche principali: `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `ANDROID_NDK_ROOT`, `NDK_HOME`, `ANDROID_JAVA_HOME`, `CARGO_APK_RELEASE_KEYSTORE`. `ANDROID_AVD_NAME` è usata soltanto dal launcher Bash legacy; il launcher Python legge `avd_name` dal JSON.

## Output

Cargo, Gradle, JNI, APK, cache e log restano sotto `build/android/` nel clone Kubuntu.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Android separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-24 — 66 test automatici PASS; pipeline Android ordinaria su Kubuntu runtime PASS con JDK 17, build/installazione/avvio/smoke test/cleanup. Report `app-test-runner-20261224-232533.json`. La UI E2E dedicata è stata eseguita il 24/12 ma si è fermata per un ID errato nel test harness; correzione applicata, test di regressione e nuova prova AVD in attesa. Launcher Bash ancora operativo.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).


**Pipeline Android ordinaria — 24/12/2026, Kubuntu 26.10:** `ANDROID_JAVA_HOME` e `JAVA_HOME` impostati a `/usr/lib/jvm/java-17-openjdk-amd64`. Il runner ha completato build Cargo per `x86_64-linux-android`, Gradle 9.3.1 (`BUILD SUCCESSFUL`), installazione APK, avvio `CiaoActivity` in foreground, smoke test Android e cleanup. Risultato `SUCCESS`, exit code 0, durata 51,06 s; report `build/android/test-reports/app-test-runner-20261224-232533.json`. Il report dichiara `mode=pipeline`, `ui_testing=false` e usa `scripts/test/test-android-smoke.py`: è prova della pipeline ordinaria, non della suite UI E2E. La precedente interruzione per JDK 25 è risolta per questa esecuzione.
