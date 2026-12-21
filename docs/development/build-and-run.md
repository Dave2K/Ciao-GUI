# Build e avvio

**Ambito:** procedure operative attualmente implementate per Native desktop, Web, Android e iOS.  
**Fonti di verità:** script in scripts/, manifest Cargo, configurazioni Trunk, progetto Xcode e task VS Code.

Questa guida descrive come compilare e avviare le applicazioni. Per i test automatizzati e le verifiche manuali consultare [Test e verifiche locali](testing.md).

## 1. Prerequisiti e preparazione

Prima di una build:
1. aprire la root del repository Ciao-GUI sul sistema previsto;
2. verificare che il clone locale sia la repository `Dave2K/Ciao-GUI` e che il branch sia `da-sistemare`;
3. installare la toolchain richiesta per la piattaforma secondo [Toolchain e dipendenze](toolchains.md);
4. creare la struttura esterna build dopo un clone iniziale o una sua ricreazione.

Kubuntu/macOS:

~~~bash
bash scripts/setup/setup-build.sh
~~~

Windows PowerShell:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup/setup-build.ps1
~~~

La preparazione è idempotente e non cancella cache o output esistenti. Non va ripetuta dopo ogni pull.

## 2. Directory di output

Ogni piattaforma e componente usa un proprio output Cargo:

| Build | Directory Cargo | Log | Artefatti |
|---|---|---|---|
| Native Linux | `build/linux/native/cargo` | `build/linux/native/logs/{debug,release}` | eventuali bundle in `native/artifacts` |
| Native macOS | `build/macos/native/cargo` | `build/macos/native/logs/{debug,release}` | `native/artifacts/app` |
| Native Windows | `build/windows/native/cargo` | `build/windows/native/logs/{debug,release}` | `native/artifacts` |
| Web Linux/macOS/Windows | `build/<host>/web/cargo` | `web/logs/{debug,release}` | `web/artifacts/dist` |
| Android | `build/android/cargo` | `build/android/logs/{debug,release}` | APK/JNI in `build/android/artifacts` |
| iOS | `build/ios/cargo` | `build/ios/logs/{debug,release}` | app/archive/IPA in `build/ios/artifacts` |

Cargo crea autonomamente le sottodirectory `debug/`, `release/` e quelle dei target Rust. Non si duplica il profilo nel nome del target directory. Le directory di ogni host sono indipendenti; non copiare cache o binari tra host.

La struttura completa è documentata in [Struttura degli artefatti](build-artifacts.md).

## 3. Native desktop

Il package Cargo resta ciao-gui-native; il target eseguibile desktop si chiama ciao-gui, distinto dalla libreria ciao_gui_native per evitare collisioni nei simboli di debug PDB su Windows. Gli script desktop usano Cargo con --locked e scelgono la directory di output del sistema corrente.

### Kubuntu / Linux

Dalla root del repository:

~~~bash
bash scripts/run/run-linuxOS.sh
~~~

Lo script chiede il profilo:
- Release (predefinito): compilazione ottimizzata;
- Debug: compilazione con simboli e senza ottimizzazioni Release.

La task VS Code Ciao-GUI: run desktop Release oppure Ciao-GUI: run desktop Debug usa `scripts/build/linux-native-cargo.sh`: stdout e stderr di Cargo vengono registrati in `build/linux/native/logs/{debug,release}/cargo-build.log` e restano visibili nel terminale. Lo stesso helper è usato dalla build `run-linuxOS.sh` e dalla build Debug preparatoria di CodeLLDB. Il log è cumulativo.

### Windows

Aprire PowerShell nella root:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/windowsOS-run.ps1
~~~

Lo script chiede Release o Debug; Invio seleziona Release. Il terminale deve essere configurato per MSVC e deve poter individuare il linker e le librerie del Windows SDK.

Le task VS Code Ciao-GUI: run desktop Release e Ciao-GUI: run desktop Debug selezionano direttamente il profilo e usano build/<host>/native/cargo.

### macOS

Dalla root del repository:

~~~bash
bash scripts/run/run-macOS.sh
~~~

Lo script chiede Release o Debug; Invio seleziona Release. L'output è separato in build/<host>/native/cargo.

### Debug desktop con CodeLLDB

Per avviare il debugger:
1. aprire Run and Debug in VS Code;
2. selezionare Ciao-GUI: Debug desktop (CodeLLDB);
3. premere F5.

La configurazione esegue prima la task nascosta Ciao-GUI: build desktop Debug, quindi avvia il binario Debug dell'host collegando CodeLLDB. La directory di lavoro è la root del repository.

La build Debug da sola non equivale a un avvio sotto debugger. Per una normale esecuzione senza debugger usare la task run desktop Debug.

