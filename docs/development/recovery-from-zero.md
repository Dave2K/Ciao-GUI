# Ripristino completo dell'ambiente da zero

Questa guida è il runbook principale per ricostruire l'ambiente Ciao-GUI dopo la formattazione del PC host, la reinstallazione di un sistema guest o la ricreazione delle directory di lavoro.

Il percorso operativo è deliberatamente ordinato:

1. salvare i dati che Git non contiene;
2. ripristinare host, VM e rete privata;
3. ripristinare la condivisione dei sorgenti;
4. recuperare una sola working tree Git;
5. installare le toolchain necessarie su ogni host;
6. ricreare la directory esterna di build;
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
- Tailscale, Samba, i mapping e i mount;
- gli archivi locali To Do;
- profili browser e IndexedDB;
- keystore, certificati, chiavi private e provisioning profile;
- impostazioni personali e variabili d'ambiente dell'utente;
- cache Cargo, output Trunk, AVD e DerivedData.

La directory Ciao-GUI-build è ricreabile e non è la copia di sicurezza dei sorgenti o dei dati applicativi.

## 1. Ripristinare prima host, VM e condivisione

### 1.1 Host Kubuntu

Installare e configurare Kubuntu sul PC host. Prima di procedere con il progetto verificare:
- accesso alla rete;
- account utente e permessi sulla cartella di lavoro;
- aggiornamenti e driver necessari al funzionamento del sistema;
- strumenti di virtualizzazione usati per avviare le VM;
- Tailscale, se usato per raggiungere i guest o i servizi della rete privata;
- condivisioni e permessi Samba/SMB necessari al mount macOS.

Il repository Ciao-GUI non installa né configura il sistema operativo host, la rete, il servizio Samba o il software di virtualizzazione.

### 1.2 VM Windows e macOS

Ripristinare le VM dai rispettivi backup oppure ricrearle con le procedure e i file del sistema di virtualizzazione. Nel setup corrente la VM macOS è gestita da REIMS e la VM Windows da QEMU standalone: le relative configurazioni, i dischi e gli strumenti di avvio vanno conservati separatamente dal repository Ciao-GUI.

Prima di aprire VS Code nelle VM:
- avviare il sistema guest e completare la configurazione iniziale;
- installare o ripristinare i driver/strumenti di integrazione richiesti dalla VM;
- verificare rete, clipboard e dispositivi condivisi secondo il setup della VM;
- autenticare nuovamente Tailscale, se presente nel guest;
- verificare che il mount del progetto sia disponibile.

La guida del progetto non crea le VM né sostituisce le procedure di ripristino di REIMS o QEMU.

### 1.3 Ripristinare l'area condivisa

Il progetto usa una sola area di lavoro condivisa. I percorsi previsti sono:

| Sistema | Repository | Directory build sorella |
|---|---|---|
| Kubuntu host | /home/davide/My_Workspace/repos/Ciao-GUI | /home/davide/My_Workspace/repos/Ciao-GUI-build |
| Windows VM | W:\repos\Ciao-GUI | W:\repos\Ciao-GUI-build |
| macOS VM | /Volumes/My_Workspace/repos/Ciao-GUI | /Volumes/My_Workspace/repos/Ciao-GUI-build |

Ripristinare la condivisione in modo che:
- Windows veda il repository in W:\repos\Ciao-GUI;
- macOS veda la stessa cartella in /Volumes/My_Workspace/repos/Ciao-GUI;
- la directory sorella Ciao-GUI-build sia raggiungibile dagli stessi sistemi;
- i tre percorsi mostrino gli stessi file, non cloni indipendenti.

Kubuntu è il punto di riferimento per la working tree Git. Non creare una seconda copia del repository su disco locale nelle VM se il mount non è disponibile. Se il volume manca, fermarsi e correggere rete, condivisione o mapping.

Dopo avere montato il repository in macOS via SMB, dalla root della working tree eseguire una sola volta:

~~~bash
git config --local core.filemode false
~~~

Questa impostazione viene salvata in .git/config, nella cartella condivisa: si applica quindi a tutti i sistemi che usano quella stessa working tree. Non ripeterla come impostazione globale e non inserirla negli script di aggiornamento della toolchain. Il controllo ambiente macOS verifica che sia presente.

