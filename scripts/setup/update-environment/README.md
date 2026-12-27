# update-environment

## 1. Scopo

Gestire con Python lo strumento Ciao-GUI che aggiorna e verifica l'ambiente di sviluppo:

- Linux: scripts/setup/update-environment/update-environment.py; macOS: scripts/setup/update-environment-macos.sh
- Windows: scripts/setup/update-environment.ps1

Ordine di migrazione deciso: **Kubuntu/Linux → Windows → macOS**. Linux usa la versione Python; macOS mantiene il proprio script dedicato e Windows il proprio PowerShell.

Questa cartella è la fonte canonica per update-environment: modello JSON, implementazione Linux, test automatici, decisioni e stato reale. Le implementazioni macOS e Windows restano specifiche di piattaforma.

## 2. Stato in breve — 2026-12-25

**Conversione operativa Linux implementata in Python.** Il programma esegue diagnostica iniziale, aggiornamenti selettivi e diagnostica finale per i target attivi. Il vecchio script Linux Bash è stato rimosso; la task VS Code Kubuntu invoca esclusivamente Python.

Copertura implementata:
- prerequisiti Linux, integrità dpkg/APT, servizi systemd e journal;
- pacchetti APT comuni e pacchetti specifici Desktop/Android in base ai target;
- Rust stable, componenti `rustfmt`/`clippy` e target WASM/Android;
- Trunk e Playwright/Chromium per Web;
- confronto Marketplace e aggiornamento selettivo delle estensioni VS Code;
- Android SDK/NDK/JDK, CLI Android, system image configurata e Gradle con verifica SHA-256;
- diagnostica iniziale non bloccante e verifica finale con severità bloccante per i prerequisiti richiesti dal target.

La CLI richiede `--platform linux` e `--target`; accetta più target, `-c FILE`, `--silent` e `--check-only`. La configurazione è letta da `project.json`, sezione `execution.environment`; la task seleziona `desktop web android` senza passare un JSON parallelo. Le dipendenze condivise `common` vengono selezionate una sola volta prima dei target attivi.

**Suite automatica aggiornata:** su VM Ubuntu, il 2026-12-25 alle 10:54 (Europe/Rome), `setup-environment` ha restituito **38/38 test unitari PASS** e orchestratore `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`. La suite include il test di regressione che verifica il ripristino dei permessi Unix nell'estrazione ZIP di Gradle. I comandi esterni sono simulati: il risultato non certifica da solo l'installazione runtime. La precedente baseline 29/29 resta riferita al vecchio scaffold.

La prova reale multi-target su VM Ubuntu vergine è stata completata. La prima esecuzione era stata superata dopo un workaround manuale (`chmod u+x .../bin/gradle`); la successiva prova del 2026-12-25 alle 10:57–10:58 ha rimosso la sola directory installata `gradle-9.3.1` e ha ripetuto l'aggiornamento senza modifiche manuali ai permessi. L'estrazione pulita è riuscita e la diagnostica finale ha rilevato Gradle 9.3.1, Rustup, Cargo e Rustc presenti e validi. L'aggiornamento ha quindi anche risolto i prerequisiti Rust inizialmente mancanti. È stata inoltre verificata la predisposizione delle directory richieste dallo script. Restano l'avviso non bloccante `apport-autoreport.service` e il warning relativo all'AVD `Medium_Phone_API_37.0` non configurato. Quest'ultimo descrive il controllo precedente, che cercava un singolo profilo fisso; la selezione aggiornata usa l'elenco completo di `emulator -list-avds` e non propone più il dispositivo fisico come fallback.

**Stato architetturale: migrazione Linux alla configurazione centrale applicata, verifica runtime aggiornata in corso.** Lo script legge `execution.environment` da `project.json` tramite `tools/common/project_config.py`; le versioni Android/Gradle, checksum e lista estensioni VS Code provengono da `execution.environment.shared`. Trunk, Playwright/Chromium e il percorso Gradle di verifica/aggiornamento sono derivati dalle rispettive impostazioni configurate. I profili AVD vengono risolti anche attraverso il percorso dichiarato nel file `.ini`. Le configurazioni Windows/macOS e gli altri consumer legacy non sono ancora migrati. Le baseline 38/38 e 42/42 precedono questa modifica e non certificano questa integrazione.

## 3. File e responsabilità