## 4. Web

L'applicazione Web usa Leptos in modalità CSR e viene assemblata da Trunk. Il server di sviluppo ascolta su:

~~~text
http://127.0.0.1:8080
~~~

Il server resta attivo fino all'interruzione della task o del processo con Ctrl+C. Non viene aperta automaticamente una finestra del browser dallo script.

### Kubuntu e macOS

Debug:

~~~bash
bash scripts/run/run-webOS.sh --debug
~~~

Release:

~~~bash
bash scripts/run/run-webOS.sh --release
~~~

Senza parametro lo script propone una scelta interattiva, con Release come predefinito. Il Debug usa Trunk.debug.toml e conserva i simboli DWARF; Release usa Trunk.toml.

### Windows

Debug:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1 -Profile Debug
~~~

Release:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/webOS-run.ps1 -Profile Release
~~~

Lo script PowerShell usa Release se non viene specificato -Profile.

### Task VS Code e debug Web

Le task Ciao-GUI: serve Web Debug e Ciao-GUI: serve Web Release avviano il server in background. Per i breakpoint WebAssembly:
1. selezionare Ciao-GUI: Debug Web (Chrome + DWARF) in Run and Debug;
2. premere F5;
3. attendere l'avvio di Trunk e la connessione di Chrome.

La configurazione abilita DWARF e usa come webRoot sources/apps/web. Per accedere manualmente all'applicazione aprire l'URL locale sopra indicato.

Non avviare contemporaneamente due server che tentano di usare la stessa porta 8080. Interrompere la task background quando il test Web è concluso.

## 5. Android su Kubuntu/Linux

La procedura Android ufficiale è scripts/run/run-androidOS.sh. Da Kubuntu:

~~~bash
bash scripts/run/run-androidOS.sh
~~~

La procedura:
1. chiede Release o Debug, con Release predefinito;
2. individua Android SDK e NDK e richiede JDK 17;
3. scarica e verifica Gradle 9.3.1 in build e controlla JDK 17;
4. chiede emulatore o dispositivo USB;
5. se non trova un emulatore già attivo, tenta di avviare l'AVD configurato;
6. legge l'ABI del dispositivo e seleziona il target Rust corrispondente;
7. compila la libreria Rust con il linker NDK e Gradle genera l'APK con Google Play Services;
8. installa e avvia com.dave2k.ciaogui, verifica che il processo resti attivo e raccoglie logcat se l'avvio fallisce.

### Emulatore

Lo script usa come nome AVD predefinito Medium_Phone_API_37.0. È possibile sostituirlo impostando ANDROID_AVD_NAME prima di eseguire lo script. Lo script non crea AVD: l'emulatore selezionato deve essere già stato creato tramite Android Virtual Device Manager.

Se è già collegato un emulatore tramite ADB, lo script riutilizza l'emulatore attivo. Con più dispositivi disponibili propone una scelta.

### Dispositivo fisico

Collegare e autorizzare il dispositivo USB, quindi verificare che ADB lo riporti nello stato device. La procedura seleziona l'ABI principale e richiede il corrispondente target Rust installato.

### Profili e firma

- Debug usa il profilo Cargo predefinito.
- Release usa --release.
- Se Release non riceve un keystore esplicito tramite CARGO_APK_RELEASE_KEYSTORE, lo script usa build/android/cache/signing/debug.keystore con credenziali note di sviluppo. Se trova il vecchio ~/.android/debug.keystore e il nuovo file non esiste, ne copia il contenuto per mantenere la continuità della firma, senza cancellare l'originale. La directory è protetta con permessi 700 e il keystore con permessi 600.

Il keystore automatico è destinato a installazioni locali di test. Non è una chiave di distribuzione e non deve essere usato per pubblicare l'app. Non inserire password o keystore personali nel repository.

Variabili principali:
- ANDROID_HOME / ANDROID_SDK_ROOT: directory SDK;
- ANDROID_NDK_ROOT / NDK_HOME: NDK scelto;
- ANDROID_JAVA_HOME: JDK 17 alternativo;
- ANDROID_AVD_NAME: AVD da avviare se necessario;
- CARGO_APK_RELEASE_KEYSTORE e CARGO_APK_RELEASE_KEYSTORE_PASSWORD: firma Release locale alternativa.

La task VS Code Ciao-GUI: Android (Kubuntu) richiama lo stesso script. Il progetto Gradle è in sources/apps/native/android; gli output Cargo, Gradle, JNI e le cache restano in build. Android non è previsto nelle VM Windows/macOS.

## 6. iOS su macOS

La procedura ufficiale è scripts/run/run-iOS.sh:

~~~bash
bash scripts/run/run-iOS.sh
~~~

