# update-environment

## 1. Scopo

Convertire progressivamente in Python lo strumento specifico Ciao-GUI che oggi aggiorna e verifica l'ambiente di sviluppo:

- Linux e macOS: scripts/setup/update-environment.sh
- Windows: scripts/setup/update-environment.ps1

Ordine di migrazione deciso: **Kubuntu/Linux → Windows → macOS**. Gli script originali restano operativi e non vanno rimossi finché il programma Python non avrà raggiunto la parità funzionale e la verifica su ciascuna piattaforma.

Questa cartella è la fonte canonica per il progetto update-environment: modello JSON, analisi, decisioni, inventario, lacune e stato reale. Questo README deve permettere di riprendere il lavoro anche dopo un reset della memoria: descrive esplicitamente cosa esiste, cosa è stato analizzato, cosa è soltanto una proposta e qual è il prossimo passo.

## 2. Stato in breve — 2026-12-23

**Primo incremento Python implementato: selezione della piattaforma e del target, verifica degli abilitatori e visualizzazione della configurazione selezionata.** Non esegue ancora installazioni, aggiornamenti o verifiche runtime delle toolchain.

- La CLI richiede `--platform` e `--target` (uno o più target); accetta `-path FILE` facoltativo e `--silent` facoltativo.
- Senza `-path`, cerca `params.json` accanto allo script; non usa automaticamente `params.example.json`.
- Verifica l'esistenza e l'abilitazione della piattaforma e di tutti i target selezionati. La CLI rifiuta target duplicati o sconosciuti.
- Se almeno un target richiesto diverso da `common` è abilitato, include `common` una sola volta e per primo, se presente e abilitato; poi elabora i target abilitati nell'ordine CLI. I target disabilitati vengono sempre riportati come saltati, senza bloccare gli altri. Se tutti i target richiesti sono disabilitati, non seleziona `common`.
- Rispetta `modules.orders`, rifiuta riferimenti a moduli inesistenti e applica `enabled` a moduli e componenti annidati. Un campo `enabled` assente equivale a `true`.
- `--silent` sopprime l'output ordinario; gli errori restano su stderr.
- Il Python visualizza i moduli e i dettagli dichiarati nel JSON, ma non rileva ancora versioni installate/disponibili e non esegue comandi.
- Bash e PowerShell restano gli strumenti operativi delle task VS Code fino alla parità funzionale multipiattaforma.
- La suite Python contiene 29 test. Su Kubuntu il 2026-12-23 la riesecuzione ha restituito **29/29 PASS** (`Ran 29 tests` / `OK`), dopo la correzione della forma singolare/plurale dei messaggi per target sconosciuti e della diagnostica dei target disabilitati. La CLI multi-target reale, invocata con `desktop web android` e `params.example.json`, ha restituito exit code 0 e selezionato `common` una sola volta, seguito dai tre target nell'ordine richiesto. La CLI resta in modalità di sola visualizzazione: non esegue installazioni o modifiche.

Non confondere la visualizzazione della configurazione dichiarata con il rilevamento di aggiornamenti effettivamente disponibili o con l'esecuzione di un aggiornamento.

## 3. File e responsabilità

- params.example.json: modello versionato in revisione.
- params.json: configurazione operativa locale, non versionata. Non deve essere aggiunta a Git.
- update-environment.py: scaffold Python di caricamento/validazione; non è ancora il sostituto operativo.
- tests/: test dello scaffold. I test di configurazione non certificano l'installazione delle toolchain.
- README.md: registro canonico e memoria operativa del lavoro.

Lo script Bash e quello PowerShell restano fuori da questa cartella e sono le baseline comportamentali da confrontare.

## 4. Contratto generale e direzioni concordate

