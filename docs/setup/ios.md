# Setup iOS

## Prerequisiti

- macOS e Xcode installato/configurato.
- Rust stable tramite rustup.
- XcodeGen; se non disponibile, deve esistere già il progetto Xcode generato.
- Python 3 e OpenSSL.
- Target Rust iOS installati dallo script quando necessari.
- Simulatore iOS disponibile oppure iPhone collegato, sbloccato e autorizzato.
- Per un dispositivo fisico: Team ID Apple valido, signing/provisioning e account configurati in Xcode.
- Per iOS 15/16 su dispositivo fisico in Release: `ios-deploy`; iOS 17+ usa `devicectl`.

## Verifica

```sh
xcodebuild -version
xcodegen --version
xcrun simctl list devices available
xcrun xcdevice list
python3 --version
openssl version
```

## Build, installazione e avvio

```sh
bash scripts/iOS-run.sh
```

Scegliere Debug o Release e poi simulatore o iPhone. In Debug lo script prepara la build e apre Xcode: selezionare lo scheme Ciao-GUI e premere Run. In Release lo script installa e avvia l'app sul simulatore/dispositivo secondo la versione iOS.

### Note

- Deployment target dichiarato: iOS 15.0.
- Il debug e i breakpoint sono gestiti da Xcode/LLDB, non da CodeLLDB in VS Code.
- Su Mac Intel il renderer iOS usa Skia; se non è disponibile un binario precompilato possono servire Clang, Python 3 e Ninja per la compilazione dai sorgenti.
- La firma di produzione e la distribuzione non fanno parte della semplice build CI.