Richiede Xcode completo, XcodeGen, Python 3 e OpenSSL. Il progetto Xcode generato non è la fonte di configurazione: lo script rigenera Ciao-GUI.xcodeproj dal file sources/apps/native/ios/project.yml e prepara lo scheme Debug condiviso.

### Profili

Senza la variabile CIAO_IOS_PROFILE lo script chiede:
- Release (predefinito);
- Debug.

Le task VS Code fissano il profilo:
- Ciao-GUI: iOS Debug (script + Xcode);
- Ciao-GUI: iOS Release (script).

### Simulatore

Lo script elenca i simulatori disponibili, consente la selezione e avvia il simulatore scelto se non è già Booted. Attende il completamento del boot e poi usa Xcode per compilare.

- Debug: apre il progetto in Xcode. Selezionare lo scheme Ciao-GUI (Debug) e premere Run per avviare l'app con LLDB.
- Release: installa il bundle nel simulatore e apre Simulator; non avvia automaticamente l'app.

### iPhone fisico

L'iPhone deve essere collegato alla VM macOS, sbloccato e autorizzato. La firma richiede un Team di sviluppo selezionato in Xcode e un provisioning profile compatibile con bundle identifier e dispositivo.

- Debug: Xcode compila e apre il progetto; l'avvio e i breakpoint avvengono tramite Run in Xcode/LLDB.
- Release: lo script installa l'app ma non la avvia.

Per dispositivi iOS 15/16 la procedura Release richiede ios-deploy. Per iOS 17 e successivi usa devicectl. Il deployment target del progetto è iOS 15.0, ma la compatibilità effettiva di installazione/debug dipende anche dalla versione Xcode e dal supporto dispositivo incluso in Xcode; vedere [Toolchain e dipendenze](toolchains.md).

### Build helper iOS

sources/apps/native/ios/build_for_ios_with_cargo.bash è richiamato dalla fase postCompile di Xcode. Non eseguirlo manualmente. Xcode gli passa configurazione, piattaforma, architetture e percorsi di output; l'helper traduce l'architettura in target Rust, esegue Cargo e colloca l'eseguibile nel bundle.

Il progetto Xcode generato è build/ios/xcode/project/Ciao-GUI.xcodeproj; DerivedData è build/ios/xcode/DerivedData; la staging temporanea e Cargo restano sotto build/ios. Il target iOS è indipendente da macOS e nessun progetto Xcode generato viene scritto dentro sources/apps/native/ios. Per una Release su iPhone fisico lo script esegue anche l'azione Archive ed esporta il pacchetto di sviluppo: l'archivio `.xcarchive` viene conservato in `build/ios/artifacts/archive/`, mentre il file `.ipa` viene esportato in una sottocartella con timestamp di `build/ios/artifacts/ipa/`. La build per simulatore e la build Debug non producono un IPA. La cartella staging usata per l'installazione viene rimossa al termine.

## 7. Log diagnostici Native

Il logger nativo invia i messaggi a stderr e, quando possibile, crea un file distinto per ogni avvio.

Gli script desktop impostano esplicitamente la directory dei log per host e profilo, ad esempio:

~~~text
build/linux/native/logs/debug/ (oppure release)
build/windows/native/logs/debug/ (oppure release)
build/macos/native/logs/debug/ (oppure release)
~~~

La variabile CIAO_GUI_LOG_DIR consente di specificare una directory diversa per il processo. Se non è possibile creare il file, il logger continua a scrivere su stderr e segnala l'avviso.

Per Android consultare logcat; lo script stampa una selezione dei messaggi pertinenti quando il processo non rimane attivo. Per iOS usare i log di Xcode/Devices and Simulators e la console LLDB durante il debug.

## 8. Regole operative

- Usare gli script ufficiali per Android e iOS: includono scelta dispositivo, controlli specifici e installazione.
- Non avviare il build helper iOS direttamente.
- Non confondere build Debug con esecuzione sotto debugger.
- Non cancellare cache Cargo o DerivedData mentre una build è in esecuzione.
- Non condividere la working tree o la directory `build/` tra host tramite SMB; ogni piattaforma compila nel proprio clone locale.
- Non considerare un'installazione iOS Release equivalente all'avvio dell'app.
- Non considerare una build riuscita come prova completa del comportamento funzionale: eseguire anche le verifiche previste in [Test e verifiche locali](testing.md).

## Documenti correlati

- [Ambienti di sviluppo](environments.md)
- [Visual Studio Code](vscode.md)
- [Toolchain e dipendenze](toolchains.md)
- [Script del repository](scripts.md)
- [Struttura degli artefatti](build-artifacts.md)
- [Test e verifiche locali](testing.md)
