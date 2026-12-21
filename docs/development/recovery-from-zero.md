# Ripristino completo dell'ambiente da zero

Questa guida è il runbook principale per ricostruire l'ambiente Ciao-GUI dopo la formattazione del PC host, la reinstallazione di un sistema guest o la ricreazione delle directory di lavoro.

Il percorso operativo è deliberatamente ordinato:

1. salvare i dati che Git non contiene;
2. ripristinare host, VM e rete privata;
3. ripristinare un clone Git locale indipendente su ciascun host;
4. collegare ogni clone alla stessa repository remota e sincronizzarlo tramite Git;
5. installare le toolchain necessarie su ogni host;
6. ricreare la directory locale `build`;
7. configurare VS Code;
8. verificare separatamente ogni piattaforma.

Non saltare direttamente alla build: una compilazione non può recuperare un archivio To Do, una chiave, un disco virtuale o una configurazione utente persi.

## 0. Prima di iniziare

### Se il vecchio sistema è ancora disponibile

Seguire prima [Backup e recupero dei dati locali](../operations/backup-and-recovery.md). In particolare, esportare gli archivi To Do, salvare eventuali chiavi personalizzate, conservare le configurazioni delle VM e verificare che i commit siano arrivati su GitHub.

### Cosa viene ripristinato dal repository

GitHub contiene il codice, i manifest, gli asset versionati, gli script, le task e la documentazione.

GitHub **non** ripristina:
- Kubuntu, Windows o macOS;
- le immagini e le configurazioni delle VM;
- Tailscale e le eventuali configurazioni di rete privata;
- gli archivi locali To Do;
- profili browser e IndexedDB;
- keystore, certificati, chiavi private e provisioning profile;
- impostazioni personali e variabili d'ambiente dell'utente;
- cache Cargo, output Trunk, AVD e DerivedData.

La directory build è ricreabile e non è la copia di sicurezza dei sorgenti o dei dati applicativi.

## 1. Ripristinare prima host e VM

### 1.1 Host Kubuntu

Installare e configurare Kubuntu sul PC host. Prima di procedere con il progetto verificare:
- accesso alla rete;
- account utente e permessi sulla cartella di lavoro;
- aggiornamenti e driver necessari al funzionamento del sistema;
- strumenti di virtualizzazione usati per avviare le VM;
- Tailscale, se usato per raggiungere i guest o i servizi della rete privata;
- accesso alla rete necessario per Git e per gli altri servizi usati dal progetto.

Il repository Ciao-GUI non installa né configura il sistema operativo host, la rete, il servizio Samba o il software di virtualizzazione.

### 1.2 VM Windows e macOS

Ripristinare le VM dai rispettivi backup oppure ricrearle con le procedure e i file del sistema di virtualizzazione. Nel setup corrente la VM macOS è gestita da REIMS e la VM Windows da QEMU standalone: le relative configurazioni, i dischi e gli strumenti di avvio vanno conservati separatamente dal repository Ciao-GUI.

Prima di aprire VS Code nelle VM:
- avviare il sistema guest e completare la configurazione iniziale;
- installare o ripristinare i driver/strumenti di integrazione richiesti dalla VM;
- verificare rete, clipboard e dispositivi condivisi secondo il setup della VM;
- autenticare nuovamente Tailscale, se presente nel guest;
- verificare l'accesso a GitHub e la disponibilità della directory locale scelta per il clone.

La guida del progetto non crea le VM né sostituisce le procedure di ripristino di REIMS o QEMU.

### 1.3 Preparare i cloni locali

Ogni piattaforma deve avere una propria copia locale indipendente della repository:

| Sistema | Repository |
|---|---|
| Kubuntu host | `/home/davide/My_Workspace/repos/Ciao-GUI` |
| Windows VM | `C:\Users\Davide\Desktop\repos\Ciao-GUI` |
| macOS VM | `/Volumes/My_Workspace/repos/Ciao-GUI` |

