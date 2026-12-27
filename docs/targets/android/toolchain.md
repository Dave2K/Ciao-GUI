# Toolchain — Android

**Host operativo:** Kubuntu/Linux.

La toolchain Android è gestita dalla task 30 UPDATE. Le release non vengono fissate nel progetto: l'updater interroga i cataloghi ufficiali e installa le release stabili più recenti disponibili. Le immagini preview/Beta/Canary non vengono selezionate automaticamente.

## Politica versioni

| Componente | Regola |
|---|---|
| JDK | Ultima versione disponibile dal repository di sistema; requisito minimo Java/Javac 17, stessa major. |
| Android SDK Platform | API stabile più recente disponibile. |
| Android SDK Build-Tools | Release stabile più recente disponibile. AGP sceglie la versione compatibile quando non è richiesta esplicitamente. |
| Android NDK | Release stabile Side by Side più recente disponibile. |
| Platform-Tools / Emulator / Command-line Tools | Aggiornamento alla release più recente del canale stabile. |
| Gradle | Release stabile corrente dal servizio ufficiale; checksum SHA-256 ufficiale verificato prima dell'estrazione. |
| Android Gradle Plugin e librerie Gradle | `latest.release`; la CI verifica la compatibilità effettiva. |
| `minSdk` | 26: requisito di compatibilità minima dell'app, non versione della toolchain. |
| `compileSdk` / `compileSdkMinor` / `compileSdkExtension` | API base, minor API e livello Extension della SDK Platform stabile più recente. |

I metadati `source.properties` possono rappresentare API base e minor insieme (ad esempio `36.1`) oppure in campi distinti. Builder Python e configurazione Gradle normalizzano entrambi i formati in API base, minor ed extension separati.
| `targetSdk` | API base stabile corrente; non fissa una release SDK nel progetto. |

La versione minima del JDK resta 17 perché è il requisito tecnico della toolchain Android; qualsiasi major successiva è accettata se `java` e `javac` sono coerenti. La compatibilità Java source/bytecode resta al livello 17 per mantenere la compatibilità Android: non vincola la versione del JDK installato. La compatibilità minima Android dell'app resta distinta dal livello API usato per compilazione, target e test.

## Gestione tramite UPDATE

UPDATE:
1. aggiorna Android CLI all'ultima release;
2. interroga il catalogo SDK stabile;
3. individua la SDK Platform, Build-Tools e NDK più recenti;
4. installa/aggiorna Platform-Tools, Emulator, Command-line Tools e le immagini richieste dagli AVD locali;
5. se non esistono AVD, usa la più recente system image stabile Google APIs x86_64 disponibile;
6. determina la release Gradle stabile corrente dai metadati ufficiali, scarica l'archivio e verifica il checksum SHA-256 pubblicato separatamente dal binario;
7. verifica i componenti installati e il JDK minimo.

Non usa versioni Beta/Canary per gli aggiornamenti ordinari, non crea né ricrea AVD locali e non sovrascrive i profili utente. Le immagini AVD già configurate vengono preservate; l'installazione della system image non cambia automaticamente il sistema operativo di un AVD esistente.

## SDK, NDK e JDK

La directory SDK è una preferenza locale rilevata da `ANDROID_SDK_ROOT` / `ANDROID_HOME` o dal percorso convenzionale utente.

Per il JDK è possibile impostare `ANDROID_JAVA_HOME`; sono richiesti entrambi gli eseguibili `java` e `javac`, con major uguale e almeno 17.

I target Rust Android prioritari sono:

| ABI Android | Target Rust |
|---|---|
| `arm64-v8a` | `aarch64-linux-android` |
| `x86_64` | `x86_64-linux-android` |

I target 32 bit sono opzionali e si aggiungono soltanto se richiesti.

## Variabili ambiente

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_JAVA_HOME="/percorso/del/jdk-corrente"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
```

Per usare una NDK specifica già installata, è possibile impostare esplicitamente `ANDROID_NDK_ROOT` o `NDK_HOME`. In assenza di override, il builder seleziona la revisione più recente presente nell'SDK.

## SDK e packaging

Il manifest Gradle usa la SDK Platform stabile più recente predisposta dall'updater per `compileSdk` e `targetSdk`; `minSdk` resta 26. Android Gradle Plugin e dipendenze Gradle risolvono l'ultima release stabile disponibile. La CI verifica la build ad ogni modifica e individua automaticamente la più recente API con immagine Google APIs x86_64 disponibile.

Non occorre installare manualmente cargo-apk2. La firma Release locale usa `build/android/cache/signing/debug.keystore` se non viene specificato `CARGO_APK_RELEASE_KEYSTORE`: non è una chiave per distribuire l'app.

## Riferimenti

- [Android CLI SDK](https://developer.android.com/tools/agents/android-cli/commands/sdk)
- [Android SDK package listing](https://developer.android.com/tools/agents/android-cli/commands/sdk_list)
- [Gradle release metadata](https://services.gradle.org/versions/current)
- [Gradle release checksums](https://gradle.org/release-checksums/)
- [Android Gradle Plugin compatibility](https://developer.android.com/build/releases/about-agp)

**Ultimo aggiornamento:** 2026-12-27 — toolchain aggiornata a release stabili correnti senza pin di versione.