Per le verifiche di mount e le regole di accesso condiviso vedere [Ambienti di sviluppo](environments.md) e [Gestione dei file](file-management.md).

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
- Gradle 9.3.1 viene scaricato e verificato da `scripts/androidOS-run.sh` nella directory `Ciao-GUI-build`.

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

## 3. Recuperare una sola working tree Git

Eseguire questa operazione da Kubuntu, una sola volta, dopo avere ripristinato la directory condivisa.

Se il repository non esiste:

~~~bash
mkdir -p /home/davide/My_Workspace/repos
cd /home/davide/My_Workspace/repos
git clone https://github.com/Dave2K/Ciao-GUI.git
cd Ciao-GUI
git switch main
git pull --ff-only origin main
~~~

Se la directory esiste già, **non clonare sopra e non cancellarla**. Controllare:

~~~bash
git -C /home/davide/My_Workspace/repos/Ciao-GUI rev-parse --show-toplevel
git -C /home/davide/My_Workspace/repos/Ciao-GUI remote -v
git -C /home/davide/My_Workspace/repos/Ciao-GUI branch --show-current
git -C /home/davide/My_Workspace/repos/Ciao-GUI status --short --branch
git -C /home/davide/My_Workspace/repos/Ciao-GUI log -1 --oneline
~~~

Il ramo di lavoro previsto è main. Non eseguire pull se il working tree contiene modifiche da conservare o non comprese.

Windows e macOS aprono la stessa root condivisa:
- Windows: W:\repos\Ciao-GUI;
- macOS: /Volumes/My_Workspace/repos/Ciao-GUI.

Non eseguire git clone nelle VM. Non eseguire operazioni Git concorrenti dalla stessa working tree: completare commit, pull, checkout o merge da un sistema prima di usare Git da un altro.

## 4. Ricreare la directory esterna Ciao-GUI-build

Ciao-GUI-build è una directory sorella del repository e non è versionata da Git. Deve essere accessibile tramite gli stessi percorsi condivisi.

Dopo il clone iniziale, eseguire da Kubuntu:

~~~bash
clear
cd ~/My_Workspace/repos/Ciao-GUI
bash scripts/setup-build.sh
~~~

Lo script crea le directory per:
- Native Linux, Windows e macOS;
- Web per ciascun host;
- Android;
- iOS, progetto Xcode generato, DerivedData, staging e log;
- cache rust-analyzer separate.

La struttura canonica ha radici autonome `linux/`, `windows/`, `macos/`, `android/` e `ios/`. Web è l'unica eccezione e si trova sotto l'host compilatore (`linux/web`, `windows/web` o `macos/web`). Android non è dentro Linux; iOS non è dentro macOS. Su macOS non si usa una directory di build locale sotto `~/Library/Developer`: anche Native macOS e iOS compilano esclusivamente nella directory sorella condivisa `Ciao-GUI-build`.\n\nLa directory è condivisa: se Windows e macOS vedono lo stesso Ciao-GUI-build, non serve rieseguire la preparazione in ciascun guest. Usare lo script PowerShell soltanto se la struttura non è stata creata e occorre inizializzarla da Windows:

~~~powershell
Set-Location W:\repos\Ciao-GUI
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/setup-build.ps1
~~~

Gli script sono idempotenti e non cancellano, spostano o sovrascrivono file esistenti. Si interrompono se trovano file o collegamenti simbolici/reparse point in posizioni dove si aspettano directory.

Su macOS, per inizializzare la stessa struttura dalla VM, usare:\n\n~~~bash\nclear\ncd /Volumes/My_Workspace/repos/Ciao-GUI\nbash scripts/setup-build.sh\n~~~\n\nNon eseguire setup dopo ogni pull. Non ripristinare una vecchia cache Cargo da un altro sistema operativo. Non cancellare l'intera Ciao-GUI-build per correggere un errore di compilazione.

## 5. Aggiornare i componenti gestiti dal repository

Gli script di aggiornamento sono un aiuto dopo avere installato i prerequisiti di bootstrap, non un programma universale che ricostruisce da solo un sistema operativo.