I tre percorsi indicati sono cloni locali indipendenti. Il percorso macOS `/Volumes/My_Workspace/repos/Ciao-GUI` è la root del clone macOS, non la vecchia root condivisa `/Volumes/My_Workspace/Ciao-GUI`. Non montare la working tree Kubuntu via SMB: tutti gli script ufficiali partono dalla root del clone locale del rispettivo host.

Il remote comune è `https://github.com/Dave2K/Ciao-GUI.git`; il branch operativo è `da-sistemare`. Non configurare un remote diverso per i singoli host.

Per le regole Git e la sincronizzazione dei cloni vedere [Ambienti di sviluppo](environments.md) e [Gestione dei file](file-management.md).

## 2. Installare gli strumenti di base su ciascun host

Le toolchain sono diverse. Installare solo gli strumenti necessari al sistema corrente e seguire [Toolchain e dipendenze](toolchains.md) per requisiti, versioni e collegamenti ufficiali.

| Host | Funzioni | Componenti da predisporre |
|---|---|---|
| Kubuntu | Native Linux, Web, Android | Git, dipendenze desktop Linux, Rust stable, Trunk, Android SDK/NDK/JDK 17; Gradle viene predisposto dallo script Android |
| Windows VM | Native Windows, Web | Git, Visual Studio Build Tools con C++ e Windows SDK, Rust MSVC, Trunk |
| macOS VM | Native macOS, Web, iOS | Xcode completo, Homebrew, Rust, XcodeGen, Python, OpenSSL, Trunk, target Rust iOS |

Non installare Android Studio/NDK in Windows o macOS per le build previste dal progetto. Non installare Xcode in Windows o Kubuntu: le build iOS vengono eseguite esclusivamente su macOS.

### 2.1 Kubuntu: prerequisiti iniziali

Installare i pacchetti di compilazione desktop e JDK 17:

~~~bash
sudo apt update
sudo apt install --no-install-recommends \
  build-essential pkg-config git curl \
  libx11-xcb-dev xinput libxcursor-dev libxkbcommon-x11-dev libx11-dev \
  libwayland-dev libxkbcommon-dev libfontconfig-dev \
  openjdk-17-jdk
~~~

Installare Rust tramite rustup dal sito ufficiale, quindi impostare stable, componenti e target WebAssembly:

~~~bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
~~~

Installare Android Studio oppure gli Android SDK Command-line Tools e rendere disponibile Android CLI (`android`). Lo script di aggiornamento del progetto non installa Android Studio. Se Android CLI non è presente ma esiste `sdkmanager`, lo script può usare quest'ultimo come fallback legacy.

