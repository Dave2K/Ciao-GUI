# Build e avvio — iOS

**Host:** macOS con Xcode. **Target:** iOS Simulator o iPhone reale.

## Avvio

```bash
bash scripts/run/run-iOS.sh
```

La conversione Python è disponibile con `python3 scripts/run/run-iOS.py`, ma resta **DA TESTARE su macOS**. Fino alla verifica di parità, usare il Bash come riferimento operativo e mantenere invariate le task VS Code.

Richiede Xcode completo, XcodeGen, Python 3 e OpenSSL. Il progetto Xcode viene generato da `sources/apps/native/ios/project.yml`; il progetto generato non è la fonte di configurazione. Lo script rigenera `Ciao-GUI.xcodeproj` e prepara lo scheme Debug.

## Configurazione OAuth Google Drive

Prima del test Google Drive, configurare il Client ID OAuth di tipo iOS con `python3 scripts/configure/google-drive/configure-google-drive-ios-macos.py` (conversione Python, **DA TESTARE su macOS**) oppure usare il Bash di riferimento `bash scripts/configure/google-drive/configure-google-drive-ios-macos.sh`. Il Client Secret non è richiesto. Il file viene salvato nella directory Application Support dell'utente macOS con permessi privati. Il flusso Google Drive end-to-end resta da verificare su iPhone reale (problema K07).

La conversione Python dispone della suite isolata `python3 scripts/run/tests/test_run_ios.py -v` (23 test predisposti, **NON ESEGUITI**). Non sono state verificate build Xcode, firma, provisioning, Simulator, installazione su iPhone o export IPA.

## Profili

Senza `CIAO_IOS_PROFILE`, lo script propone Release (predefinito) o Debug. Le task VS Code sono:
- `05 RUN - iOS Debug (macOS)`;
- `06 RUN - iOS Release (macOS)`.

Entrambe sono definite soltanto nel workspace macOS.

## Simulatore

Entrambe le versioni dello script elencano i simulatori, consente la selezione e avvia quello scelto se non è già Booted.
- Debug: apre il progetto in Xcode; selezionare lo scheme `Ciao-GUI (Debug)` e premere Run per LLDB.
- Release: installa il bundle nel simulatore e apre Simulator, senza avviare automaticamente l'app.

## iPhone reale

Il dispositivo deve essere collegato alla VM macOS, sbloccato e autorizzato. La firma richiede un Team di sviluppo selezionato in Xcode e un provisioning profile compatibile.
- Debug: Xcode compila e apre il progetto; avvio e breakpoint avvengono tramite Run/LLDB.
- Release: lo script installa l'app ma non la avvia.
- Per iOS 15/16 la procedura Release richiede `ios-deploy`; per iOS 17+ usa `devicectl`.

## Build helper e output

`sources/apps/native/ios/build_for_ios_with_cargo.bash` è richiamato dalla fase postCompile di Xcode: non eseguirlo manualmente. Xcode gli passa configurazione, piattaforma, architetture e percorsi output.

Progetto generato: `build/ios/xcode/project/Ciao-GUI.xcodeproj`; DerivedData: `build/ios/xcode/DerivedData`; staging e Cargo restano sotto `build/ios/`. Solo una Release su iPhone fisico produce archive e IPA; simulatore e Debug non producono IPA.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura iOS separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Prerequisiti in [toolchain.md](toolchain.md); test in [testing.md](testing.md).
