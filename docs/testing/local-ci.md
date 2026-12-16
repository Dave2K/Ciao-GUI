# Build, test e CI locale

La CI ordinaria del **Progetto ZERO** viene eseguita localmente, negli ambienti reali di ciascun target. Questo evita dipendenza dalla disponibilità/quote di runner remoti e consente di usare direttamente toolchain, SDK, cache, filesystem e dispositivi che verranno usati nello sviluppo. I risultati sono più facili da diagnosticare e riprodurre.

Una verifica locale certifica soltanto l'ambiente e i target effettivamente eseguiti. Per dichiarare superata la matrice multipiattaforma, registrare separatamente ogni target.

## 1. Directory degli artefatti

La radice unica è `../Ciao-GUI-build`, condivisa tramite SMB. Non creare radici locali alternative.

```text
Ciao-GUI-build/
├── cargo/          # Cargo diretto e Rust Analyzer
├── linux/          # Native Linux
├── windows/        # Native Windows
├── macos/          # Native macOS
├── web/            # WebAssembly e output Trunk
├── android/        # Android
├── ios/
│   ├── cargo/      # Rust per iOS
│   └── xcode/      # DerivedData Xcode
└── ci/
    ├── cargo/      # cache CI locale Linux separata
    └── web-dist/   # output Trunk CI
```

Gli script e le task VS Code impostano `CARGO_TARGET_DIR` per il target. Evitare build simultanee nella stessa sottocartella.

## 2. Suite comune Rust

Da qualsiasi sistema con toolchain Rust pronta:

```sh
cargo test --locked --workspace
```

Per controlli statici e compilazione senza avviare l'interfaccia:

```sh
cargo check --locked --workspace
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets -- -D warnings
```

Eseguire i controlli statici solo se fanno parte dei criteri concordati per la revisione corrente; non confondere `check` con una build Release completa.

## 3. Linux + WebAssembly

Lo script `scripts/ci-local.sh` riproduce il job Linux/WebAssembly di riferimento: test workspace, build Native Linux Release, build WebAssembly Release e packaging Trunk Release. Controlla prerequisiti e versione Trunk; non installa pacchetti e non cancella cache.

Prerequisiti: dipendenze native Linux in [Setup Linux](../setup/linux.md), Rust stable, target `wasm32-unknown-unknown`, Trunk 0.22.2.

```sh
bash scripts/ci-local.sh
```

Output isolati in `Ciao-GUI-build/ci`. Lo script non verifica Windows, macOS, Android o iOS.

## 4. Native desktop

Eseguire la build sul sistema operativo corrispondente:

### Linux

```sh
CARGO_TARGET_DIR="../Ciao-GUI-build/linux" cargo build --locked --release -p ciao-gui-native
``

### Windows PowerShell

```powershell
$env:CARGO_TARGET_DIR = "..\Ciao-GUI-build\windows"
cargo build --locked --release -p ciao-gui-native
``

### macOS

```sh
CARGO_TARGET_DIR="../Ciao-GUI-build/macos" cargo build --locked --release -p ciao-gui-native
``

Per verificare anche l'avvio Debug/Release, usare gli script `scripts/linuxOS-run.sh`, `scripts/windowsOS-run.ps1` e `scripts/macOS-run.sh`. Le guide di prerequisiti sono in [Setup](../setup/README.md).

## 5. WebAssembly

```sh
rustup target add wasm32-unknown-unknown
cargo build --locked --release -p ciao-gui-web --target wasm32-unknown-unknown
``

Packaging Release, dalla directory `apps/web`:

```sh
trunk build --release
``

Per avvio e test manuale usare `bash scripts/webOS-run.sh`; la guida [Web](../setup/web.md) descrive il debug DWARF.

## 6. Android

Eseguire su Linux o macOS con JDK 17, SDK platform 37.0, build-tools 37.0.0, NDK 27.2.12479018 e target Rust Android. Per riprodurre la build Release del job di riferimento, da `apps/native`:

```sh
cargo apk2 build --release --target aarch64-linux-android --lib
``

La build di riferimento crea un keystore temporaneo per il packaging CI. Per testare installazione e avvio su emulatore/dispositivo usare `bash scripts/androidOS-run.sh`, che usa la chiave di sviluppo locale e rileva l'ABI. Queste sono due verifiche distinte: build APK e prova runtime.

## 7. iOS

Eseguire su macOS con Xcode e XcodeGen. Prima generare il progetto:

```sh
cd apps/native/ios
xcodegen generate --spec project.yml
``

Build Release per simulatore:

```sh
xcodebuild -project Ciao-GUI.xcodeproj -scheme Ciao-GUI -configuration Release -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO build
``

Build Release per dispositivo (senza firma):

```sh
xcodebuild -project Ciao-GUI.xcodeproj -scheme Ciao-GUI -configuration Release -sdk iphoneos -destination 'generic/platform=iOS' CODE_SIGNING_ALLOWED=NO build
``

Per verificare installazione/avvio e Debug, usare `bash scripts/iOS-run.sh` e seguire [Setup iOS](../setup/ios.md). La build senza firma non certifica provisioning, firma o funzionamento su iPhone fisico.

## 8. Matrice di verifica

Registrare ogni esecuzione con data, commit, OS/versioni, comando, esito e log:

| Target | Build Release | Build Debug / avvio | Interazione manuale |
|---|---|---|---|
| Linux desktop | Da eseguire su Linux | Script Linux | Da verificare |
| Windows desktop | Da eseguire su Windows | Script Windows | Da verificare |
| macOS desktop | Da eseguire su macOS | Script macOS | Da verificare |
| Web | WASM + Trunk | Trunk Debug/DWARF | Browser desktop e mobile |
| Android | APK Release | Script Debug/Release | Emulatore e dispositivo disponibile |
| iOS Simulator | xcodebuild | Script + Xcode | Simulatore |
| iOS device | xcodebuild senza firma | Xcode + signing | iPhone fisico, se disponibile |

La verifica interattiva To Do desktop/mobile è distinta dalla CI automatica e deve essere registrata con i flussi provati: creazione, selezione, espansione, completamento/riapertura, eliminazione/conferma, duplicati, persistenza, import/export.

## 9. Registrazione esiti

Per ogni ciclo aggiungere una voce nel registro di lavoro con:

- data e ora;
- branch e commit esatti;
- sistema operativo e versione;
- versioni Rust/Cargo, SDK/NDK/Xcode/Trunk pertinenti;
- comando eseguito;
- esito (PASS/FAIL/BLOCKED/NOT RUN);
- messaggio d'errore/log essenziale;
- eventuale issue e prossimo passo.

Non scrivere “CI multipiattaforma superata” se sono stati eseguiti soltanto i job Linux. I target non disponibili vanno marcati **NOT RUN**, non PASS.

## 10. GitHub Actions

La normale verifica del Progetto ZERO è locale. Il workflow GitHub, se mantenuto, è soltanto un percorso manuale/fallback e non sostituisce la matrice locale: i runner remoti possono differire dall'ambiente di sviluppo e non consentono la stessa diagnosi diretta su SMB, VM, SDK e dispositivi.