- `project.json` → `execution.environment`: fonte canonica della configurazione condivisa Linux.
- `tools/common/project_config.py`: lettore comune con risoluzione `-c FILE` indipendente dalla directory corrente.
- `params.example.json` e `params.json`: configurazione legacy, non più letta dall'implementazione Linux; mantenerla finché gli updater Windows/macOS non saranno migrati.
- `update-environment.py`: implementazione operativa Python Linux.
- `tests/`: test unitari per selezione, dispatch, diagnostica simulata e funzioni di supporto; suite aggiornata eseguita con 38/38 PASS su VM Ubuntu il 2026-12-25.
- `README.md`: contratto operativo, copertura e stato della conversione.

macOS usa `scripts/setup/update-environment-macos.sh`; Windows usa `scripts/setup/update-environment.ps1`. Sono implementazioni specifiche dei rispettivi host e non sono fallback per Linux.

## 4. Contratto generale e direzioni concordate

1. Le impostazioni e l'inventario dei componenti risiedono nel JSON; la CLI seleziona soltanto il contesto di esecuzione e il livello di output.
2. `--platform` e `--target` sono obbligatori; `--target` accetta uno o più nomi nella stessa invocazione.
3. `-c FILE` è facoltativo e seleziona un `project.json` alternativo (per esempio una fixture di test).
4. `--silent` è facoltativo e sopprime tutti i messaggi ordinari, lasciando visibili soltanto gli errori su stderr.
5. In assenza di `-c`, il lettore carica `project.json` dalla root della repository, indipendentemente dalla directory corrente.
6. Tutti i target richiesti sono validati prima della selezione; nomi sconosciuti o duplicati producono errore. I target abilitati sono elaborati nell'ordine CLI. Se esiste `common` ed è richiesto almeno un target diverso da `common` effettivamente abilitato, viene incluso una sola volta e prima degli altri target. I target disabilitati sono riportati come saltati senza bloccare quelli abilitati; se tutti i target richiesti sono disabilitati, `common` non viene selezionato.
7. I moduli seguono `modules.orders`; ogni `enabled` presente, anche nei componenti annidati, deve essere booleano. Se assente, l'elemento è considerato abilitato.
8. La configurazione distingue piattaforme, target, moduli e categorie tecniche. Le operazioni di installazione, aggiornamento e verifica devono essere distinte.
9. Le dipendenze condivise non devono essere collocate sotto un target che può essere disabilitato mentre un altro target che le richiede resta attivo.
10. Ogni operazione deve essere idempotente: rilevare prima lo stato installato e disponibile, evitare download inutili, intervenire solo quando necessario e verificare il risultato.
11. Le fonti di versione devono essere quelle ufficiali del componente o del package manager. Non inventare versioni, comandi o fonti.
12. I privilegi richiesti, le condizioni di bootstrap, i prerequisiti, gli errori e il comportamento in caso di strumenti mancanti devono essere espliciti.
13. La diagnostica iniziale, le correzioni e la diagnostica finale sono fasi distinte.
14. Non eseguire aggiornamenti generali del sistema operativo: lo strumento gestisce soltanto i componenti dichiarati per Ciao-GUI.

### Politiche di versione

Sono state definite tre politiche concettuali:

| Politica | Significato |
|---|---|
| exact | Mantiene la versione indicata; è ammesso il downgrade se la versione installata non coincide. |
| latest | Segue l'ultima versione stabile della fonte ufficiale; non effettua downgrade se la versione installata è più recente. |
| range | Mantiene una versione nell'intervallo inclusivo min_version–max_version; entrambi gli estremi sono obbligatori. Se non esiste una versione compatibile, segnala errore senza installarne una fuori intervallo. |

La policy non sostituisce la verifica di compatibilità con il progetto. Per esempio, una release più recente di Trunk può essere installabile ma deve comunque superare la build Web prima di essere considerata compatibile.

### 4.1 Interfaccia CLI implementata

```text
update-environment.py --platform linux --target TARGET [TARGET ...] [-c FILE] [--silent] [--check-only]
```

- Piattaforma ammessa: `linux`. macOS e Windows usano gli strumenti dedicati.
- Ogni target deve essere definito nella piattaforma selezionata; sono ammessi più target separati da spazi.
- Una piattaforma disabilitata termina senza errore e senza elaborare moduli. I target disabilitati vengono saltati individualmente; gli altri target richiesti continuano.
- I moduli disabilitati e i componenti annidati disabilitati vengono esclusi dalla visualizzazione.
- Una configurazione malformata, un target sconosciuto o un modulo ordinato ma non definito producono errore e codice di uscita 2.
- La modalità silenziosa non nasconde gli errori.

