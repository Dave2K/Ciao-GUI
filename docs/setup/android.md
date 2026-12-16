# Setup Android

## Ambiente richiesto

La procedura Android attuale è uno script Bash: eseguirlo su Linux/Kubuntu o macOS con:

- JDK **17** completo (`java` e `javac`).
- Android SDK Command-line Tools, Platform Tools (`adb`) ed Emulator.
- SDK platform API 37 e Build Tools 37.0.0 per allinearsi al job di riferimento.
- Android NDK **27.2.12479018**.
- Rust stable tramite rustup.
- `cargo-apk2` versione **1.5.0**.
- Un emulatore configurato o un dispositivo USB autorizzato.

## Installazione

1. Installare JDK 17 (su Kubuntu, ad esempio `sudo apt install openjdk-17-jdk`; su macOS usare una distribuzione JDK 17 compatibile).
2. Installare Android Studio oppure i [Command-line Tools ufficiali](https://developer.android.com/tools/sdkmanager). Configurare `ANDROID_HOME` o `ANDROID_SDK_ROOT`.
3. Installare i componenti richiesti. Il job di riferimento usa il canale preview per la piattaforma API 37:

```sh
sdkmanager --channel=3 "platform-tools" "platforms;android-37.0" "build-tools;37.0.0"
sdkmanager "ndk;27.2.12479018"
sdkmanager --licenses
```

La documentazione ufficiale descrive anche l'installazione side-by-side dell'NDK: [Install and configure the NDK](https://developer.android.com/studio/projects/install-ndk). Se il package API 37 non è più disponibile sul canale indicato, verificare i pacchetti disponibili con `sdkmanager --list` e aggiornare workflow e documentazione insieme: non sostituire silenziosamente la versione.

4. Installare Rust e cargo-apk2:

```sh
rustup default stable
rustup component add rustfmt clippy
cargo install cargo-apk2 --locked --version 1.5.0
```

5. Configurare `ANDROID_NDK_HOME` / `ANDROID_NDK_ROOT` e, se necessario, `ANDROID_JAVA_HOME` puntando al JDK 17. Il linker Android deve puntare al Clang dell'NDK per l'ABI target.

## Verifica e avvio

```sh
java -version
javac -version
adb version
cargo apk2 --help
bash scripts/androidOS-run.sh
```

Lo script chiede Debug/Release e poi emulatore/dispositivo; compila, installa e avvia l'app. Il debug nativo del processo Android è separato dall'avvio e usa gli strumenti LLDB dell'ambiente Android.