| Host | Operazione di aggiornamento | Prerequisito che lo script non crea |
|---|---|---|
| Kubuntu | bash scripts/update-environment.sh | rustup/Cargo e Android CLI (`android`) oppure sdkmanager legacy |
| macOS | bash scripts/update-environment.sh | rustup/Cargo, Homebrew e Xcode completo |
| Windows | PowerShell -File scripts/update-environment.ps1 | rustup/Cargo e Visual Studio Build Tools/workload C++ già installati |

Dalla root del repository:

Kubuntu/macOS:

~~~bash
bash scripts/update-environment.sh
~~~

Windows:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/update-environment.ps1
~~~

Per impostazione predefinita viene chiesto di digitare AGGIORNA. Leggere il riepilogo e confermare solo quando le operazioni previste sono chiare. Non aggiungere --yes o -Yes durante il primo ripristino: mantenere la conferma interattiva.

Lo script aggiorna soltanto i componenti dichiarati nella guida Toolchain; non effettua l'aggiornamento generale del sistema operativo e non ripara Windows/macOS. In particolare:
- Linux aggiorna i pacchetti APT nominati, Rust, Trunk e i pacchetti SDK/NDK se Android CLI o sdkmanager legacy è disponibile;
- macOS aggiorna le formule XcodeGen e ios-deploy, Rust, Trunk e target iOS; verifica Python 3 senza installare la formula Homebrew Python. Xcode e macOS restano gestiti dagli strumenti Apple;
- Windows aggiorna Rust, Trunk, estensioni VS Code e Git tramite winget; aggiorna Visual Studio Build Tools se un'installazione esistente viene rilevata.

Gli aggiornamenti non sono transazionali: se un passaggio fallisce, quelli precedenti possono essere già stati completati. Dopo l'operazione eseguire il controllo ambiente e correggere gli elementi mancanti.

## 6. Configurare VS Code su ogni host

Installare VS Code in Kubuntu, Windows e macOS. Aprire la root del repository, non una sottocartella e non Ciao-GUI-build.

Installare le estensioni consigliate dal file .vscode/extensions.json:
- openai.chatgpt (Codex ufficiale OpenAI);
- rust-lang.rust-analyzer;
- Slint.slint;
- vadimcn.vscode-lldb;
- ms-vscode.wasm-dwarf-debugging.

Per Codex, completare l'accesso con l'account ChatGPT. Codex è disponibile anche sui piani Free e Go con limiti d'uso variabili; Codex Cloud non è incluso in tali piani. Consultare la [guida Codex per IDE](https://developers.openai.com/codex/ide).

Impostare nelle preferenze utente di ciascun VS Code il target directory di rust-analyzer, mantenendo le altre preferenze già presenti.

Kubuntu:

~~~json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/linux/rust-analyzer"
}
~~~

Windows:

~~~json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/windows/rust-analyzer"
}
~~~

macOS:

~~~json
{
  "rust-analyzer.cargo.targetDir": "../Ciao-GUI-build/macos/rust-analyzer"
}
~~~

Non creare un .vscode/settings.json condiviso con percorsi specifici di un solo sistema. Le task e le configurazioni di debug sono già versionate in .vscode/tasks.json e .vscode/launch.json.

Su Windows, se VS Code non vede cl.exe e link.exe, chiuderlo e riaprirlo da Developer PowerShell for VS. Su Kubuntu e macOS, aprire un nuovo terminale dopo aver aggiornato il profilo shell con le variabili Android o altri percorsi richiesti.

La configurazione completa è descritta in [Visual Studio Code](vscode.md).

## 7. Eseguire i controlli non distruttivi

Solo dopo aver ripristinato strumenti e percorsi, eseguire il controllo ambiente.

Kubuntu/macOS:

~~~bash
bash scripts/check-environment.sh
~~~

Windows:

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/check-environment.ps1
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
CARGO_TARGET_DIR="../Ciao-GUI-build/linux/native/cargo" cargo metadata --locked --no-deps --format-version 1
CARGO_TARGET_DIR="../Ciao-GUI-build/linux/native/cargo" cargo test --locked -p ciao-core -p ciao-i18n
CARGO_TARGET_DIR="../Ciao-GUI-build/linux/native/cargo" cargo check --locked -p ciao-gui-native
CARGO_TARGET_DIR="../Ciao-GUI-build/linux/web/cargo" cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

