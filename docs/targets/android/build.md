# Build e avvio — Android

**Host operativo attualmente verificato:** Linux. **Target:** Native / Slint Android.

## Entry point

Il launcher Python è l'entry point della suite Android:

```bash
python3 scripts/run/run-androidOS.py --scenario run_debug
python3 scripts/run/run-androidOS.py --scenario run_release
python3 scripts/run/run-androidOS.py --scenario pipeline
python3 scripts/run/run-androidOS.py --scenario ui_e2e
python3 scripts/run/run-androidOS.py --scenario ui_e2e --avd-name Small_Tablet
```

Senza `--avd-name`, il runner chiede una scelta esplicita dall'elenco degli AVD installati, anche quando ne è disponibile uno solo. La scelta vale soltanto per l'esecuzione corrente. Il seriale ADB viene acquisito a runtime e passato al builder tramite `--serial`; nessuno dei due identificativi viene salvato in `project.json`.

`-c FILE` seleziona la configurazione alternativa e viene propagato al runner, al lifecycle e al builder.

## Configurazione e build layout

Il builder `tools/android/android-build.py` legge:
- profilo e parametri persistenti da `execution.tools.android.builder`;
- release Gradle stabile più recente risolta dai metadati ufficiali e directory di installazione da `execution.environment.platform.<host>.targets.android.modules.gradle`;
- Cargo, log, Gradle user home/cache/build, JNI libs, APK e signing directory da `execution.build_layout`.

I percorsi sono risolti con `resolve_build_layout_path` dal lettore comune. Il builder non ricostruisce autonomamente `build/android/...` e non applica un percorso Gradle di fallback se manca la configurazione. `scripts/setup/setup-build.py` prepara le directory dichiarate. Il resolver normalizza anche i metadati SDK che riportano `AndroidVersion.ApiLevel` in forma `API.minor` (per esempio `36.1`), mantenendo separati API base, minor ed extension.

Con il layout corrente:
- Cargo: `build/android/cargo`;
- Gradle build: `build/android/gradle/build`;
- APK: `build/android/artifacts/apk`;
- JNI libs: `build/android/artifacts/jniLibs`;
- log: `build/android/logs/{debug,release}`;
- cache Gradle e signing: sotto `build/android/cache/`;
- report App Test Runner: `build/android/test-reports`.

Anche App Test Runner risolve log e report dal layout selezionato. I report aggregati della suite host restano nella directory `test-reports` del relativo layout Native.

## Sequenza del runner

`tools/android/app-test-runner/app-test-runner.py` coordina selezione AVD, boot, preflight SDK/NDK/JDK, build Cargo/JNI/Gradle, installazione, avvio, test e cleanup. Il builder non gestisce il lifecycle ADB: riceve un seriale già pronto.

Gli scenari `run_debug` e `run_release` compilano rispettivamente in Debug e Release, installano e avviano Ciao-GUI senza eseguire test funzionali o smoke test; mantengono app ed AVD aperti. La pipeline `pipeline` esegue build/installazione/smoke test; `ui_e2e` abilita la feature Slint di test, avvia l'app con MCP e delega gli scenari a Native UI E2E.

La policy AVD (`keep_open`, `close_after`, `restore_initial`) è configurata per profilo in `project.json`. I dispositivi fisici non vengono spenti. La gestione dei Recenti e del processo app è indipendente dallo stato finale dell'AVD.

## Signing e sicurezza

Se `CARGO_APK_RELEASE_KEYSTORE` non è impostata, le build locali usano `build/android/cache/signing/debug.keystore`, che non è una chiave di distribuzione. Non inserire keystore personali, password o credenziali nel repository o in `project.json`.

Prerequisiti e versioni sono in [toolchain.md](toolchain.md); suite e limiti runtime sono in [testing.md](testing.md).

**Ultimo aggiornamento:** 2026-12-27 — builder e App Test Runner risolvono directory Cargo, Gradle, APK, JNI, log e report dal build layout centrale.


### Runtime C++ condiviso

Il `build.rs` del crate Native dichiara per Android la dipendenza dinamica `libc++_shared.so` nel link ELF. Il builder sceglie la più recente NDK stabile installata, anche se `ANDROID_NDK_ROOT` o `NDK_HOME` puntano a una release precedente; copia in `jniLibs/<abi>` il runtime proveniente dalla stessa NDK e verifica con `llvm-readelf` la presenza di `DT_NEEDED` prima di invocare Gradle. L'APK distribuisce così il runtime C++ effettivamente richiesto dalle librerie native.
