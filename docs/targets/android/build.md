# Build e avvio — Android

**Host:** Kubuntu/Linux. **Target:** Native / Slint Android.

## Entry point

Il launcher Python è l'unico entry point Linux previsto:

```bash
# Senza parametro AVD: menu interattivo, anche con un solo AVD installato.
python3 scripts/run/run-androidOS.py --scenario pipeline
python3 scripts/run/run-androidOS.py --scenario ui_e2e
# Selezione esplicita, senza menu:
python3 scripts/run/run-androidOS.py --scenario ui_e2e --avd-name Small_Tablet
```

La task VS Code `05 RUN - Android (Kubuntu)` richiama il launcher. I profili sono letti da `project.json` → `execution.tools.android.app_test_runner.profiles`; `-c FILE` seleziona una configurazione alternativa. `--avd-name NOME` seleziona un solo AVD per la singola esecuzione; se omesso viene richiesto il menu, anche quando è installato un solo AVD. Il nome e il seriale non sono salvati nei profili di progetto; il runner passa i riferimenti al lifecycle tramite CLI e mantiene il seriale acquisito soltanto nello stato del run.

- `pipeline`: build Debug/Release, installazione APK, avvio, smoke test e cleanup.
- `ui_e2e`: build con feature Slint `ui-testing`, avvio pulito di `CiaoActivity` con MCP, port forwarding configurato e suite Native UI E2E.

## Sequenza del runner

L'orchestratore `tools/android/app-test-runner/app-test-runner.py` coordina:

1. caricamento e validazione del profilo da `project.json`;
2. selezione temporanea di un solo AVD: `--avd-name NOME` usa il dispositivo indicato, altrimenti viene richiesto di scegliere dall'elenco degli AVD installati;
3. verifica SDK/NDK e JDK 17;
4. avvio dell'AVD soltanto se spento e attesa del boot;
5. selezione ABI e target Rust;
6. invocazione del builder con il seriale runtime tramite `--serial` e configurazione persistente selezionata tramite `-c FILE`;
7. build Rust e APK Gradle;
8. installazione, avvio e test funzionale;
9. cleanup dell'app (rimozione dai Recenti quando presente, `am force-stop` e verifica del processo), del port forwarding e dell'AVD secondo la policy. Nel target aggregato smoke e probe arrestano/verificano il processo prima dell'avvio e il coordinatore ripete il cleanup dopo l'ultimo step.

La build usa Gradle 9.3.1 già predisposto dalla task 30 UPDATE: non scarica né installa la toolchain. Nessun AVD è preimpostato in `project.json`: senza `--avd-name NOME`, il runner mostra l'elenco completo degli AVD installati e richiede una scelta esplicita, anche quando l'elenco contiene un solo dispositivo. La scelta vale soltanto per l'esecuzione corrente.

## AVD e policy di stato finale

`emulator_policy` è definita per profilo in `project.json`:

- `keep_open`: mantiene acceso l'AVD al termine;
- `close_after`: spegne l'AVD al termine, anche se era già acceso all'ingresso;
- `restore_initial` (profili del runner): ripristina lo stato iniziale. Nel runner autonomo il cleanup avviene al termine del profilo; nel target aggregato il coordinatore mantiene l'AVD tra UI E2E, smoke e probe e lo ripristina dopo l'ultimo step.

La policy si applica anche in caso di errore. `restore_initial` viene risolta dal runner in una delle due policy esplicite del lifecycle, usando il dato `avd_started_by_runner` rilevato durante il preflight. Il cleanup dell'app è indipendente dallo stato finale dell'AVD. I dispositivi fisici non vengono mai spenti. Il target aggregato acquisisce una sola scelta AVD all'ingresso e la propaga ai passaggi successivi; il nome non è memorizzato nei profili di `project.json`.

## Output e configurazione

Cargo, Gradle, JNI, APK, cache e log restano sotto `build/android/`. I report dell'orchestratore sono in `build/android/test-reports/`.

Variabili tecniche per individuare gli strumenti:

- `ANDROID_HOME`, `ANDROID_SDK_ROOT`;
- `ANDROID_NDK_ROOT`, `NDK_HOME`;
- `ANDROID_JAVA_HOME`;
- `CARGO_APK_RELEASE_KEYSTORE`.

Se `CARGO_APK_RELEASE_KEYSTORE` non è impostata, le installazioni locali di test usano `build/android/cache/signing/debug.keystore`: non è una chiave di distribuzione. Non inserire keystore personali o password nel repository.

Prerequisiti e versioni sono descritti in [toolchain.md](toolchain.md); suite e verifiche runtime sono in [testing.md](testing.md).
