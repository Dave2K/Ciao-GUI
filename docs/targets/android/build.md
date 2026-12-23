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

La procedura:
1. propone Release o Debug (predefinito Release);
2. individua Android SDK/NDK e richiede JDK 17;
3. verifica Gradle 9.3.1 già predisposto dalla task 30 UPDATE; la build non scarica né installa la toolchain;
4. chiede emulatore o dispositivo USB;
5. avvia l'AVD configurato se non ne trova uno attivo;
6. legge l'ABI e seleziona il target Rust;
7. compila la libreria Rust con NDK e genera l'APK tramite Gradle;
8. installa e avvia `com.dave2k.ciaogui`, verifica il processo e raccoglie logcat in caso di errore.

La modalità ordinaria lascia l'app aperta. Con `CIAO_GUI_UI_TESTING=1`, lo script compila e installa l'APK di test, quindi avvia una nuova istanza con il server MCP Slint. Non tenta di collegarsi o riavviare un'eventuale istanza precedente: il preflight è assente perché una build ordinaria non espone MCP. La suite gestisce la chiusura dell'istanza di test esclusivamente tramite la voce UI **Esci**, anche prima degli scenari, nei riavvii interni usati per verificare la persistenza e al termine; rimuove il port forwarding ADB e lascia acceso l'AVD.

## Nuova pipeline Python

Il nuovo entry point `scripts/run/run-androidOS.py` delega all'orchestratore Android condiviso, senza replicare lifecycle, toolchain, build, installazione, test o cleanup. La configurazione JSON seleziona profilo, AVD/seriale, modalità ordinaria o UI E2E e policy di cleanup. Il launcher è implementato e ha superato 5/5 test isolati nel container Linux dell'assistente; resta **DA TESTARE su Kubuntu**. Il launcher Bash non è stato sostituito.

L'orchestratore Python supporta anche la modalità `ui_e2e`: abilita la feature Slint `ui-testing` nel builder, avvia `CiaoActivity` con l'extra MCP, inoltra la porta 8091 e richiama `scripts/test/test-suite.py --step android-ui-e2e`. La suite gestisce l'uscita dall'app tramite la voce UI **Esci**; il runner rimuove il port forwarding e lascia acceso l'AVD. La modalità è implementata ma **DA TESTARE** su Kubuntu/AVD; fino alla verifica di parità il launcher Bash resta il punto di ingresso operativo.

È stato aggiunto l'orchestratore generico `tools/android/app-test-runner/app-test-runner.py`, che coordina lifecycle, build, installazione, avvio, test funzionale e cleanup. La configurazione è separata in `tools/android/app-test-runner/params.json`; il modello e le modalità sono documentati in [Orchestratore Android](../../../../tools/android/app-test-runner.md).

La pipeline Python è implementata. Le suite automatiche del builder (28/28) e dell'orchestratore (14/14) sono state superate su Kubuntu il 2026-12-22. La modalità `installed_app` è stata verificata su AVD Phone e Tablet con Android Settings: preflight, avvio, test funzionale, chiusura dell'app da Recenti e spegnimento AVD tutti PASS. La prova Tablet `Small_Tablet` conferma anche il calcolo del gesto Recenti in UI ruotata tramite bounds UIAutomator; report `build/android/test-reports/app-test-runner-20261222-221635.json`, durata 41,52 s. La pipeline completa Ciao-GUI su AVD Phone `Medium_Phone_API_37.0` ha restituito `APP_TEST_RUNNER_RESULT.result=SUCCESS`: build Cargo/Gradle Debug (ABI x86_64), installazione, avvio, smoke test, cleanup dell'app e spegnimento/verifica chiusura AVD tutti PASS. Diagnostica finale app `in_recents=false`, `foreground=false`, `process_running=false`, `pid=null`; report `build/android/test-reports/app-test-runner-20261222-222732.json`, durata 39,52 s. La suite lifecycle aggiornata è stata rieseguita dopo la correzione dei fixture: 27/27 PASS su Kubuntu. Fino al completamento delle prove di parità multipiattaforma, la task VS Code e il launcher Bash descritti sopra restano il punto di ingresso operativo. Non rimuovere o sostituire il launcher prima di aver superato le verifiche residue.

## AVD e dispositivo

Il nome AVD predefinito è `Medium_Phone_API_37.0`; cambiarlo con `ANDROID_AVD_NAME`. La task 30 UPDATE installa/aggiorna la System Image API 37 associata al profilo AVD selezionato (Google APIs x86_64 come fallback) e verifica la presenza dell'AVD. Lo script non crea né ricrea AVD: il profilo va creato una volta in Android Studio Device Manager, così da preservare le impostazioni personali. Se è già attivo un emulatore ADB, lo script lo riutilizza; con più dispositivi propone una scelta.

Un dispositivo fisico USB deve essere autorizzato in ADB e avere un'ABI supportata.

## Profili e firma

Debug usa il profilo Cargo predefinito; Release usa `--release`. Se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script usa `build/android/cache/signing/debug.keystore` per installazioni locali di test. Non è una chiave di distribuzione. Non inserire keystore personali o password nel repository.

Variabili principali: `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `ANDROID_NDK_ROOT`, `NDK_HOME`, `ANDROID_JAVA_HOME`, `ANDROID_AVD_NAME`, `CARGO_APK_RELEASE_KEYSTORE`.

## Output

Cargo, Gradle, JNI, APK, cache e log restano sotto `build/android/` nel clone Kubuntu.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Android separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-23 — aggiunto l'entry point Python `run-androidOS.py`, coperto da 5/5 test isolati nel container Linux ma ancora DA TESTARE su Kubuntu; modalità orchestratore `ui_e2e` ancora DA TESTARE su Kubuntu/AVD. Gradle e System Image restano gestiti dalla task UPDATE. Le baseline precedenti lifecycle 27/27, builder 28/28 e orchestratore 14/14 PASS e i runtime standard Phone/Tablet restano evidenze storiche; launcher Bash ancora operativo.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).
