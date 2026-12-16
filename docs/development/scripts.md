# Script del repository: chiamanti, parametri ed effetti

Questa guida descrive il comportamento implementato. Gli script non vanno considerati tutti equivalenti: alcuni avviano un'applicazione, altri compilano e installano su un dispositivo, altri si limitano a preparare directory.

## Principi di sicurezza

- Gli script ufficiali usano percorsi fissi sotto la directory sorella Ciao-GUI-build.
- Prima della build verificano che la struttura sia stata creata con setup-build.
- Gli script di build non cancellano cache, directory Cargo o dati applicativi.
- I target Rust si installano durante la configurazione, non automaticamente durante il build.
- Gli script Web usano cache e dist separate per Linux, Windows e macOS.
- Non eseguire vecchie copie degli script da backup o documenti non aggiornati.

## Script di preparazione

| File | Sistema | Input | Effetto |
|---|---|---|---|
| scripts/setup-build.sh | Linux/macOS | nessun parametro | valida la root Git e crea Ciao-GUI-build |
| scripts/setup-build.ps1 | Windows PowerShell 5.1+ | nessun parametro | valida la root e crea Ciao-GUI-build |

Entrambi creano la struttura per tutti i sistemi. Non cancellano, spostano o sovrascrivono file. Rifiutano una directory di build che sia un collegamento simbolico e si fermano se un percorso previsto è un file. Sono idempotenti.

Vanno eseguiti dopo il clone iniziale, dopo una formattazione o quando la struttura build viene ricreata. Non occorre eseguirli dopo ogni pull.

## Script desktop

| File | Chiamante | Destinazione Cargo | Operazione |
|---|---|---|---|
| scripts/linuxOS-run.sh | terminale/task | linux/native/cargo | chiede Release/Debug, esegue cargo run |
| scripts/macOS-run.sh | terminale/task | macos/native/cargo | chiede Release/Debug, esegue cargo run |
| scripts/windowsOS-run.ps1 | PowerShell | windows/native/cargo | chiede Release/Debug, esegue cargo run |

Non accettano percorsi CARGO_TARGET_DIR arbitrari: selezionano la directory prevista per l'host. L'Invio seleziona Release. Eseguono Cargo con --locked e non avviano un debugger.

## Script Web

| File | Chiamante | Destinazione Cargo | Output Trunk |
|---|---|---|---|
| scripts/webOS-run.sh | terminale/task Linux/macOS | {host}/web/cargo | {host}/web/dist |
| scripts/webOS-run.ps1 | PowerShell/task Windows | windows/web/cargo | windows/web/dist |

Lo script Bash riconosce Linux e macOS; su Windows si usa la versione PowerShell. Bash accetta --debug o --release; senza parametro chiede il profilo. PowerShell accetta -Profile Debug oppure -Profile Release. Le task VS Code passano già il parametro.

Entrambi richiedono cargo, rustup, Trunk 0.22.2 e il target wasm32-unknown-unknown. Usano Trunk.toml per Release e Trunk.debug.toml per Debug. Le configurazioni bloccano Cargo.lock. Avviano un server su 127.0.0.1:8080 e restano attivi fino a Ctrl+C.

## Script Android

scripts/androidOS-run.sh è previsto per Kubuntu/Linux. Non è un semplice comando Cargo: chiede profilo e destinazione, seleziona emulatore o dispositivo, determina l'ABI, compila, installa e avvia l'app.

Input e variabili:
- profilo: Release o Debug, scelta interattiva;
- destinazione: emulatore o dispositivo USB;
- ANDROID_HOME / ANDROID_SDK_ROOT: root dell'SDK;
- ANDROID_NDK_ROOT / NDK_HOME: NDK selezionato esplicitamente; se assenti usa la versione stabile r30 (30.0.16248370) e fallisce se non è installata;
- ANDROID_JAVA_HOME: JDK 17;
- ANDROID_AVD_NAME: AVD alternativo al default Medium_Phone_API_37.0;
- CARGO_APK_RELEASE_KEYSTORE e relativa password: override della chiave locale di sviluppo.

Prerequisiti: cargo-apk2 1.5.0 (versione verificata dallo script), JDK 17 completo, SDK/NDK, adb, emulator, keytool e target Rust corrispondente all'ABI del dispositivo.

Effetti:
- può avviare l'emulatore e attende il completamento del boot;
- può creare una chiave di firma di sviluppo in ~/.android/debug.keystore se si sceglie Release e non è stata fornita un'altra chiave;
- installa e avvia il package com.dave2k.ciaogui;
- raccoglie logcat in caso di mancato avvio.

Non cancella la directory apk degli artefatti Cargo, non azzera il buffer logcat e non arresta preventivamente l'app esistente. La destinazione Cargo è linux/android/cargo.

## Script iOS

scripts/iOS-run.sh è previsto per macOS. Accetta la variabile CIAO_IOS_PROFILE=Debug oppure Release; senza variabile chiede il profilo. Chiede inoltre simulatore o iPhone fisico e poi il dispositivo specifico.

Prerequisiti: Xcode completo, xcodebuild, xcrun, XcodeGen, Python 3, OpenSSL, Rust e target iOS richiesto. Per installare su iOS 15/16 in Release serve ios-deploy; per iOS 17+ lo script usa devicectl.

Effetti:
- rigenera sempre apps/native/ios/Ciao-GUI.xcodeproj da project.yml con XcodeGen;
- esegue ensure_debug_scheme.py per scrivere lo scheme Debug condiviso nel progetto generato;
- può avviare un simulatore;
- chiama xcodebuild usando macos/ios/xcode come DerivedData e macos/ios/cargo per Cargo;
- Debug apre Xcode per avvio e breakpoint con LLDB;
- Release installa il bundle .app sul simulatore o sul dispositivo selezionato; lo script non avvia l'app sul dispositivo fisico.

Crea file temporanei per la lista dispositivi e una directory di staging sotto /tmp per installare un bundle prodotto su volume esterno. Il trap finale rimuove soltanto i file temporanei creati dallo stesso script. Non pulisce DerivedData o le cache Cargo. Non riutilizza un vecchio progetto Xcode se XcodeGen manca: in quel caso fallisce.

## Helper iOS richiamato da Xcode

apps/native/ios/build_for_ios_with_cargo.bash è invocato dalla fase postCompile definita in apps/native/ios/project.yml. Non deve essere lanciato come script generale dall'utente.

Xcode gli fornisce CONFIGURATION, PLATFORM_NAME, ARCHS, TARGET_BUILD_DIR ed EXECUTABLE_PATH. L'helper:
1. controlla il contesto Xcode e macos/ios/cargo;
2. determina il target Rust per simulatore o dispositivo e l'architettura host;
3. richiede che il target sia già installato;
4. esegue cargo build per ciao-gui-native;
5. copia o unisce con lipo l'eseguibile nella posizione prevista da Xcode.

Non installa target Rust e non crea una cache alternativa.

## Helper dello scheme

apps/native/ios/ensure_debug_scheme.py viene eseguito da iOS-run.sh dopo la generazione del progetto. Legge il target dal project.pbxproj generato e scrive Ciao-GUI.xcscheme sotto xcshareddata/xcschemes. Il file appartiene al progetto generato ignorato da Git.

## File eliminati

Gli script scripts/prepare-build.sh e scripts/prepare-build.ps1 sono stati rimossi. Creavano il vecchio schema piatto con directory cargo, linux, macos, windows, web, android e ios, che non isolava correttamente gli output Web e non rappresenta più il layout operativo.

Non richiamare le loro copie presenti in backup o in vecchie istruzioni.
