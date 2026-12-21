# Piattaforme e ambienti di esecuzione

**Scopo:** indicare quale host sviluppa ciascun target, quali script ufficiali usare, dove trovare i prerequisiti e quali differenze non vanno confuse. I comandi completi e i requisiti versionati restano nelle guide specialistiche collegate: questa mappa non li duplica.

## Matrice host e target

| Host di sviluppo | Target / attività | Script ufficiali |
|---|---|---|
| Kubuntu/Linux | Native desktop | scripts/run/run-linuxOS.sh |
| Kubuntu/Linux | Web client e backend Google Drive locale | scripts/run/run-webOS.sh |
| Kubuntu/Linux | Native Android: build, installazione e avvio | scripts/run/run-androidOS.sh |
| Windows VM | Native desktop | scripts/run/windowsOS-run.ps1 |
| Windows VM | Web client e backend Google Drive locale | scripts/run/webOS-run.ps1 |
| macOS VM | Native desktop | scripts/run/run-macOS.sh |
| macOS VM | Web client | scripts/run/run-webOS.sh |
| macOS VM | Native iOS: build, installazione e apertura Xcode per Debug | scripts/run/run-iOS.sh |

Android viene compilato sull'host Linux indicato; iOS viene compilato su macOS con Xcode. Non spostare le rispettive responsabilità sulla VM Windows.

## Regole comuni

Kubuntu/Linux, Windows e macOS hanno ciascuno un clone Git locale indipendente della repository `Dave2K/Ciao-GUI`. Tutti usano il remote GitHub e il branch operativo `da-sistemare`; le modifiche passano da commit, push e pull. Non condividere la working tree o la directory `build/` tramite SMB o mount.

1. Aprire in VS Code la root del repository, non una sottocartella e non `build/`.
2. Dopo un clone o la ricreazione della directory build eseguire setup-build.sh oppure setup-build.ps1 in base all'host.
3. Usare gli script ufficiali: impostano il profilo, il target e la directory di output corretti.
4. Le cache e i risultati sono collocati nella directory sorella build, separata per target. Linux, Windows e macOS hanno directory Native indipendenti; Android e iOS sono target autonomi; soltanto Web è sotto il sistema host.

Riferimenti dettagliati: [Build e avvio](../development/build-and-run.md), [Toolchain e dipendenze](../development/toolchains.md), [Script](../development/scripts.md), [Artefatti di build](../development/build-artifacts.md), [Ambienti di sviluppo](../development/environments.md).

## Kubuntu / Linux

Kubuntu è l'host previsto per il Native desktop Linux e per la build Android. È anche uno degli host previsti per il client Web con backend Google Drive locale.

- Native desktop: bash scripts/run/run-linuxOS.sh; selezionare Debug o Release.
- Web: bash scripts/run/run-webOS.sh; Trunk serve il frontend su 127.0.0.1:8080; il backend Google Drive usa 127.0.0.1:8081.
- Android: bash scripts/run/run-androidOS.sh; scegliere profilo e destinazione, quindi emulatore o dispositivo USB.
- Configurazione OAuth Desktop: bash scripts/configure/google-drive/configure-google-drive-linux.sh.
- Configurazione OAuth Web: bash scripts/configure/google-drive/configure-google-drive-web-linux.sh.

Le dipendenze desktop includono compiler/build essentials, librerie X11/Wayland e integrazione XDG Desktop Portal per il file picker. Per Android occorrono SDK, NDK, JDK 17 e i target Rust per le ABI scelte. Le versioni e le variabili d'ambiente sono in [Toolchain e dipendenze](../development/toolchains.md).

**Stato da non sovrastimare:** la guida Google Drive segnala ancora da completare il collaudo end-to-end del backend Web su Kubuntu. La presenza dello script non dimostra l'esito positivo di OAuth e trasferimenti.

## Windows VM

Windows è previsto per Native desktop e Web. Gli script Windows sono PowerShell 5.1+ e usano toolchain Rust MSVC.

- Native desktop: scripts/run/windowsOS-run.ps1.
- Web: scripts/run/webOS-run.ps1; Debug con il parametro Profile Debug.
- Configurazione OAuth Desktop: scripts/configure/google-drive/configure-google-drive-windows.ps1.
- Configurazione OAuth Web: scripts/configure/google-drive/configure-google-drive-web-windows.ps1.

La Web avvia Trunk sulla porta 8080 e il backend sulla 8081; lo script Windows controlla l'endpoint health del backend e registra i log dedicati in build/windows/web/. Il collaudo Web Windows è stato confermato il 18 dicembre 2026.

**Attenzione:** il helper OAuth Desktop Windows ha un problema ACL Set-Acl ancora aperto. Non confonderlo con il helper OAuth Web Windows, il cui esito è stato registrato separatamente come positivo. La voce canonica è in [Problemi noti](../operations/known-issues.md).

La VM Windows usa il proprio clone Git locale indipendente. Sincronizzare le modifiche con gli altri host tramite il remote GitHub e il branch `da-sistemare`.

