# Build e avvio — Android

**Host:** Kubuntu/Linux. **Target:** Native / Slint Android.

## Avvio

```bash
bash scripts/run/run-androidOS.sh
```

La task VS Code `05 RUN - Android (Kubuntu)` è definita nel workspace Kubuntu.

La procedura:
1. propone Release o Debug (predefinito Release);
2. individua Android SDK/NDK e richiede JDK 17;
3. scarica e verifica Gradle 9.3.1 in `build/`;
4. chiede emulatore o dispositivo USB;
5. avvia l'AVD configurato se non ne trova uno attivo;
6. legge l'ABI e seleziona il target Rust;
7. compila la libreria Rust con NDK e genera l'APK tramite Gradle;
8. installa e avvia `com.dave2k.ciaogui`, verifica il processo e raccoglie logcat in caso di errore.

## AVD e dispositivo

Il nome AVD predefinito è `Medium_Phone_API_37.0`; cambiarlo con `ANDROID_AVD_NAME`. Lo script non crea AVD: va creato prima in Android Virtual Device Manager. Se è già attivo un emulatore ADB, lo script lo riutilizza; con più dispositivi propone una scelta.

Un dispositivo fisico USB deve essere autorizzato in ADB e avere un'ABI supportata.

## Profili e firma

Debug usa il profilo Cargo predefinito; Release usa `--release`. Se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`, lo script usa `build/android/cache/signing/debug.keystore` per installazioni locali di test. Non è una chiave di distribuzione. Non inserire keystore personali o password nel repository.

Variabili principali: `ANDROID_HOME`, `ANDROID_SDK_ROOT`, `ANDROID_NDK_ROOT`, `NDK_HOME`, `ANDROID_JAVA_HOME`, `ANDROID_AVD_NAME`, `CARGO_APK_RELEASE_KEYSTORE`.

## Output

Cargo, Gradle, JNI, APK, cache e log restano sotto `build/android/` nel clone Kubuntu.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Android separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).