Esempi:

```bash
python3 update-environment.py --platform linux --target desktop
python3 update-environment.py --platform linux --target web --silent
python3 update-environment.py --platform linux --target android -c /percorso/project-test.json
python3 update-environment.py --platform linux --target desktop web android
```

La selezione determina quali controlli e aggiornamenti eseguire. La diagnostica iniziale segnala le anomalie riparabili; la diagnostica finale restituisce errore se i prerequisiti del target restano mancanti.

## 5. Modello JSON: struttura effettiva

La struttura di configurazione descritta in questa sezione è ora contenuta in `project.json` sotto `execution.environment`. La sezione `shared` dello stesso oggetto contiene i valori comuni prima duplicati nelle costanti Python. Il file `params.example.json` è mantenuto temporaneamente soltanto per i consumer Windows/macOS non ancora migrati.

### 5.1 Ordine di elaborazione dei gruppi target

Ogni oggetto `platform.<piattaforma>.targets` contiene la proprietà obbligatoria `orders`, distinta da `modules.orders`:

- `targets.orders` ordina i gruppi della piattaforma (per esempio `common`, `desktop`, `web`, `android` o `ios`).
- `modules.orders` ordina i moduli appartenenti a un singolo gruppo.

Regole di `targets.orders`:

1. Se contiene nomi, questi determinano l'ordine di elaborazione. Ogni gruppo presente in `targets`, esclusa la proprietà `orders`, deve comparire esattamente una volta.
2. Se è vuoto (`[]`), l'ordine viene generato automaticamente usando l'ordine di dichiarazione dei gruppi nel JSON; se esiste `common`, viene sempre elaborato per primo.
3. Un nome non corrispondente a un gruppo definito, un duplicato o un gruppo omesso nell'ordine esplicito produce un errore di configurazione. Non si procede all'elaborazione.
4. `orders` deve essere un array di stringhe non vuote.

Esempio:
```json
"targets": {
  "orders": [],
  "common": {"enabled": true, "modules": {}},
  "desktop": {"enabled": true, "modules": {}},
  "web": {"enabled": true, "modules": {}}
}
```

Con ordine esplicito: `"orders": ["common", "web", "desktop"]`. L'ordine automatico e quello esplicito sono risolti dal validatore; l'ordine determina la sequenza degli adapter Python di diagnostica e aggiornamento.


Il modello corrente contiene:

- platform.linux.targets: orders, common, desktop, web, android.
- platform.macos.targets: orders, common, desktop, web, ios.
- platform.windows.targets: orders, common, desktop, web.

La struttura dei target e dei moduli non è ancora uniforme fra le tre piattaforme. In particolare, i campi e la profondità di annidamento variano. Non assumere che la presenza della stessa parola (per esempio rust, vscode o sdk) implichi già lo stesso contratto.

### 5.2 Linux common — struttura aggiornata

Il gruppo comune Linux contiene quattro moduli ordinati:

1. apt
2. executables
3. components
4. vscode

Responsabilità:

- apt: pacchetti di sistema condivisi (build-essential, pkg-config, git, curl, python3, python3-venv).
- executables.rust: bootstrap automatico di Rustup dalla fonte ufficiale se assente, quindi aggiornamento tramite `rustup self update`.
- components.rust: toolchain stable e componenti rustfmt e clippy; l'aggiornamento della toolchain è distinto dall'aggiornamento del gestore Rustup.
- executables.vscode: installazione/aggiornamento del pacchetto VS Code tramite APT.
- vscode.extensions: elenco delle estensioni richieste dal progetto, separato dall'installazione dell'applicazione VS Code.

Per VS Code il modello dichiara apt-get update prima dell'installazione/aggiornamento e apt-get install code per installare; --only-upgrade evita di installare il pacchetto se assente durante la fase di solo aggiornamento. **Prerequisito da verificare:** il repository APT ufficiale di Microsoft e la relativa chiave devono essere già configurati. Questi comandi non configurano da soli la sorgente Microsoft. apt-get update aggiorna gli indici APT dell'host, non aggiorna tutti i pacchetti installati.

