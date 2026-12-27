# Build e avvio — Android

**Host:** Kubuntu/Linux. **Target:** Native / Slint Android.

## Avvio

```bash
python3 scripts/run/run-androidOS.py --scenario pipeline
```

Il launcher Python legge i profili da `project.json` → `execution.tools.android.app_test_runner.profiles`. Per la pipeline ordinaria usare `--scenario pipeline`; per UI E2E `--scenario ui_e2e`. Il file alternativo si seleziona con `-c FILE`. Il launcher Python è l'unico entry point Linux previsto:

```bash
python3 scripts/run/run-androidOS.py --scenario pipeline
python3 scripts/run/run-androidOS.py --scenario ui_e2e
```

La task VS Code `05 RUN - Android (Kubuntu)` è definita nel workspace Kubuntu.

La procedura Python usa i parametri del profilo `pipeline` in `project.json`:
1. legge dal JSON il profilo Debug/Release e la modalità (`pipeline` o `ui_e2e`), poi mostra l'elenco `emulator -list-avds` e chiede quale AVD utilizzare; un eventuale seriale esplicito deve appartenere a un AVD già avviato;
2. individua Android SDK/NDK e richiede JDK 17;
3. verifica Gradle 9.3.1 già predisposto dalla task 30 UPDATE; la build non scarica né installa la toolchain;
4. rileva se l'AVD scelto è già acceso e lo riutilizza; soltanto se è spento lo avvia;
5. legge l'ABI e seleziona il target Rust;
6. compila la libreria Rust con NDK e genera l'APK tramite Gradle;
7. installa e avvia `com.dave2k.ciaogui`, esegue lo smoke test oppure la suite UI E2E e applica il cleanup dell'app;
8. applica `emulator_policy`: `keep_open` lascia acceso l'AVD; `close_after` lo spegne a fine esecuzione anche se era già acceso prima del runner. Non spegne mai dispositivi fisici.

Per la pipeline ordinaria usare `mode=pipeline`, `test_script=scripts/test/test-android-smoke.py` e la policy app desiderata tramite `keep_app_open`. Per UI E2E usare `mode=ui_e2e`, che abilita la feature Slint `ui-testing`, richiede un AVD, arresta un'eventuale istanza precedente, avvia `CiaoActivity` con l'extra MCP e inoltra la porta definita in `execution.tools.native_ui_e2e.port`. La suite chiude l'Activity tramite **Esci**; prima di ogni riavvio interno termina il processo Android con `am force-stop`, così il listener MCP precedente viene rilasciato prima di riaprire Slint; al termine arresta anche il processo residuo dopo l'uscita UI. Il runner rimuove il port forwarding e applica la policy di stato finale configurata per ogni profilo in `project.json`: `keep_open` lascia acceso l'AVD; `close_after` lo spegne anche se era già acceso prima dell'esecuzione e anche in caso di errore. I dispositivi fisici non vengono mai spenti. Il launcher Python `scripts/run/run-androidOS.py` delega la gestione dello stato finale dell'AVD all'orchestratore e applica il cleanup coordinato. La modalità è selezionata dal JSON, non dalla variabile `CIAO_GUI_UI_TESTING`.

## Nuova pipeline Python

Il nuovo entry point `scripts/run/run-androidOS.py` delega all'orchestratore Android condiviso. Su Kubuntu 26.10 ha superato `py_compile` e **5/5 test unitari**. La suite aggiornata dell'orchestratore è **24/24 PASS**, quella lifecycle **33/33 PASS**; i test Native UI E2E sono ora **6/6 PASS**, per un totale di **68 test automatici PASS**. La precedente policy ownership AVD aveva superato 2/2 scenari runtime; la nuova policy `emulator_policy` richiede la propria verifica runtime. Pipeline ordinaria e modalità UI E2E sono entrambe state verificate su AVD con JDK 17. Il confronto statico Bash/Python è stato completato dall'assistente; la selezione interattiva Bash rispetto alla configurazione JSON Python è intenzionale. La raccolta Logcat in caso di errore è coperta dai test dell'orchestratore. Il launcher Bash non è stato sostituito.

L'orchestratore Python supporta la modalità `ui_e2e`: abilita la feature Slint `ui-testing`, avvia `CiaoActivity` con l'extra MCP, inoltra la porta definita in `execution.tools.native_ui_e2e.port` e richiama `scripts/test/test-suite.py --step android-ui-e2e`. Il riavvio del listener MCP e la risoluzione dell'identificatore della lista mobile sono coperti dai test unitari. Su Kubuntu 26.10, il runtime UI E2E su AVD `Medium_Phone_API_37.0` ha superato build Cargo/Gradle, installazione APK, avvio MCP, tutti gli scenari funzionali e il cleanup. Verificati Indovinello, navigazione, creazione/completamento/riapertura attività, persistenza dopo riavvio, eliminazione attività e gruppo e uscita UI. Report `app-test-runner-20261224-235005.json`, durata 40,19 s, risultato `SUCCESS`.