Dopo aver reso disponibile Android CLI, verificare ANDROID_HOME e procedere con lo script di aggiornamento del repository. La configurazione Android richiesta dal progetto comprende:
- Platform API 37 dal canale Beta/Preview indicato dalla pagina ufficiale di setup SDK;
- Platform-Tools e ADB;
- Emulator e Command-line Tools;
- Build-Tools 37.0.0;
- NDK r30 30.0.16248370;
- JDK 17;
- i target Rust Android per le ABI effettivamente utilizzate (l'updater predispone ARM64 e x86_64; ARMv7 e x86 sono opzionali);
- Gradle 9.3.1 viene scaricato e verificato da `scripts/run/run-androidOS.sh` nella directory `build`.

Il manifest dichiara target API 37. La pagina ufficiale di setup SDK mostra Android Cinnamon Bun nella sezione Preview; il package path esposto da Android CLI è `platforms/android-37.0`, installato con `android sdk install --beta platforms/android-37.0`. L'updater usa questo package path e il canale Beta; se disponibile soltanto sdkmanager legacy usa `--channel=1` e il nome compatibile `platforms;android-37.0`. Non sostituire API 37 con API 36 senza modificare deliberatamente il manifest e verificare l'applicazione. NDK r30 è la linea LTS indicata nella guida toolchain.

Configurare le variabili utente, adattando il percorso del JDK se necessario:

~~~bash
export ANDROID_HOME="$HOME/Android/Sdk"
export ANDROID_SDK_ROOT="$ANDROID_HOME"
export ANDROID_NDK_ROOT="$ANDROID_HOME/ndk/30.0.16248370"
export ANDROID_JAVA_HOME="/usr/lib/jvm/java-17-openjdk-amd64"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$HOME/.cargo/bin:$PATH"
~~~

Aggiungere le righe al profilo shell scelto, senza sovrascrivere le altre impostazioni già presenti. Aprire un nuovo terminale dopo la modifica.

Creare con Android Device Manager un AVD chiamato Medium_Phone_API_37.0 oppure scegliere un nome diverso e impostare ANDROID_AVD_NAME. Lo script Android non crea l'AVD: può avviarlo solo se è già presente.

### 2.2 Windows VM: prerequisiti iniziali

Installare:
1. Git for Windows;
2. Visual Studio Build Tools o Visual Studio;
3. workload Desktop development with C++;
4. Windows SDK;
5. Rust tramite rustup con toolchain MSVC;
6. Trunk 0.22.2 e target wasm32-unknown-unknown.

Il workload C++ e Windows SDK devono essere installati prima delle build Native. Lo script update-environment.ps1 aggiorna un'installazione Visual Studio/MSVC esistente, ma **non installa il workload mancante né crea Visual Studio Build Tools da zero**.

Verificare cl.exe e link.exe da Developer PowerShell for VS. Per garantire che le task Cargo di VS Code ereditino l'ambiente MSVC, avviare VS Code da un terminale Developer PowerShell se il normale PATH utente non include il toolchain.

Comandi Rust/Web dopo aver installato rustup:

~~~powershell
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
cargo install trunk --version 0.22.2 --locked
~~~

Non installare Android SDK/NDK o Xcode nella VM Windows per il flusso di progetto previsto.

### 2.3 macOS VM: prerequisiti iniziali

Installare Xcode completo, non soltanto Command Line Tools. Per mantenere il supporto di debug a dispositivi iOS 15 usare Xcode 26.6 o una versione che Apple dichiari compatibile con quella versione del dispositivo. Xcode 26.6 richiede macOS Tahoe 26.2 o successivo e supporta il debug su dispositivi iOS 15 e successivi.

Dopo aver installato Xcode:

~~~bash
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
xcodebuild -version
xcode-select -p
xcrun simctl list devices available
~~~

Aprire Xcode almeno una volta e completare l'installazione dei componenti e dei runtime Simulator necessari.

Installare Homebrew seguendo il sito ufficiale, quindi installare gli strumenti richiesti:

~~~bash
brew install xcodegen ios-deploy
~~~

Python 3 deve essere disponibile nel PATH (verificare con python3 --version); il controllo ambiente verifica questo prerequisito. Non è necessario installare la formula Homebrew python: lo script iOS usa Python 3 per l'helper di progetto. ios-deploy è necessario per installare Release su dispositivi iOS 15/16; lo script usa devicectl per iOS 17 e successivi. Lo script di aggiornamento macOS gestisce soltanto XcodeGen e ios-deploy tramite Homebrew, ma non installa Xcode né aggiorna macOS.

Installare Rust stable, componenti, target Web e target iOS. Per la VM macOS Intel:
- fisico: aarch64-apple-ios;
- simulatore Intel: x86_64-apple-ios.

~~~bash
rustup update stable
rustup default stable
rustup component add rustfmt clippy
rustup target add wasm32-unknown-unknown
rustup target add aarch64-apple-ios x86_64-apple-ios
cargo install trunk --version 0.22.2 --locked
~~~

Su un Mac Apple Silicon, sostituire il target simulatore Intel con aarch64-apple-ios-sim. Il build helper seleziona il target simulatore in base all'architettura effettiva dell'host.

Per un iPhone fisico è necessario configurare in Xcode il Team di sviluppo e il provisioning. Il simulatore non richiede una firma personale.

## 3. Recuperare i cloni Git locali

Ripetere la procedura su ciascun host. Non condividere la working tree tra Kubuntu, Windows e macOS.

### Kubuntu

~~~bash
mkdir -p /home/davide/My_Workspace/repos
cd /home/davide/My_Workspace/repos
git clone --branch da-sistemare https://github.com/Dave2K/Ciao-GUI.git
cd Ciao-GUI
git status --short --branch
git remote -v
~~~

Se il clone Kubuntu esiste già, non clonare sopra e non cancellarlo: controllare remote, branch e stato prima di aggiornare.

### Windows e macOS

Nella directory locale scelta per ciascuna VM, eseguire il clone del branch operativo:

~~~bash
git clone --branch da-sistemare https://github.com/Dave2K/Ciao-GUI.git
~~~

Su Windows il comando può essere eseguito da PowerShell; su macOS da Terminale. Se il clone esiste già, verificare che il remote sia `Dave2K/Ciao-GUI`, che il branch sia `da-sistemare` e che non ci siano modifiche locali da conservare prima di eseguire `git pull --ff-only origin da-sistemare`.

I tre cloni si sincronizzano esclusivamente tramite commit, push e pull Git. Un aggiornamento eseguito su un host non modifica gli altri cloni.

## 4. Ricreare la directory locale `build`

`build` è interna a ciascun clone ma esclusa da Git tramite `.gitignore`. Ogni host mantiene la propria directory locale e le proprie cache.

Dopo il clone iniziale, eseguire dalla root del clone:

Linux/macOS:

~~~bash
bash scripts/setup/setup-build.sh
~~~

Windows PowerShell:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup/setup-build.ps1
~~~

Gli script creano le directory per Native Linux, Windows e macOS, Web, Android, iOS, progetto Xcode, DerivedData, staging, log e cache rust-analyzer. La struttura è locale al clone: non viene condivisa tra host e non deve essere copiata manualmente.

Gli script sono idempotenti e non cancellano, spostano o sovrascrivono file esistenti. Non eseguire setup dopo ogni pull. Non ripristinare una vecchia cache Cargo da un altro sistema operativo. Non cancellare l'intera build per correggere un errore di compilazione.

## 5. Aggiornare i componenti gestiti dal repository

Gli script di aggiornamento sono un aiuto dopo avere installato i prerequisiti di bootstrap, non un programma universale che ricostruisce da solo un sistema operativo.

| Host | Operazione di aggiornamento | Prerequisito che lo script non crea |
|---|---|---|
| Kubuntu | bash scripts/setup/update-environment.sh | rustup/Cargo e Android CLI (`android`) oppure sdkmanager legacy |
| macOS | bash scripts/setup/update-environment.sh | rustup/Cargo, Homebrew e Xcode completo |
| Windows | PowerShell -File scripts/setup/update-environment.ps1 | rustup/Cargo e Visual Studio Build Tools/workload C++ già installati |

Dalla root del repository:

Kubuntu/macOS:

~~~bash
bash scripts/setup/update-environment.sh
~~~

Windows:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup/update-environment.ps1
~~~

Gli script di aggiornamento procedono senza conferma interattiva. Prima di eseguirli, leggere il riepilogo delle operazioni previste e verificare che i prerequisiti di bootstrap siano già installati.

Lo script aggiorna soltanto i componenti dichiarati nella guida Toolchain; non effettua l'aggiornamento generale del sistema operativo e non ripara Windows/macOS. In particolare:
- Linux aggiorna i pacchetti APT nominati, Rust, Trunk e i pacchetti SDK/NDK se Android CLI o sdkmanager legacy è disponibile;
- macOS aggiorna le formule XcodeGen e ios-deploy, Rust, Trunk e target iOS; verifica Python 3 senza installare la formula Homebrew Python. Xcode e macOS restano gestiti dagli strumenti Apple;
- Windows aggiorna Rust, Trunk, estensioni VS Code e Git tramite winget; aggiorna Visual Studio Build Tools se un'installazione esistente viene rilevata.

Gli aggiornamenti non sono transazionali: se un passaggio fallisce, quelli precedenti possono essere già stati completati. Dopo l'operazione eseguire il controllo ambiente e correggere gli elementi mancanti.

## 6. Configurare VS Code su ogni host

Installare VS Code in Kubuntu, Windows e macOS. Aprire la root del repository, non una sottocartella e non build.

Installare le estensioni consigliate dal file .vscode/extensions.json:
- openai.chatgpt (Codex ufficiale OpenAI);
- rust-lang.rust-analyzer;
- Slint.slint;
- vadimcn.vscode-lldb;
- ms-vscode.wasm-dwarf-debugging.

Per Codex, completare l'accesso con l'account ChatGPT. Codex è disponibile anche sui piani Free e Go con limiti d'uso variabili; Codex Cloud non è incluso in tali piani. Consultare la [guida Codex per IDE](https://developers.openai.com/codex/ide).

Aprire il file workspace versionato corrispondente al sistema operativo. I tre workspace impostano già `rust-analyzer.cargo.targetDir` su una directory dedicata sotto `build/<host>/native/cargo/rust-analyzer`:

- Kubuntu: `Ciao-GUI.Kubuntu.code-workspace` → `build/linux/native/cargo/rust-analyzer`;
- Windows: `Ciao-GUI.Windows.code-workspace` → `build/windows/native/cargo/rust-analyzer`;
- macOS: `Ciao-GUI.macOS.code-workspace` → `build/macos/native/cargo/rust-analyzer`.

Non impostare `rust-analyzer.cargo.targetDir` a `true` nelle preferenze utente: il percorso è già definito nel workspace specifico. Non creare un `.vscode/settings.json` condiviso con un percorso macchina-specifico. Le task e le configurazioni di debug sono versionate in `.vscode/tasks.json` e `.vscode/launch.json`.

Su Windows, se VS Code non vede cl.exe e link.exe, chiuderlo e riaprirlo da Developer PowerShell for VS. Su Kubuntu e macOS, aprire un nuovo terminale dopo aver aggiornato il profilo shell con le variabili Android o altri percorsi richiesti.

La configurazione completa è descritta in [Visual Studio Code](vscode.md).

## 7. Eseguire i controlli non distruttivi

Solo dopo aver ripristinato strumenti e percorsi, eseguire il controllo ambiente.

Kubuntu/macOS:

~~~bash
bash scripts/check/check-environment.sh
~~~

Windows:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/check/check-environment.ps1
~~~

Il controllo non installa, aggiorna, rimuove o ripara componenti. Gli avvisi indicano spesso componenti specifici di una piattaforma: ad esempio, un target Android mancante non impedisce una build desktop Linux, ma impedisce la build Android per quell'ABI.

Su Windows aprire PowerShell come amministratore se si desidera eseguire anche i controlli DISM ScanHealth e SFC verifyonly. Non sono comandi di riparazione.

Se compaiono errori:
1. leggere il primo errore, non soltanto il riepilogo;
2. confrontarlo con la sezione host-specifica di Toolchain e dipendenze;
3. installare o correggere il componente specifico;
4. ripetere il controllo.

Non avviare gli script di aggiornamento in modalità automatica solo per far scomparire gli avvisi.

## 8. Verificare Cargo e la compilazione per ciascun host

Eseguire i controlli dalla root corretta e mantenere le directory Cargo specifiche dell'host.

### Kubuntu

~~~bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
CARGO_TARGET_DIR="build/linux/native/cargo" cargo metadata --locked --no-deps --format-version 1
CARGO_TARGET_DIR="build/linux/native/cargo" cargo test --locked -p ciao-core -p ciao-i18n
CARGO_TARGET_DIR="build/linux/native/cargo" cargo check --locked -p ciao-gui-native
CARGO_TARGET_DIR="build/linux/web/cargo" cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

### Windows

~~~powershell
# Aprire PowerShell nella root del clone locale Windows.
$env:CARGO_TARGET_DIR = 'build\windows\native\cargo'
cargo metadata --locked --no-deps --format-version 1
cargo test --locked -p ciao-core -p ciao-i18n
cargo check --locked -p ciao-gui-native
$env:CARGO_TARGET_DIR = 'build\windows\web\cargo'
cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

Eseguire questi comandi da Developer PowerShell for VS o da una sessione che abbia il toolchain MSVC nel PATH.

### macOS

~~~bash
# Aprire il Terminale nella root del clone locale macOS.
CARGO_TARGET_DIR="build/macos/native/cargo" cargo metadata --locked --no-deps --format-version 1
CARGO_TARGET_DIR="build/macos/native/cargo" cargo test --locked -p ciao-core -p ciao-i18n
CARGO_TARGET_DIR="build/macos/native/cargo" cargo check --locked -p ciao-gui-native
CARGO_TARGET_DIR="build/macos/web/cargo" cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

Questi comandi controllano manifest, test e compilazione dei package sull'host. Non sostituiscono le build complete, il packaging mobile, l'avvio GUI o i test manuali descritti in [Build e avvio](build-and-run.md) e [Test e verifiche locali](testing.md).

## 9. Verificare le piattaforme applicative

Dopo i controlli Cargo:
- **Native desktop:** usare lo script run-linuxOS.sh, windowsOS-run.ps1 o run-macOS.sh, oppure le task VS Code Debug/Release;
- **Web:** avviare run-webOS.sh o webOS-run.ps1 e controllare l'applicazione in un browser all'indirizzo http://127.0.0.1:8080;
- **Android:** su Kubuntu usare run-androidOS.sh; scegliere AVD o dispositivo. Lo script compila, installa, avvia e verifica che il processo resti attivo;
- **iOS:** su macOS usare run-iOS.sh; scegliere simulatore o iPhone. Debug apre Xcode per LLDB; Release installa ma non avvia automaticamente l'app.

Non dichiarare ripristinata una piattaforma soltanto perché cargo check è riuscito. Verificare l'avvio e i flussi funzionali pertinenti seguendo la matrice nella guida Test e verifiche locali.

## 10. Ripristinare i dati applicativi

Dopo che le app sono state compilate e avviate:
1. importare l'archivio JSON To Do Native in ogni installazione che deve ricevere quei dati;
2. importare l'archivio JSON Web nell'origine browser corretta;
3. ripristinare eventuali chiavi personalizzate e variabili di firma fuori dal repository;
4. configurare il Team di sviluppo e la firma iOS in Xcode, se serve un dispositivo fisico;
5. ricreare gli AVD mancanti e i runtime simulator mancanti.

L'importazione To Do sostituisce l'archivio locale dell'installazione. Prima di importare, esportare gli eventuali dati già presenti nella nuova installazione.

## 11. Criteri di completamento del ripristino

Il ripristino è completo solo quando tutte le verifiche applicabili sono state completate e registrate.

| Area | Criterio |
|---|---|
| Host Kubuntu | Repository corretto, toolchain Linux, check ambiente e test crate condivisi riusciti |
| Repository | Tre cloni locali indipendenti puntano al remote GitHub e risultano sincronizzati sul branch operativo |
| Directory build | build presente e organizzata per target indipendenti (con Web sotto l'host compilatore) |
| Windows VM | MSVC e Windows SDK disponibili, check Native, avvio desktop e Web verificati |
| macOS VM | Xcode selezionato, build Native, Web e build/install iOS verificati |
| Android | SDK/NDK/JDK, Gradle/AGP, AVD/dispositivo, installazione e avvio verificati |
| Dati locali | Archivi To Do importati e controllati nelle destinazioni previste |
| VS Code | Estensioni, rust-analyzer, task e configurazioni di debug disponibili |

Annotare per ogni verifica la data, l'host, il target, la versione delle toolchain e il risultato. Una prova eseguita su una VM non certifica le altre.

## 12. Cose da non fare

- Non condividere la working tree o la directory build tra host tramite SMB.
- Non copiare manualmente sorgenti, cache o artefatti tra i cloni.
- Non eseguire operazioni Git concorrenti sullo stesso clone locale.
- Non usare il branch main come branch operativo del progetto.
- Non condividere cache Cargo o Trunk tra Linux, Windows e macOS.
- Non cancellare l'intera build per risolvere un errore generico.
- Non lanciare direttamente sources/apps/native/ios/build_for_ios_with_cargo.bash: è un helper richiamato da Xcode.
- Non considerare la chiave debug Android una chiave di distribuzione.
- Non salvare password, certificati o chiavi private nel repository.
- Non dichiarare una build o un test riuscito senza averne osservato l'esito.