Per Rustup il modello dichiara il bootstrap tramite lo script ufficiale `https://sh.rustup.rs`, con profilo minimal e toolchain stable. Se `rustup` è assente, l'implementazione scarica lo script via HTTPS, lo esegue con `sh` e verifica che sia disponibile; aggiunge `~/.cargo/bin` al `PATH` del processo corrente affinché i moduli successivi possano usare `cargo` e `rustc`. Aggiorna poi Rustup. Se Rustup è già presente, non viene reinstallato.

La distinzione è importante:
- rustup self update aggiorna il gestore Rustup;
- rustup update stable aggiorna la toolchain stable;
- rustfmt e clippy sono componenti della toolchain;
- i target di compilazione (per esempio wasm32-unknown-unknown) sono una categoria distinta dai componenti.

### 5.3 Linux desktop

Il target desktop dichiara pacchetti APT per dipendenze grafiche X11/Wayland e fontconfig. L'analisi deve ancora stabilire quali pacchetti siano esclusivi del desktop e quali siano prerequisiti condivisi con gli altri target.

Pacchetti attualmente elencati: libx11-xcb-dev, xinput, libxcursor-dev, libxkbcommon-x11-dev, libx11-dev, libwayland-dev, libxkbcommon-dev, libfontconfig-dev.

### 5.4 Linux web

Il target web dichiara:
- target Rust wasm32-unknown-unknown;
- ultima release stabile di Trunk, installato con Cargo stable;
- Python minimo 3.11 per gli E2E;
- virtualenv build/linux/web-e2e-venv;
- pacchetto Playwright;
- browser Chromium;
- installazione delle dipendenze host Chromium tramite playwright install-deps;
- installazione browser con playwright install chromium --no-remove.

L'implementazione Python confronta le directory/revisioni richieste da playwright install --dry-run con l'inventario playwright install --list e verifica che le directory esistano. Non basta controllare che il pacchetto Python Playwright o un generico eseguibile Chromium sia presente.

L'uso di sudo per install-deps è un requisito di privilegi da rappresentare esplicitamente. La creazione del virtualenv e l'installazione pip devono essere operazioni distinte. Va inoltre chiarito se Python host è un prerequisito comune o un prerequisito del solo target Web.

Trunk: la policy attiva è `latest`, con installazione della release stabile più recente tramite Cargo senza pin esatto né reinstallazione forzata. I manifest Trunk mantengono il requisito minimo `>=0.22.2`; dopo un aggiornamento effettivo va verificata la build Web.

### 5.5 Linux Android

Il target Android elenca:
- pacchetti host openjdk-17-jdk e unzip;
- target Rust aarch64-linux-android e x86_64-linux-android;
- CLI Android;
- SDK Command-line Tools, Platform-Tools, Emulator;
- Android Platform 37.0 Beta;
- Build-Tools 37.0.0;
- NDK 30.0.16248370;
- system image Google APIs Android 37.0 x86_64 come fallback;
- Gradle 9.3.1 con URL ufficiale e SHA-256.

Il modello attuale ha una voce cli con update_command android update, ma questo non descrive in modo sufficiente il bootstrap. L'implementazione Python cerca un eseguibile android già presente nel SDK e termina con errore se non lo trova. Solo dopo la disponibilità del CLI può interrogare l'inventario SDK e installare/aggiornare i pacchetti. La CLI moderna effettivamente disponibile e i comandi SDK vanno verificati prima di definire la configurazione definitiva: non presumere che android update sia il comando corretto per aggiornare Command-line Tools.

sdkmanager è fornito dal pacchetto Android SDK Command-line Tools. È il gestore dei pacchetti SDK, ma non risolve da solo il proprio bootstrap o il proprio aggiornamento. La procedura deve distinguere:
1. reperimento/installazione iniziale dei Command-line Tools;
2. invocazione di sdkmanager;
3. aggiornamento dei pacchetti gestiti da sdkmanager;
4. aggiornamento del pacchetto Command-line Tools stesso.

La selezione della system image dipende dal file config.ini dell'AVD e dal valore image.sysdir.1. Il fallback dichiarato è Google APIs Android 37.0 x86_64. Il modello deve descrivere come individuare l'AVD selezionato e come gestire un'immagine diversa dal fallback.