## macOS VM

macOS è previsto per Native desktop, client Web e build iOS.

- Native desktop: bash scripts/run/run-macOS.sh.
- Web: bash scripts/run/run-webOS.sh; il client CSR può essere servito da Trunk. Il backend Google Drive Web non è da considerare collaudato/supportato su macOS in questa configurazione.
- iOS: bash scripts/run/run-iOS.sh; lo script chiede profilo e destinazione.
- Configurazione OAuth Desktop: bash scripts/configure/google-drive/configure-google-drive-macos.sh.
- Configurazione OAuth iOS: bash scripts/configure/google-drive/configure-google-drive-ios-macos.sh.

Per iOS è necessario Xcode completo, XcodeGen e target Rust coerente con simulatore o dispositivo fisico. Il file sources/apps/native/ios/build_for_ios_with_cargo.bash viene richiamato dalla fase Xcode: non eseguirlo manualmente. Debug continua in Xcode/LLDB; Release installa il target selezionato.

Su macOS Native Google Drive durante Import/Export è stata osservata una richiesta password di sistema in Debug e Release. La causa non è stata dimostrata e resta aperta; non disabilitare le protezioni del Portachiavi. Vedi [Problemi noti](../operations/known-issues.md).

La VM macOS usa il proprio clone Git locale indipendente e la propria directory `build/`; Native macOS è sotto `build/macos/` e iOS sotto `build/ios/`.

## Android

Android è un target dell'app Native Slint, non un package UI separato. La build si esegue su Kubuntu/Linux e compila una libreria Rust che viene inclusa nell'APK tramite Gradle.

- Script: bash scripts/run/run-androidOS.sh.
- Prerequisiti: Android SDK, Platform Tools/ADB, NDK e JDK 17.
- Rust: installare il target corrispondente all'ABI del dispositivo/emulatore.
- OAuth: usa Google Play Services AuthorizationClient, package com.dave2k.ciaogui e fingerprint del certificato configurata in Google Cloud; non usare i file Client ID/Secret Desktop o Web.
- Diagnostica: logcat; il tag nativo dell'app è Ciao-GUI.

Lo script può creare un debug keystore locale per una build Release di sviluppo se non viene specificata una chiave personalizzata. Non è una chiave di distribuzione Play Store. Per la conservazione delle chiavi e la firma consultare [Backup e recupero](../operations/backup-and-recovery.md).

Il rinnovo del token dopo HTTP 401 è tracciato in [Problemi noti](../operations/known-issues.md); la selezione dell'account e il recupero del token sono verifiche distinte.

## iOS

iOS è un target Native compilato esclusivamente su macOS tramite Xcode.

- Script: bash scripts/run/run-iOS.sh.
- Destinazione: simulatore oppure iPhone collegato.
- Debug: lo script apre Xcode; breakpoint e LLDB sono gestiti da Xcode.
- Release: build e installazione sul target selezionato; non presume l'avvio automatico su dispositivo.
- Firma: necessaria per iPhone fisico; il simulatore non richiede un'identità personale.
- OAuth: client iOS distinto, ASWebAuthenticationSession, PKCE e Keychain. Non usa un Client Secret Desktop.

Il codice iOS è stato incluso nel repository tramite PR #10 (riferimento storico). Il flusso completo Google Drive su dispositivo (consenso, callback, PKCE, persistenza del token e trasferimenti) resta da collaudare end-to-end; vedere [Prima integrazione Google Drive](../development/google-drive-proof-of-concept.md).

## Web

La UI Web è un client CSR Leptos compilato in WebAssembly da Trunk. Il rendering delle schermate non richiede un server applicativo Rust; le funzioni Google Drive richiedono invece il processo host ciao-gui-web-server.

- Frontend Trunk: 127.0.0.1:8080.
- Backend Google Drive locale: 127.0.0.1:8081.
- Host con script di backend previsti: Kubuntu/Linux e Windows.
- Configurazione OAuth Web: Client ID e Client Secret distinti dalle credenziali Native Desktop; i file restano sul sistema host.
- Il backend custodisce il refresh token nel portachiavi e comunica con Google; il browser non riceve Client Secret o refresh token.
- macOS può servire il frontend secondo lo script Web, ma il backend Google Drive non è ancora documentato come host collaudato.

Il client usa IndexedDB per la persistenza locale. L'importazione/esportazione Cloud è esplicita: non costituisce sincronizzazione automatica.

Non sono ancora implementate come funzionalità di prodotto la distribuzione PWA o la pubblicazione su GitHub Pages; entrambe sono obiettivi da valutare. Una pubblicazione statica richiede un backend remoto HTTPS separato, non l'endpoint loopback locale.

## Verifica e dichiarazione di supporto

Non dichiarare una piattaforma completamente verificata solo perché compila. Registrare separatamente: build, installazione, avvio, flusso applicativo provato, dispositivo/OS, profilo e data. I casi aperti sono nel registro canonico [Problemi noti e debito tecnico](../operations/known-issues.md).