### Windows

~~~powershell
Set-Location W:\repos\Ciao-GUI
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI-build\windows\native\cargo'
cargo metadata --locked --no-deps --format-version 1
cargo test --locked -p ciao-core -p ciao-i18n
cargo check --locked -p ciao-gui-native
$env:CARGO_TARGET_DIR = 'W:\repos\Ciao-GUI-build\windows\web\cargo'
cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

Eseguire questi comandi da Developer PowerShell for VS o da una sessione che abbia il toolchain MSVC nel PATH.

### macOS

~~~bash
cd /Volumes/My_Workspace/repos/Ciao-GUI
CARGO_TARGET_DIR="../Ciao-GUI-build/macos/native/cargo" cargo metadata --locked --no-deps --format-version 1
CARGO_TARGET_DIR="../Ciao-GUI-build/macos/native/cargo" cargo test --locked -p ciao-core -p ciao-i18n
CARGO_TARGET_DIR="../Ciao-GUI-build/macos/native/cargo" cargo check --locked -p ciao-gui-native
CARGO_TARGET_DIR="../Ciao-GUI-build/macos/web/cargo" cargo check --locked --target wasm32-unknown-unknown -p ciao-gui-web
~~~

Questi comandi controllano manifest, test e compilazione dei package sull'host. Non sostituiscono le build complete, il packaging mobile, l'avvio GUI o i test manuali descritti in [Build e avvio](build-and-run.md) e [Test e verifiche locali](testing.md).

## 9. Verificare le piattaforme applicative

Dopo i controlli Cargo:
- **Native desktop:** usare lo script linuxOS-run.sh, windowsOS-run.ps1 o macOS-run.sh, oppure le task VS Code Debug/Release;
- **Web:** avviare webOS-run.sh o webOS-run.ps1 e controllare l'applicazione in un browser all'indirizzo http://127.0.0.1:8080;
- **Android:** su Kubuntu usare androidOS-run.sh; scegliere AVD o dispositivo. Lo script compila, installa, avvia e verifica che il processo resti attivo;
- **iOS:** su macOS usare iOS-run.sh; scegliere simulatore o iPhone. Debug apre Xcode per LLDB; Release installa ma non avvia automaticamente l'app.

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
| Condivisione | Kubuntu, Windows e macOS vedono lo stesso repository e lo stesso commit |
| Directory build | Ciao-GUI-build presente e organizzata per target indipendenti (con Web sotto l'host compilatore) |
| Windows VM | MSVC e Windows SDK disponibili, check Native, avvio desktop e Web verificati |
| macOS VM | Xcode selezionato, build Native, Web e build/install iOS verificati |
| Android | SDK/NDK/JDK, Gradle/AGP, AVD/dispositivo, installazione e avvio verificati |
| Dati locali | Archivi To Do importati e controllati nelle destinazioni previste |
| VS Code | Estensioni, rust-analyzer, task e configurazioni di debug disponibili |

Annotare per ogni verifica la data, l'host, il target, la versione delle toolchain e il risultato. Una prova eseguita su una VM non certifica le altre.

## 12. Cose da non fare

- Non creare cloni indipendenti del repository nelle VM.
- Non eseguire operazioni Git concorrenti sulla stessa working tree condivisa.
- Non compilare quando il mount W: o My_Workspace non è quello corretto.
- Non usare la directory build predefinita target dentro il repository condiviso.
- Non condividere cache Cargo o Trunk tra Linux, Windows e macOS.
- Non cancellare l'intera Ciao-GUI-build per risolvere un errore generico.
- Non lanciare direttamente apps/native/ios/build_for_ios_with_cargo.bash: è un helper richiamato da Xcode.
- Non considerare la chiave debug Android una chiave di distribuzione.
- Non salvare password, certificati o chiavi private nel repository.
- Non dichiarare una build o un test riuscito senza averne osservato l'esito.