Gradle viene scaricato dall'URL dichiarato, verificato con SHA-256, estratto nella cache del repository e verificato tramite esecuzione della versione attesa. L'estrazione ripristina i permessi POSIX memorizzati negli entry ZIP creati su Unix; le directory vengono ripristinate per ultime, così da non impedire la scrittura durante l'estrazione. Il test unitario verifica il bit eseguibile del launcher e i permessi di un file ordinario. La nuova estrazione runtime pulita è stata verificata su VM Ubuntu il 2026-12-25: Gradle 9.3.1 è stato eseguito e riconosciuto dalla diagnostica finale senza `chmod` manuale.

### 5.6 macOS

La configurazione macOS contiene common, desktop, web e ios, con un elenco orders a livello targets.

Common:
- Homebrew e aggiornamento brew update;
- formule bash e python;
- Bash Homebrew con major version minima 4 e build da sorgente su x86_64;
- Rust stable, rustfmt e clippy;
- estensioni VS Code;
- requisito Xcode gestito da Apple e verificato con xcode-select -p.

Desktop: al momento non dichiara moduli operativi.

Web:
- target Rust wasm32-unknown-unknown;
- ultima release stabile di Trunk;
- Playwright disabilitato esplicitamente perché Web E2E non è integrato nella suite macOS.

iOS:
- formule Homebrew xcodegen, ios-deploy, openssl@3;
- ios-deploy richiesto per release iOS major 15 e 16;
- target Rust device aarch64-apple-ios;
- target simulator x86_64-apple-ios su host Intel oppure aarch64-apple-ios-sim su Apple Silicon.

La configurazione è preliminare. Occorre distinguere ciò che Homebrew può installare/aggiornare da ciò che è gestito esclusivamente da Apple (Xcode, SDK e aggiornamenti macOS). Verificare anche la compatibilità delle formule e dei target con l'architettura host. Lo script Bash include controlli diskutil, selezione Xcode, Homebrew, XcodeGen, Python, OpenSSL, ios-deploy, target Rust, formule obsolete, softwareupdate e il caso repository su SMB con core.filemode=false.

### 5.7 Windows

Common:
- Rust stable, rustfmt, clippy e target WASM;
- Python minimo 3.11 tramite winget, scope user;
- Git tramite winget;
- estensioni VS Code e confronto versioni Marketplace;
- requisiti PowerShell 5.1, root repository, Cargo.toml/Cargo.lock e cargo metadata.

Desktop:
- Visual Studio Build Tools 2022;
- componente MSVC x86/x64;
- Windows SDK;
- aggiornamento delle istanze esistenti tramite Visual Studio Installer;
- verifica cl.exe e link.exe.

Web:
- ultima release stabile di Trunk;
- Playwright tramite pip;
- Chromium, Chromium Headless Shell e componenti ausiliari;
- verifica delle revisioni browser e del percorso %LOCALAPPDATA%/ms-playwright.

Anche questa configurazione è preliminare. Lo script PowerShell contiene comportamenti più dettagliati del JSON, tra cui confronto delle versioni Marketplace, gestione di winget, Python e Playwright, controllo delle istanze Visual Studio e codice di uscita 3010 che segnala riavvio richiesto. Questi comportamenti devono essere mappati uno per uno prima di dichiarare la copertura completa.

## 6. Inventario dei comportamenti Linux convertiti

La conversione Python sostituisce il flusso Linux del precedente script Bash. Il comportamento operativo è suddiviso in funzioni Python e comandi di sistema invocati senza shell.

| Area | Implementazione Python |
|---|---|
| Prerequisiti e root | Verifica host Linux, root Ciao-GUI, Git, Cargo, Rustup, Rustc, manifest e lockfile. Se Rustup manca, viene installato dalla fonte ufficiale prima degli altri moduli Rust. |
| Diagnostica host | dpkg audit, APT check, systemd failed units, journal verify e pacchetti richiesti. |
| Rust | Rust stable, MSRV 1.95, componenti rustfmt/clippy e target WASM/Android in base ai target selezionati. |
| Desktop | Pacchetti APT per librerie Native Linux. |
| Web | Trunk, target WASM, virtualenv Python, Playwright, Chromium/Headless Shell e dipendenze host. |
| VS Code | Controllo CLI e versioni estensioni; query Marketplace; install/update soltanto se necessario. |
| Android | JDK 17, Android CLI/SDK, platform 37, build-tools 37, ADB, Emulator, NDK 30, system image configurata e Gradle 9.3.1 con SHA-256. |
| Sequenza | Diagnostica iniziale non bloccante, aggiornamento dei soli moduli selezionati, diagnostica finale. |
| Errori | Codice 2 per configurazione non valida; codice 1 per errori operativi o prerequisiti finali mancanti. Gli errori delle estensioni VS Code restano avvisi, come nel comportamento precedente. |

