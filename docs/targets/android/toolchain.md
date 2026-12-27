# Toolchain — Android

**Host richiesto dal workflow:** Kubuntu/Linux.

La gestione degli strumenti è centralizzata nella task 30 UPDATE del target Kubuntu. È richiesto Android CLI ufficiale (`android`), che UPDATE aggiorna con il suo comando di aggiornamento e usa per confrontare i pacchetti installati con quelli disponibili prima di installarli. Non viene usato `sdkmanager` deprecato.


## Gestione tramite UPDATE

La task 30 UPDATE - Verifica e aggiorna ambiente è la fonte operativa per installare, aggiornare e verificare la toolchain Android. La procedura gestisce JDK 17, Android SDK Command-line Tools, Platform-Tools/ADB, Emulator, SDK Platform 37.0 Beta, Build-Tools 37.0.0, NDK 30.0.16248370 e le System Image richieste dai profili AVD installati (Google APIs x86_64 come fallback quando non è disponibile alcun profilo), target Rust ARM64/x86_64 e Gradle 9.3.1.

Per i pacchetti SDK confronta l'inventario installato con le versioni disponibili prima di installare o aggiornare. I componenti già conformi non vengono riscaricati. Gradle viene predisposto in build/android/cache/tools/gradle e verificato tramite SHA-256. La build verifica la sua presenza senza scaricarlo.

UPDATE esegue `emulator -list-avds`, risolve per ogni profilo il percorso effettivo dal relativo file descrittore `.ini` (supportando anche directory AVD personalizzate), legge `image.sysdir.1` dal `config.ini` così individuato e installa tutte le System Image mancanti e distinte. Se non trova profili AVD o immagini associate, usa la System Image predefinita configurata. Non impone un nome AVD, non crea né ricrea profili e non sovrascrive le configurazioni utente.

## SDK e NDK

La task UPDATE installa e aggiorna i componenti SDK elencati di seguito; non occorre reinstallarli manualmente se sono già conformi:
- Android SDK Platform 37;
- Android SDK Build-Tools 37.0.0;
- Android SDK Platform-Tools (`adb`);
- Android Emulator, se si userà un AVD;
- Android SDK Command-line Tools;
- Android NDK Side by side revisione stabile `30.0.16248370`.

Installare JDK 17:

```bash
sudo apt install openjdk-17-jdk
```

Lo script controlla che `java` e `javac` siano entrambi major 17. È possibile indicare un JDK alternativo tramite `ANDROID_JAVA_HOME`.

## Target Rust

| ABI Android | Target Rust |
|---|---|
| `arm64-v8a` | `aarch64-linux-android` |
| `armeabi-v7a` | `armv7-linux-androideabi` |
| `x86_64` | `x86_64-linux-android` |
| `x86` | `i686-linux-android` |

UPDATE installa i target Rust ARM64 e x86_64 soltanto quando mancanti. I target 32 bit sono opzionali e si aggiungono soltanto se necessari.

## Variabili ambiente

Adattare il percorso JDK se diverso:

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export ANDROID_JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
```

NDK r30 è la scelta stabile predefinita. Per selezionare un'altra versione già installata impostare esplicitamente `ANDROID_NDK_ROOT` o `NDK_HOME`.

## SDK e packaging

Il manifest dichiara `target_sdk_version = 37`. La procedura usa Gradle 9.3.1 e Android Gradle Plugin 9.1.1; Gradle viene predisposto e verificato dalla task UPDATE, non durante la build. Google Play Services Auth 22.0.0 fornisce `AuthorizationClient`.

Non occorre installare manualmente cargo-apk2. La firma Release locale usa `build/android/cache/signing/debug.keystore` se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`; non è una chiave per distribuire l'app.

## Riferimenti

- [Slint Android](https://docs.slint.dev/latest/docs/slint/guide/platforms/mobile/android/)
- [Android 17 SDK setup](https://developer.android.com/about/versions/17/setup-sdk)
- [Android Gradle Plugin 9.1.1](https://developer.android.com/build/releases/agp-9-1-0-release-notes)
- [AuthorizationClient](https://developers.google.com/android/reference/com/google/android/gms/auth/api/identity/AuthorizationClient)

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti Android estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-27 — documentata la risoluzione dei percorsi AVD tramite file descrittore `.ini`.
