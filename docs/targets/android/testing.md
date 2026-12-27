# Testing — Android

**Host CI:** Ubuntu GitHub-hosted. **Host di sviluppo:** Kubuntu/Linux. **Target:** Android API 37.0.

## Copertura GitHub Actions

Il workflow crea emulatori API 37.0 Google APIs x86_64 con nomi espliciti:

| AVD CI | Profilo hardware | Suite |
|---|---|---|
| `Medium_Phone_API_37.0` | Pixel 7 Pro | Target `android` completo e `android-tools` |
| `Small_Tablet_API_37.0` | Nexus 7 | Target `android-tools` |

Il target `android` sul telefono comprende il test JVM Authorization Bridge, build/installazione e Native UI E2E, smoke test e UI probe. Il target `android-tools` su entrambi gli emulatori copre selezione AVD, lifecycle, processi app, builder e test runtime Settings. Il profilo Settings mantiene l'app di sistema aperta durante il singolo runner; il cleanup finale della suite arresta il package, evitando di confondere un processo di sistema in cache con una finestra ancora visibile.

La CI installa JDK, Android SDK/NDK e Gradle usando le versioni dichiarate nel progetto; il percorso Gradle è quello configurato in `execution.environment` e `execution.build_layout`. Il runner riceve sempre il nome AVD tramite `--avd-name`; non salva identificativi runtime in `project.json`.

Il PASS certifica gli scenari, le immagini e i runner GitHub-hosted indicati. Non certifica dispositivi fisici, OEM differenti, account Google reali o configurazioni locali personalizzate.

## Esecuzione su Kubuntu

Per riprodurre le suite con un AVD installato:

```bash
python3 scripts/test/test-suite.py --target android --avd-name Medium_Phone_API_37.0
python3 scripts/test/test-suite.py --target android-tools --avd-name Medium_Phone_API_37.0
python3 scripts/test/test-suite.py --target android-tools --avd-name Small_Tablet_API_37.0
```

La selezione esplicita evita il menu interattivo. Senza `--avd-name`, la suite propone una scelta esplicita tra gli AVD installati. Non crea AVD né installa immagini automaticamente.

## Configurazione e report

Profili, package, Activity, timeout e policy di lifecycle sono in `project.json`. Gli identificativi del dispositivo sono parametri per-esecuzione; il seriale ADB viene acquisito a runtime e passato al builder tramite CLI.

App Test Runner e Android Builder risolvono log, report, Cargo, Gradle, APK e JNI dal layout `execution.build_layout`. I report App Test Runner sono in `build/android/test-reports` con il layout corrente; i report aggregati della suite sono nella directory host `test-reports`.

## Limiti

- La CI usa emulatori x86_64 API 37.0; non certifica ARM fisico o device OEM.
- OAuth/Google Drive con credenziali reali resta una verifica separata.
- Non installare né creare AVD locali come parte automatica dei test. Se la ricognizione non trova un AVD, segnalare BLOCKED e fermarsi.
- Non ripetere su Kubuntu test emulator già superati dalla CI sullo stesso commit con copertura equivalente, salvo verifica di una configurazione AVD locale specifica.

**Ultimo aggiornamento:** 2026-12-27 — aggiunta copertura CI Android API 37.0 su profilo Phone e Tablet; builder e runner usano il layout centrale.