Le funzioni di aggiornamento non eseguono upgrade generali del sistema operativo. APT aggiorna soltanto l'indice e installa/aggiorna i pacchetti dichiarati; gli altri strumenti sono aggiornati tramite i rispettivi gestori.

### Regressioni Linux — APT Microsoft e interruzione utente

La configurazione VS Code migra la vecchia sorgente dedicata vscode.list nel file Deb822 vscode.sources quando la definizione è una singola voce Microsoft esatta e usa la stessa chiave, suite e componente. Le architetture dichiarate dalla voce legacy vengono conservate. Se il keyring esistente è disponibile, la migrazione viene eseguita in preflight prima del primo aggiornamento degli indici APT; il file legacy viene rimosso soltanto dopo la scrittura riuscita della nuova sorgente. Se il keyring manca, la voce legacy resta presente finché la nuova chiave non è stata preparata. Se il file contiene altre voci o una definizione non equivalente, lo script si arresta senza modificarlo per evitare la rimozione di repository estranei.

Un'interruzione tramite Ctrl+C viene gestita come annullamento esplicito: messaggio sintetico su stderr e codice di uscita 130, senza traceback. L'interruzione non equivale a completamento e non avvia automaticamente una ripresa.

### Limiti e prerequisiti esterni

- Rustup viene installato automaticamente dalla fonte ufficiale se assente; la disponibilità di Cargo/Rustc viene verificata nella diagnostica finale.
- La CLI Android deve essere già presente e accessibile come comando `android` o nel percorso `cmdline-tools/latest/bin/android`; la conversione non inventa un bootstrap alternativo.
- Per VS Code, la repository APT e la CLI `code` devono essere disponibili sul sistema.
- La configurazione AVD è facoltativa se si usa un dispositivo fisico; se è presente, viene verificata la system image dichiarata.
- L'aggiornamento Gradle scarica soltanto l'archivio della versione configurata e ne verifica il checksum prima dell'estrazione.

## 7. Lacune e decisioni ancora aperte

### Linux
- Suite automatica `setup-environment`: **38/38 PASS** su VM Ubuntu (2026-12-25); i comandi esterni sono simulati.
- Prova reale multi-target su VM Ubuntu completata; estrazione pulita di Gradle 9.3.1 e verifica runtime **PASS il 2026-12-25**, senza workaround manuale. La directory installata è stata rimossa e ricreata dall'archivio ZIP verificato.
- La verifica su VM Ubuntu vergine copre suite, runtime multi-target, predisposizione delle directory e reinstallazione pulita di Gradle 9.3.1: PASS.
- Su Kubuntu il 2026-12-26 la suite host aggiornata ha superato **42/42 test** e il runtime multi-target (`desktop`, `web`, `android`) è terminato correttamente. Nel runtime successivo alla correzione, gli aggiornamenti APT non hanno più segnalato la sorgente VS Code duplicata; la migrazione preventiva è inoltre coperta dal test di sequenza `test_apply_selected_migra_vscode_prima_di_apt_update`. Diagnostica finale Linux, Rust/workspace, Playwright e Android SDK: OK. Il controllo precedente segnalava un `config.ini` non trovato per `Medium_Phone_API_37.0` perché assumeva che il profilo fosse sempre collocato direttamente sotto `ANDROID_AVD_HOME`. La risoluzione è stata estesa al percorso dichiarato dal file `.ini` dell'AVD; l'esito runtime aggiornato va confermato sul clone Kubuntu. La prova VM Ubuntu vergine resta PASS e non va ripetuta.

### macOS e Windows
Restano fuori da questa fase. La compatibilità e i test devono essere affrontati nelle rispettive fasi, senza dichiarare parità sulla base dei test Linux.

## 8. Stato delle attività