È stato aggiunto l'orchestratore generico `tools/android/app-test-runner/app-test-runner.py`, che coordina lifecycle, build, installazione, avvio, test funzionale e cleanup. La configurazione è centralizzata in `project.json`; i profili e le modalità sono documentati in [Orchestratore Android](../../../../tools/android/app-test-runner.md).

La pipeline Python e le suite indicate sono baseline verificate su Kubuntu 26.10 prima della migrazione a `project.json` v2. Le nuove fixture e i consumer sono stati migrati; la nuova esecuzione dei test e la verifica runtime su Kubuntu restano da raccogliere. Le baseline storiche erano: orchestratore **24/24**, lifecycle **33/33**, launcher **5/5**, Native UI E2E **6/6** (68 test complessivi). Ownership AVD runtime 2/2 PASS. Pipeline ordinaria runtime PASS con JDK 17 (report `app-test-runner-20261224-232533.json`). Modalità `ui_e2e` runtime PASS su AVD Phone `Medium_Phone_API_37.0`: build Cargo/Gradle Debug x86_64, installazione, avvio MCP, scenari funzionali e cleanup; report `app-test-runner-20261224-235005.json`, durata 40,19 s. Fino al completamento delle prove di parità multipiattaforma, la task VS Code e il launcher Bash restano operativi.

## AVD e dispositivo

Il profilo AVD UI E2E predefinito è `Medium_Phone_API_37.0`, definito nel profilo `ui_e2e` di `project.json`: il runner lo seleziona senza prompt e lo avvia se necessario. Le altre configurazioni possono lasciare `avd_name` nullo per mantenere la selezione interattiva. La pipeline di test accetta soltanto un AVD; un seriale USB fisico non è un target di test. La task 30 UPDATE rileva i profili AVD installati e gestisce tutte le System Image indicate nei rispettivi `config.ini`, installando l'immagine predefinita solo quando nessun profilo fornisce un'immagine. UPDATE non crea, ricrea o sovrascrive i profili AVD esistenti.

Un dispositivo fisico USB deve essere autorizzato in ADB e avere un'ABI supportata.

## Profili e firma

Debug usa il profilo Cargo predefinito; Release usa `--release`. Se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script usa `build/android/cache/signing/debug.keystore` per installazioni locali di test. Non è una chiave di distribuzione. Non inserire keystore personali o password nel repository.

Variabili tecniche principali: `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `ANDROID_NDK_ROOT`, `NDK_HOME`, `ANDROID_JAVA_HOME`, `CARGO_APK_RELEASE_KEYSTORE`. I test Android Python non usano `ANDROID_AVD_NAME`: il profilo viene selezionato dal menu degli AVD installati.

## Output

Cargo, Gradle, JNI, APK, cache e log restano sotto `build/android/` nel clone Kubuntu.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Android separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-27 — configurazioni lifecycle, builder e runner centralizzate in `project.json`; test e runtime Kubuntu aggiornati da eseguire.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).


**Tentativo UI E2E — 25/12/2026, Kubuntu:** selezione AVD e preflight lifecycle riusciti; build interrotta prima dell'avvio di Gradle perché `java` e `javac` rilevati erano major 25, mentre il builder richiede JDK 17. La suite UI E2E non è partita. Report `build/android/test-reports/app-test-runner-20261225-114446.json`; il cleanup applicato in quel tentativo seguiva la vecchia policy e ha spento l'AVD avviato dal runner. La policy è stata poi resa configurabile per ogni profilo tramite `emulator_policy`; il comportamento storico `ui_e2e` con AVD sempre acceso corrisponde al valore `keep_open`.

**Pipeline Android ordinaria — 24/12/2026, Kubuntu 26.10:** `ANDROID_JAVA_HOME` e `JAVA_HOME` impostati a `/usr/lib/jvm/java-17-openjdk-amd64`. Il runner ha completato build Cargo per `x86_64-linux-android`, Gradle 9.3.1 (`BUILD SUCCESSFUL`), installazione APK, avvio `CiaoActivity` in foreground, smoke test Android e cleanup. Risultato `SUCCESS`, exit code 0, durata 51,06 s; report `build/android/test-reports/app-test-runner-20261224-232533.json`. Il report dichiara `mode=pipeline`, `ui_testing=false` e usa `scripts/test/test-android-smoke.py`: è prova della pipeline ordinaria, non della suite UI E2E. La precedente interruzione per JDK 25 è risolta per questa esecuzione.
