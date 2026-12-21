# Toolchain — iOS

**Host:** macOS con Xcode completo. Le sole Command Line Tools non sono sufficienti: servono `xcodebuild`, `xcrun`, Simulator e gli strumenti di gestione dei dispositivi.

## Xcode e compatibilità

Il progetto dichiara deployment target iOS 15.0. La versione Xcode va scelta anche in base alla versione iOS del dispositivo fisico e alla matrice Apple Device Support. Il deployment target non garantisce da solo che ogni Xcode possa installare/debuggare un dispositivo con iOS meno recente.

Dopo l'installazione:

```bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
xcodebuild -version
xcode-select -p
xcrun simctl list devices available
```

Aprire Xcode almeno una volta e completare l'installazione dei componenti e dei runtime Simulator richiesti.

## Target Rust

| Destinazione | Target Rust |
|---|---|
| iPhone/iPad fisico | `aarch64-apple-ios` |
| Simulatore su Mac Intel | `x86_64-apple-ios` |
| Simulatore su Apple Silicon | `aarch64-apple-ios-sim` |

La VM macOS Intel usa `x86_64-apple-ios` per il simulatore. Installare il target per la destinazione effettiva.

## Strumenti aggiuntivi

Servono XcodeGen, Python 3 e OpenSSL. XcodeGen genera il progetto da `sources/apps/native/ios/project.yml`; lo script rigenera il progetto prima della build.

Per Release su dispositivi iOS 15/16 è necessario `ios-deploy`; per iOS 17 e successivi viene usato `xcrun devicectl`. La firma su iPhone/iPad fisico richiede un Team selezionato in Xcode; il simulatore non richiede una firma personale.

## Riferimenti

- [Apple — Xcode SDKs and system requirements](https://developer.apple.com/xcode/system-requirements/)
- [XcodeGen Project Spec](https://yonaskolb.github.io/XcodeGen/Docs/ProjectSpec.html)
- [Homebrew — XcodeGen](https://formulae.brew.sh/formula/xcodegen)

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — prerequisiti iOS estratti dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
