# Setup Android

## Ambiente richiesto

La procedura Android attuale è uno script Bash: eseguirlo su Linux/Kubuntu o macOS con:

- JDK **17** completo (`java` e `javac`).
- Android SDK, inclusi platform-tools (`adb`), emulator e piattaforma Android API 37 / build-tools 37.0.0 per allinearsi al job di riferimento.
- Android NDK **27.2.12479018**.
- Rust stable tramite rustup e il target Rust corrispondente all'ABI del dispositivo; lo script installa il target mancante.
- `cargo-apk2` versione **1.5.0**.
- Un emulatore configurato o un dispositivo USB autorizzato.

Il job Android di riferimento usa JDK 17, SDK platform 37.0, build-tools 37.0.0, NDK 27.2.12479018 e il target `aarch64-linux-android`. Lo script interattivo rileva l'ABI e può selezionare anche altri target supportati.

## Installazione Rust e cargo-apk2

```sh
rustup toolchain install stable
cargo install cargo-apk2 --locked --version 1.5.0
```

Installare SDK/NDK con Android Studio SDK Manager o `sdkmanager`; configurare `ANDROID_HOME` / `ANDROID_SDK_ROOT`, NDK e `ANDROID_JAVA_HOME` se i percorsi automatici non corrispondono.

## Verifica e avvio

```sh
java -version
javac -version
adb version
cargo apk2 --help
bash scripts/androidOS-run.sh
```

Lo script chiede Debug/Release e poi emulatore/dispositivo; compila, installa e avvia l'app. Il debug nativo del processo Android è separato dall'avvio e usa gli strumenti LLDB dell'ambiente Android.
