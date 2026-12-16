# Setup macOS

## Prerequisiti

- macOS supportato dalla versione di Xcode installata.
- Xcode e relativi Command Line Tools; licenza accettata e toolchain selezionata.
- Rust stable tramite rustup.
- Homebrew consigliato per gli strumenti aggiuntivi.
- XcodeGen per generare il progetto iOS.
- Per iOS su dispositivo reale: account/team Apple, pairing, provisioning e firma configurati in Xcode.

Verificare l'architettura del Mac (Apple Silicon o Intel): alcune dipendenze grafiche, in particolare Skia per iOS, possono richiedere compilazione dai sorgenti su Intel.

## Verifica

```sh
sw_vers
xcodebuild -version
xcode-select -p
rustc --version
cargo --version
xcodegen --version
```

## macOS desktop

```sh
bash scripts/macOS-run.sh
```

## iOS

Seguire la guida [iOS](ios.md). Lo script `scripts/iOS-run.sh` richiede Xcode, XcodeGen (se il progetto non è già generato), Python 3 e OpenSSL. Per iPhone fisici può servire anche `ios-deploy` sui dispositivi iOS 15/16; iOS 17+ usa CoreDevice/devicectl.
