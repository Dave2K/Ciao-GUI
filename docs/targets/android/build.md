# Build e avvio — Android

**Host:** Kubuntu/Linux. **Target:** Native / Slint Android.

## Avvio

```bash
python3 scripts/run/run-androidOS.py
```

Il launcher Python usa `tools/android/app-test-runner/params.json`. Prepararlo copiando `params.ciao-pipeline.example.json` per la pipeline ordinaria oppure `params.ui-e2e.example.json` per UI E2E; `-path FILE` seleziona una configurazione alternativa. Il launcher Bash resta il fallback operativo fino alla verifica di parità:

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

Il nuovo entry point `scripts/run/run-androidOS.py` delega all'orchestratore Android condiviso, senza replicare lifecycle, toolchain, build, installazione, test o cleanup. La configurazione JSON seleziona profilo, AVD/seriale, modalità ordinaria o UI E2E e policy di cleanup. Il launcher è implementato; su Kubuntu ha superato `py_compile` e **5/5 test unitari**. Il lifecycle AVD del runner è stato verificato a runtime il 24/12 in modalità `lifecycle_only` (2/2 scenari PASS); questa prova non comprende la pipeline applicativa né UI E2E. Il confronto statico Bash/Python è stato completato dall'assistente: la selezione interattiva Bash rispetto alla configurazione JSON Python è una differenza intenzionale. La raccolta Logcat in caso di avvio/UI E2E falliti è stata aggiunta al runner Python (2 test unitari Logcat inclusi nella suite aggiornata 24/24). La pipeline applicativa completa era già PASS il 22/12; la successiva modifica ownership è stata verificata separatamente a runtime (2/2 scenari). Il tentativo runtime successivo del 24/12 si è fermato prima della build: il builder ha rilevato Java/Javac 25 invece del JDK 17 richiesto. Lifecycle e cleanup AVD sono PASS; non sono stati generati/installati APK né avviata l'app. Per ripetere la prova occorre avviare il runner con `ANDROID_JAVA_HOME` impostato al JDK 17. Il launcher Bash non è stato sostituito.

L'orchestratore Python supporta la modalità `ui_e2e`: abilita la feature Slint `ui-testing`, avvia `CiaoActivity` con l'extra MCP, inoltra la porta 8091 e richiama `scripts/test/test-suite.py --step android-ui-e2e`. Le prove runtime del 24/12 su Kubuntu hanno superato lifecycle, build, installazione e avvio, ma sono state bloccate durante la suite. La diagnostica Logcat ha dimostrato che il listener Slint si avvia; la suite chiudeva l'Activity e la riapriva nello stesso processo Android, lasciando occupata la porta 8091. Il runner `test-native-ui-e2e.py` è stato corretto per eseguire `am force-stop` prima di ogni riavvio interno e nel cleanup finale, evitando che il thread MCP lasci il processo attivo dopo l'uscita UI. I quattro test unitari della correzione hanno superato 4/4 su Kubuntu il 24/12; il tentativo runtime del 24/12 è stato bloccato dal JDK 25 selezionato nell'ambiente; la prova applicativa va ripetuta dopo aver selezionato JDK 17. Fino alla verifica runtime e alla parità, il launcher Bash resta il punto di ingresso operativo.

È stato aggiunto l'orchestratore generico `tools/android/app-test-runner/app-test-runner.py`, che coordina lifecycle, build, installazione, avvio, test funzionale e cleanup. La configurazione è separata in `tools/android/app-test-runner/params.json`; il modello e le modalità sono documentati in [Orchestratore Android](../../../../tools/android/app-test-runner.md).

La pipeline Python è implementata. La suite del builder (28/28) e la baseline dell'orchestratore (14/14, precedente all'aggiunta della modalità `ui_e2e`) sono state superate su Kubuntu il 2026-12-22. Il 2026-12-24, su Kubuntu, `py_compile` dell'orchestratore e la suite aggiornata `test_app_test_runner.py` hanno superato **24/24 test**; la suite copre anche la validazione della modalità `ui_e2e`. Questo risultato è unitario e non sostituisce il runtime su AVD. La modalità `installed_app` è stata verificata su AVD Phone e Tablet con Android Settings: preflight, avvio, test funzionale, chiusura dell'app da Recenti e spegnimento AVD tutti PASS. La prova Tablet `Small_Tablet` conferma anche il calcolo del gesto Recenti in UI ruotata tramite bounds UIAutomator; report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s. La pipeline completa Ciao-GUI su AVD Phone `Medium_Phone_API_37.0` ha restituito `APP_TEST_RUNNER_RESULT.result=SUCCESS`: build Cargo/Gradle Debug (ABI x86_64), installazione, avvio, smoke test, cleanup dell'app e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica finale app `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`; report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s. La suite lifecycle aggiornata è stata rieseguita dopo la correzione dei fixture: 27/27 PASS su Kubuntu. Fino al completamento delle prove di parità multipiattaforma, la task VS Code e il launcher Bash descritti sopra restano il punto di ingresso operativo. Non rimuovere o sostituire il launcher prima di aver superato le verifiche residue.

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
- **Ultimo aggiornamento:** 2026-12-24 — launcher `run-androidOS.py` verificato su Kubuntu con 5/5 test; orchestratore 24/24, lifecycle 33/33 e Native UI E2E 4/4 test unitari PASS; sintassi Bash PASS. Policy ownership del runner verificata a runtime in modalità `lifecycle_only` (2/2 scenari PASS); nessuna build o prova applicativa inclusa. Il tentativo UI E2E successivo è stato bloccato prima della build dal JDK 25; cleanup PASS. Confronto statico Bash/Python completato; diagnostica Logcat allineata e coperta dai 24 test orchestratore. Gradle e System Image restano gestiti dalla task UPDATE. Launcher Bash ancora operativo.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).


**Tentativo runtime UI E2E — 24/12/2026, Kubuntu 26.10:** l'orchestratore ha avviato correttamente l'AVD `Medium_Phone_API_37.0` (`emulator-5554`), ma `android-build.py` ha interrotto la fase build perché ha rilevato `java 25` e `javac 25`, mentre è richiesto JDK 17. Il cleanup ha terminato correttamente l'AVD avviato dal runner e rimosso il port forwarding. Report: `build/android/test-reports/app-test-runner-20261224-223307.json`. La pipeline non ha raggiunto Cargo/Gradle, installazione APK, avvio dell'app o suite UI E2E. Il successivo tentativo deve impostare `ANDROID_JAVA_HOME` al percorso del JDK 17 prima di avviare il runner.