1. Le impostazioni e l'inventario dei componenti risiedono nel JSON; la CLI seleziona soltanto il contesto di esecuzione e il livello di output.
2. `--platform` e `--target` sono obbligatori; `--target` accetta uno o più nomi nella stessa invocazione.
3. `-path FILE` è facoltativo e seleziona un file JSON alternativo.
4. `--silent` è facoltativo e sopprime tutti i messaggi ordinari, lasciando visibili soltanto gli errori su stderr.
5. In assenza di `-path`, il programma cerca `params.json` accanto allo strumento. Non deve ripiegare silenziosamente su `params.example.json`.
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
update-environment.py --platform PLATFORM --target TARGET [TARGET ...] [-path FILE] [--silent]
```

- Piattaforme ammesse: `linux`, `windows`, `macos`.
- Ogni target deve essere definito nella piattaforma selezionata; sono ammessi più target separati da spazi.
- Una piattaforma disabilitata termina senza errore e senza elaborare moduli. I target disabilitati vengono saltati individualmente; gli altri target richiesti continuano.
- I moduli disabilitati e i componenti annidati disabilitati vengono esclusi dalla visualizzazione.
- Una configurazione malformata, un target sconosciuto o un modulo ordinato ma non definito producono errore e codice di uscita 2.
- La modalità silenziosa non nasconde gli errori.

Esempi:

```bash
python3 update-environment.py --platform linux --target desktop
python3 update-environment.py --platform linux --target web --silent
python3 update-environment.py --platform linux --target android -path /percorso/params.json
python3 update-environment.py --platform linux --target desktop web android
```

L'output descrive esclusivamente la configurazione selezionata. Il rilevamento delle versioni e l'esecuzione delle operazioni restano fuori da questo incremento.

## 5. Modello JSON: struttura effettiva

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

Con ordine esplicito: `"orders": ["common", "web", "desktop"]`. L'ordine automatico e quello esplicito sono risolti dal validatore; il programma Python resta uno scaffold e non esegue ancora installazioni o aggiornamenti.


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
- executables.rust: aggiornamento dell'eseguibile Rustup tramite rustup self update.
- components.rust: toolchain stable e componenti rustfmt e clippy; l'aggiornamento della toolchain è distinto dall'aggiornamento del gestore Rustup.
- executables.vscode: installazione/aggiornamento del pacchetto VS Code tramite APT.
- vscode.extensions: elenco delle estensioni richieste dal progetto, separato dall'installazione dell'applicazione VS Code.

Per VS Code il modello dichiara apt-get update prima dell'installazione/aggiornamento e apt-get install code per installare; --only-upgrade evita di installare il pacchetto se assente durante la fase di solo aggiornamento. **Prerequisito da verificare:** il repository APT ufficiale di Microsoft e la relativa chiave devono essere già configurati. Questi comandi non configurano da soli la sorgente Microsoft. apt-get update aggiorna gli indici APT dell'host, non aggiorna tutti i pacchetti installati.

Per Rustup non è dichiarato un comando install nel modello. Lo script Bash legacy si interrompe se rustup non è presente e indica di installare Rust dalla fonte ufficiale. Il comando standard di bootstrap via rustup-init era presente in una precedente bozza JSON, ma non fa parte del comportamento verificato dello script legacy e non va trattato come decisione approvata. L'installazione iniziale di Rustup resta quindi una lacuna da decidere esplicitamente.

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

Il Bash confronta le directory/revisioni richieste da playwright install --dry-run con l'inventario playwright install --list e verifica che le directory esistano. Non basta controllare che il pacchetto Python Playwright o un generico eseguibile Chromium sia presente.

L'uso di sudo per install-deps è un requisito di privilegi da rappresentare esplicitamente. La creazione del virtualenv e l'installazione pip devono essere operazioni distinte. Va inoltre chiarito se Python host è un prerequisito comune o un prerequisito del solo target Web.

Trunk: la documentazione precedente registrava come decisione l'uso della policy latest, mantenendo >=0.22.2 nei manifest del progetto e verificando la build Web dopo ogni aggiornamento effettivo. Il JSON attuale, però, contiene ancora version 0.22.2 e non esprime esplicitamente version_policy o min_version: esiste quindi una discrepanza fra decisione documentata e configurazione. Prima dell'adapter bisogna rappresentare nel JSON la policy latest e il requisito minimo >=0.22.2, senza interpretare il valore 0.22.2 attuale come prova che la policy sia già stata applicata.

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

Il modello attuale ha una voce cli con update_command android update, ma questo non descrive in modo sufficiente il bootstrap. Lo script Bash cerca un eseguibile android già presente nel SDK e termina con errore se non lo trova. Solo dopo il bootstrap del CLI può interrogare l'inventario SDK e installare/aggiornare i pacchetti. La CLI moderna effettivamente disponibile e i comandi SDK vanno verificati prima di definire la configurazione definitiva: non presumere che android update sia il comando corretto per aggiornare Command-line Tools.

sdkmanager è fornito dal pacchetto Android SDK Command-line Tools. È il gestore dei pacchetti SDK, ma non risolve da solo il proprio bootstrap o il proprio aggiornamento. La procedura deve distinguere:
1. reperimento/installazione iniziale dei Command-line Tools;
2. invocazione di sdkmanager;
3. aggiornamento dei pacchetti gestiti da sdkmanager;
4. aggiornamento del pacchetto Command-line Tools stesso.

La selezione della system image dipende dal file config.ini dell'AVD e dal valore image.sysdir.1. Il fallback dichiarato è Google APIs Android 37.0 x86_64. Il modello deve descrivere come individuare l'AVD selezionato e come gestire un'immagine diversa dal fallback.

Gradle viene scaricato dall'URL dichiarato, verificato con SHA-256, estratto nella cache del repository e verificato tramite esecuzione della versione attesa. Il modello contiene già URL, checksum e percorsi, ma la semantica di cache, file temporanei, download interrotto e verifica dell'archivio deve essere definita nel contratto dell'adapter.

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

## 6. Inventario dei comportamenti legacy da preservare

### Linux/macOS Bash

Lo script Bash:
- rifiuta sistemi diversi da Linux/macOS e richiede rustup e cargo già presenti;
- verifica la root Ciao-GUI e i file Cargo.toml/Cargo.lock;
- esegue diagnostica iniziale non bloccante, poi aggiornamenti mirati e diagnostica finale;
- su Linux gestisce APT, Python, Rust stable, componenti Rust, target WASM e Android, Trunk, Playwright/Chromium, estensioni VS Code, Android SDK/NDK/JDK, Gradle;
- su macOS gestisce Homebrew, Bash moderno, XcodeGen, ios-deploy, Python, OpenSSL, target Rust iOS e verifica Xcode;
- non esegue aggiornamenti generali del sistema operativo;
- confronta lo stato installato prima di scaricare o aggiornare;
- verifica checksum Gradle e revisioni browser Playwright;
- tratta le estensioni VS Code con confronto della versione installata e Marketplace, saltando aggiornamenti se il Marketplace non è consultabile o le versioni non sono confrontabili;
- su repository macOS montato via SMB controlla core.filemode.

La revisione puntuale Linux ha rilevato che il Bash non installa Rustup quando manca: termina prima della fase di correzione. Questo è diverso dal comando curl | sh presente in una precedente bozza del JSON.

### Confronto funzionale Linux: Bash legacy e Python

**Esito della revisione statica del branch `da-sistemare` (2026-12-23): parità non raggiunta.** Il confronto riguarda `scripts/setup/update-environment.sh`, `scripts/setup/update-environment/update-environment.py`, `params.example.json` e i test Python. Non è stata eseguita la task Bash né sono state eseguite installazioni durante questa revisione.

| Area / fase | Bash Linux attuale | Python attuale | Esito |
|---|---|---|---|
| Prerequisiti e bootstrap | Verifica host Linux/macOS, richiede `rustup` e `cargo` già nel PATH; individua la root Git e controlla `Cargo.toml`/`Cargo.lock`. | Carica e valida JSON; non controlla host, PATH, root Git, file Cargo o prerequisiti runtime. | ASSENTE in Python |
| Diagnostica iniziale/finale | Esegue precheck non bloccante, conteggia OK/avvisi/errori e ripete i controlli dopo le correzioni. | Nessuna diagnostica runtime o riepilogo. | ASSENTE in Python |
| APT e integrità host | Controlla dpkg, dipendenze APT, systemd/journal, pacchetti richiesti e aggiornamenti simulati; poi esegue `apt-get update` e installa il set Linux esplicito. | Visualizza i dati JSON dei gruppi `common/apt`, `desktop/apt` e `android/apt`; non interroga né modifica APT. | Solo inventario/selezione |
| Rustup e Rust stable | Aggiorna Rustup (senza bootstrap se assente), esegue `rustup update stable`, controlla MSRV 1.95, toolchain attiva e workspace Cargo. | Il JSON descrive `rustup self update` e `rustup update stable`; Python non esegue né verifica questi comandi. | Solo inventario/selezione |
| Componenti e target Rust | Verifica e installa se mancanti `rustfmt`, `clippy`, WASM e i target Android ARM64/x86_64. | Filtra `enabled` e visualizza le liste dichiarate; non interroga rustup né installa componenti/target. | Solo inventario/selezione |
| Trunk | Rileva la versione installata e installa esattamente 0.22.2 solo se diversa/assente. | JSON dichiara 0.22.2 e il comando Cargo; nessun rilevamento o comando eseguito. | Solo inventario/selezione |
| Playwright e browser | Solo Linux: verifica Python >=3.11, virtualenv, versione Playwright, revisioni Chromium/Headless Shell/componenti ausiliari con `--dry-run` e `--list`; installa/aggiorna e ricontrolla. | JSON dichiara virtualenv, pacchetto, browser e comandi; nessuna verifica revisioni, privilegi o installazione. | Solo inventario/selezione |
| Estensioni VS Code | Legge versioni installate, interroga Marketplace, confronta versioni e installa/aggiorna selettivamente; non forza l'aggiornamento se il Marketplace non è verificabile. | JSON elenca gli ID; nessuna interrogazione Marketplace, confronto o installazione. | Solo inventario/selezione |
| Pacchetto VS Code | Bash verifica la CLI `code` e le estensioni, ma non installa il pacchetto VS Code tramite APT. | JSON contiene anche comandi APT di install/update per `code` in `common/executables.vscode`. | DISCREPANZA: il JSON propone un'operazione non presente nel Bash |
| Android SDK/JDK/NDK/Gradle | Verifica JDK 17, SDK, CLI Android, ADB, Emulator, AVD e system image; aggiorna CLI e pacchetti SDK confrontando inventario installed/available; verifica Gradle 9.3.1 e SHA-256 prima del download/estrazione. | JSON descrive JDK/unzip, SDK, CLI, pacchetti, system image e Gradle con checksum/percorsi; Python non rileva, scarica, verifica o installa nulla. | Solo inventario/selezione; bootstrap CLI da definire |
| Gestione errori e privilegi | Usa `sudo` per APT e dipendenze Playwright; interrompe le fasi critiche, mantiene avvisi per estensioni e controlla la diagnostica finale. | Gestisce errori di parsing/configurazione e codice 2; non gestisce privilegi, errori dei comandi o risultati parziali. | ASSENTE in Python |
| Selezione dei target | Non espone `--platform`/`--target`: su Linux esegue il flusso completo Desktop, Web e Android. | Seleziona uno o più target, applica `enabled` e ordina i gruppi; nessun adapter operativo è collegato. | Nuovo comportamento Python, non equivalente al flusso Bash |

#### Disallineamenti di modello da risolvere

1. Il Bash Linux installa in un'unica operazione APT il set comune, desktop e Android (inclusi JDK 17 e unzip); il JSON li separa per gruppo. La selezione per target deve preservare le dipendenze effettivamente condivise senza installare componenti di target non richiesti.
2. Bash aggiorna le estensioni VS Code se la CLI è disponibile, ma non installa il pacchetto `code`; il JSON contiene invece comandi APT per installarlo/aggiornarlo. Non implementare questi comandi come comportamento legacy senza una decisione esplicita.
3. Il Bash installa la release stabile più recente di Trunk senza pin esatto; le configurazioni del progetto mantengono il requisito minimo `>=0.22.2`. Il comportamento di aggiornamento è allineato alla policy comune `latest`.
4. Il Bash usa l'eseguibile `android` e i sottocomandi `update` e `sdk list/install`; la configurazione dichiara `android update` ma non formalizza bootstrap, identificazione della CLI, formato dell'inventario e aggiornamento dei Command-line Tools. Questi aspetti non sono ancora un contratto verificato.
5. Il Bash esegue sempre tutti i controlli e tutte le correzioni Linux, indipendentemente da un target selezionato perché non dispone di selezione target. Il nuovo comportamento multi-target deve invece limitare controlli e operazioni ai target abilitati richiesti e alle loro dipendenze.
6. Il precheck Bash considera alcuni problemi riparabili come avvisi e li rivaluta come errori nel postcheck; la CLI Python non ha ancora un modello di severità o stato delle operazioni.

**Conclusione:** i 29 test PASS certificano soltanto parsing, validazione, selezione, ordinamento e visualizzazione del JSON. Non certificano alcuna delle responsabilità operative elencate sopra. La parità Linux è **NON RAGGIUNTA**.

#### Ordine di conversione proposto

1. Definire il contratto di diagnostica e il modello dei risultati (OK, avviso, errore, riparabile, non applicabile), inclusa la distinzione precheck/postcheck.
2. Completare il gruppo Linux `common`: prerequisiti/root, Git e workspace, APT comune, Rustup/Rust stable, componenti Rust e VS Code extensions. Separare esplicitamente l'installazione del pacchetto VS Code, che non è comportamento del Bash.
3. Convertire `desktop`, `web` e `android` come adapter isolati, rispettando selezione target, dipendenze e ordine CLI.
4. Aggiungere test con comandi esterni simulati e verifiche runtime controllate; confrontare output, decisioni di aggiornamento e codici di uscita con Bash.
5. Eseguire il flusso reale su Kubuntu solo dopo il completamento dei test simulati; mantenere Bash come percorso operativo fino alla parità verificata.

### Windows PowerShell

Lo script PowerShell:
- richiede rustup e cargo già presenti;
- verifica Python 3.11+ e può installare/aggiornare Python con winget;
- aggiorna Rust stable, rustfmt, clippy e target WASM;
- installa/aggiorna ultima release stabile di Trunk;
- aggiorna Playwright e Chromium, verificando le revisioni richieste;
- richiede PLAYWRIGHT_BROWSERS_PATH configurato;
- consulta Marketplace per installare/aggiornare le estensioni VS Code;
- installa/aggiorna Git tramite winget;
- aggiorna le istanze Visual Studio con MSVC usando Visual Studio Installer;
- riconosce 3010 come aggiornamento riuscito che richiede riavvio;
- esegue verifica finale e segnala errori.

Non c'è ancora una mappatura completa di ogni funzione PowerShell verso il JSON.

## 7. Lacune e decisioni ancora aperte

### Bloccanti per la definizione dello schema

1. Definire un contratto uniforme per piattaforma, target, modulo, categoria, ordine di esecuzione e abilitazione. In particolare, stabilire dove risiede l'abilitazione della piattaforma e come i controlli diagnostici rispettano i target disabilitati.
2. Definire in modo coerente categorie distinte per package manager, eseguibili, toolchain/componenti, target di compilazione, estensioni e requisiti esterni.
3. Definire dipendenze e prerequisiti condivisi: Git, curl, Python, Rust stable, JDK, unzip e librerie host non devono dipendere accidentalmente dal target Desktop.
4. Definire bootstrap dei gestori: Rustup, Homebrew, winget, Android Command-line Tools/sdkmanager e repository APT VS Code.
5. Definire install, update, verify e uninstall solo dove realmente necessario; non presumere che ogni componente supporti tutte le operazioni.
6. Definire privilegi, elevazione, richiesta password, non-interattività e comportamento in assenza di sudo/UAC.
7. Definire gestione errori: operazione non disponibile, fonte remota irraggiungibile, versione non confrontabile, riavvio richiesto, checksum errato, installazione parziale e rollback/cleanup.
8. Definire come rappresentare cache, download temporanei, checksum, percorsi per host/architettura e variabili d'ambiente usate per individuare installazioni esistenti.
9. Separare prerequisito minimo da versione desiderata e policy di aggiornamento. Esempio: Python >=3.11 non significa necessariamente fissare Python 3.11.
10. Separare il controllo della presenza di un componente dal controllo di compatibilità con il progetto.

### Lacune Linux

- Stabilire se Rustup deve essere installato automaticamente o se resta un prerequisito esterno; non confondere bootstrap con self-update.
- Completare il contratto di toolchain stable, componenti rustfmt/clippy e target WASM/Android.
- Spostare/centralizzare i pacchetti APT condivisi e chiarire il requisito Python host.
- Verificare la sorgente APT VS Code, la chiave e il bootstrap della repository Microsoft.
- Definire l'installazione delle estensioni VS Code separatamente dall'applicazione e il confronto Marketplace.
- Definire il bootstrap Android Command-line Tools e il comando effettivo sdkmanager; chiarire che sdkmanager non aggiorna automaticamente se stesso.
- Separare Android CLI, Command-line Tools e pacchetti SDK.
- Esplicitare privilegi Playwright install-deps.
- Completare la selezione AVD/system image e i casi di fallback.
- Formalizzare cache, download, checksum e verifica Gradle.
- Completare i controlli diagnostici: pacchetti APT, Rust MSRV, toolchain, componenti, target per ogni target attivo, Trunk, estensioni, revisioni Playwright, SDK, NDK, JDK, ADB, Emulator, AVD, system image, Gradle.
- Verificare che ogni check rispetti gli abilitatori, evitando controlli Web/Android quando quei target sono disabilitati.

### Lacune macOS

- Verificare bootstrap Homebrew e comportamento su Intel/Apple Silicon.
- Definire aggiornamento/installazione Bash, Python e formule Homebrew.
- Distinguere strumenti gestibili da Homebrew da Xcode e componenti Apple.
- Definire la matrice target Rust simulator/device in base all'architettura.
- Analizzare i requisiti iOS 15/16 per ios-deploy.
- Decidere se e come integrare Web E2E.
- Formalizzare controlli filesystem e repository SMB.

### Lacune Windows

- Verificare bootstrap e disponibilità winget.
- Definire comportamento Python installato per utente e aggiornamento del package ID.
- Distinguere installazione VS Code, CLI code ed estensioni.
- Definire gestione di PATH dopo installazione Python e riapertura terminale.
- Formalizzare PLAYWRIGHT_BROWSERS_PATH e directory browser.
- Definire installazione iniziale di Visual Studio Build Tools, non soltanto aggiornamento delle istanze esistenti.
- Verificare Windows SDK e percorsi per architetture/configurazioni differenti.
- Mappare tutti i controlli PowerShell e i codici di uscita.

## 8. Stato delle attività

| Area | Stato reale |
|---|---|
| Struttura cartella, modello e fixture | PRESENTI |
| CLI Python e selezione configurazione | IMPLEMENTATE; seleziona platform/target, applica enabled, visualizza moduli; non operativo per install/update |
| Linux common: separazione Rustup/toolchain/VS Code | STRUTTURA AGGIORNATA NEL MODELLO; semantica da validare |
| Linux desktop | INVENTARIO PRESENTE; analisi parziale |
| Linux web | INVENTARIO PRESENTE; analisi parziale |
| Linux Android | INVENTARIO PRESENTE; bootstrap e CLI incompleti |
| Revisione Linux Bash rispetto al modello | CONFRONTO FUNZIONALE STATICO COMPLETATO; differenze Bash/Python e ordine di conversione registrati; parità NON RAGGIUNTA |
| Revisione PowerShell rispetto al modello | INVENTARIO INIZIALE; confronto dettagliato da completare |
| Revisione macOS Bash rispetto al modello | INVENTARIO INIZIALE; confronto dettagliato da completare |
| Semantica `targets.orders` e `modules.orders` | IMPLEMENTATA; ordini e riferimenti sconosciuti validati; test inclusi nella baseline 24/24 PASS in runtime Linux |
| Schema multipiattaforma definitivo | NON DEFINITO |
| Adapter package manager/eseguibili | NON IMPLEMENTATI |
| Rilevamento versioni remote | NON IMPLEMENTATO |
| Installazione/aggiornamento selettivo Python | NON IMPLEMENTATI |
| Diagnostica equivalente Python | NON IMPLEMENTATA |
| Rilevamento e test runtime delle toolchain | NON IMPLEMENTATI; il primo incremento non invoca comandi di sistema |
| Parità Linux | NON RAGGIUNTA |
| Parità Windows | NON AVVIATA |
| Parità macOS | NON AVVIATA |
| Rimozione Bash/PowerShell | NON CONSENTITA FINO ALLA PARITÀ MULTIPIATTAFORMA |

### Test del primo incremento

- Suite CLI/configurazione su Kubuntu, 2026-12-23: **24/24 PASS** (`Ran 24 tests` / `OK`), inclusi i test di selezione dei tre target Linux sulla configurazione reale.
- CLI su Kubuntu, 2026-12-23: `--platform linux --target desktop -path params.example.json` conclusa con exit code 0; selezionati nell'ordine `common/apt`, `common/executables`, `common/components`, `common/vscode`, `desktop/apt`. La modalità di sola visualizzazione ha confermato che non sono state eseguite installazioni o modifiche.
- Nessun test esegue installazioni, aggiornamenti o comandi di sistema.

## 9. Prossimo lavoro — sequenza

**Stato: ATTIVITÀ PARCHEGGIATA su richiesta dell'utente (2026-12-23).** L'utente non è al PC; non sono richieste né previste verifiche sul clone locale o sull'ambiente Kubuntu in questa fase. La ricognizione statica Bash/Python Linux è completata e documentata; nessun codice operativo è stato modificato. Riprendere da qui quando l'utente torna al PC, senza ripetere il confronto già concluso:

- definire il contratto diagnostico (precheck/postcheck, severità e risultati);
- risolvere le discrepanze tra Bash e JSON e le dipendenze del gruppo Linux `common`;
- quindi implementare e testare gli adapter Python, mantenendo Bash come baseline operativa.

1. Definire il contratto di diagnostica (precheck/postcheck, severità e risultati) e le dipendenze del gruppo Linux `common`, risolvendo prima le discrepanze tra Bash e JSON.
2. Convertire il gruppo Linux `common` in adapter Python testabili, senza introdurre un rilevamento universale delle versioni: ogni componente deve avere una strategia specifica e verificabile.
3. Convertire separatamente Linux `desktop`, `web` e `android`, mantenendo selezione target, dipendenze condivise, idempotenza e verifica finale.
4. Confrontare test simulati e poi runtime con Bash su Kubuntu; mantenere Bash operativo fino alla parità funzionale verificata. Affrontare Windows e macOS secondo la sequenza di migrazione.

## 10. Regole di lavoro

- Prima di ogni sessione rileggere questo README e params.example.json dal branch remoto da-sistemare. Sono la fonte di verità; i riassunti di conversazione non sostituiscono i file.
- Procedere un gruppo alla volta. Non considerare completato un gruppo solo perché compare nel JSON.
- Non inventare comandi o versioni. Se un comando non è verificato, registrare la lacuna.
- Distinguere chiaramente decisioni approvate, ipotesi, proposte e modifiche effettivamente applicate.
- Modificare Python e test soltanto su richiesta esplicita dell'utente; la fase CLI/selezione è stata autorizzata.
- Non convertire le task VS Code agli script Python finché non è raggiunta la parità funzionale del rispettivo host.
- Effettuare commit quando l'utente lo richiede esplicitamente; non includere file estranei.
- Dopo ogni commit rileggere i file dal branch remoto e verificare commit, struttura e contenuto.
- Non dichiarare test o verifiche non eseguiti.

## 11. Riferimenti

- Script Linux/macOS: ../update-environment.sh
- Script Windows: ../update-environment.ps1
- Registro conversioni: ../../../docs/comuni/stato-strumenti.md
- Configurazione JSON: params.example.json
- Scaffold Python: update-environment.py

**Ultimo aggiornamento:** 2026-12-23 — confronto statico funzionale Bash/Python Linux completato; parità non raggiunta. Attività successiva parcheggiata su richiesta dell'utente in attesa della disponibilità del PC; ripresa dal contratto diagnostico Linux common.