| Area | Stato reale |
|---|---|
| Implementazione operativa Linux Python | IMPLEMENTATA |
| Diagnostica iniziale/finale | IMPLEMENTATA; suite automatica 38/38 PASS e diagnostica runtime finale PASS su VM Ubuntu vergine |
| APT comune/Desktop/Android | IMPLEMENTATO; suite 38/38 PASS; aggiornamento reale multi-target su VM Ubuntu completato |
| Rust stable/componenti/target | IMPLEMENTATO; suite 38/38 PASS; aggiornamento reale multi-target su VM Ubuntu completato |
| Trunk e Playwright/Chromium | IMPLEMENTATI; suite 38/38 PASS; aggiornamento reale multi-target su VM Ubuntu completato |
| Marketplace VS Code | IMPLEMENTATO; suite 38/38 PASS; aggiornamento reale multi-target su VM Ubuntu completato |
| Android SDK/NDK/JDK/Gradle | IMPLEMENTATI; suite automatica PASS e installazione reale multi-target PASS su VM Ubuntu; estrazione pulita e verifica Gradle 9.3.1 PASS senza workaround |
| Task VS Code Kubuntu | COLLEGATA alla CLI Python |
| Script Bash Linux | RIMOSSO |
| Verifica runtime su VM Ubuntu vergine | PASS: suite, runtime multi-target, directory e Gradle pulito |
| VM Ubuntu | Suite 38/38 PASS; aggiornamento reale multi-target e reinstallazione pulita Gradle 9.3.1 PASS senza workaround (2026-12-25) |
| Kubuntu host | **42/42 test PASS** e runtime multi-target completato su Kubuntu (2026-12-26); nessun warning APT per la sorgente VS Code duplicata nel runtime successivo alla correzione. Diagnostica finale OK; resta l'avviso non bloccante per `config.ini` dell'AVD `Medium_Phone_API_37.0` assente |
| Windows e macOS | NON MODIFICATI oltre alla separazione del launcher macOS; fasi successive |

La precedente suite 29/29 apparteneva alla sola selezione/visualizzazione JSON e non certifica l'implementazione operativa descritta in questo README.

## 9. Prossimo lavoro — sequenza

1. **Suite automatica su VM Ubuntu:** `setup-environment`, 38/38 test unitari PASS; orchestratore PASS. I comandi esterni sono simulati.
2. **Prova runtime multi-target su VM Ubuntu:** aggiornamenti completati e diagnostica finale senza errori bloccanti; Rustup/Cargo/Rustc inizialmente assenti sono stati installati.
3. **Regressione permessi Gradle:** estrazione da directory installata assente e verifica di Gradle 9.3.1 completate con PASS, senza `chmod` manuale.
4. **Prossimo lavoro:** eseguire la suite aggiornata dopo la migrazione a `project.json`; correggere eventuali regressioni del lettore/configurazione. Poi migrare Windows e macOS alla stessa fonte centrale e rimuovere i JSON legacy soltanto dopo aver verificato tutti i consumer.

## 10. Regole di lavoro

- Prima di ogni sessione rileggere questo README e `project.json` dal branch remoto operativo. `project.json` è la fonte canonica dei dati strutturati; questo README descrive il contratto operativo e i limiti dell'implementazione.
- Procedere un gruppo alla volta. Non considerare completato un gruppo solo perché compare nel JSON.
- Non inventare comandi o versioni. Se un comando non è verificato, registrare la lacuna.
- Distinguere chiaramente decisioni approvate, ipotesi, proposte e modifiche effettivamente applicate.
- Non eseguire test prima del completamento della conversione di tutti gli script Linux; una volta completata la conversione, avviare il giro di test richiesto dall'utente.
- Le task Linux devono invocare soltanto Python; non reintrodurre fallback Bash.
- Effettuare commit secondo l'autorizzazione operativa documentata in `docs/assistente/comportamento.md`; non includere file estranei.
- Dopo ogni commit rileggere i file dal branch remoto e verificare commit, struttura e contenuto.
- Non dichiarare test o verifiche non eseguiti.

## 11. Riferimenti

- Script Linux: update-environment.py\n- Script macOS: ../update-environment-macos.sh
- Script Windows: ../update-environment.ps1
- Registro conversioni: ../../../docs/comuni/stato-strumenti.md
- Configurazione canonica: `project.json` → `execution.environment`
- Implementazione Python Linux: update-environment.py

**Ultimo aggiornamento:** 2026-12-27 — configurazione Linux migrata a `project.json` v2 tramite il lettore comune; suite aggiornata PASS in CI Linux (44 test updater, suite aggregata 11/11 gruppi, 0 FAIL); runtime aggiornato da eseguire sul clone Kubuntu. Le baseline Kubuntu/VM Ubuntu precedenti restano valide per la versione precedente, non certificano questa integrazione. Windows/macOS restano da migrare.
