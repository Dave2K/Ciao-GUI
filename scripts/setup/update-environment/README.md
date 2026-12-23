# update-environment

## Scopo e responsabilità

Conversione progressiva in Python dello strumento specifico Ciao-GUI:
- Linux/macOS: `scripts/setup/update-environment.sh`
- Windows: `scripts/setup/update-environment.ps1`

Ordine della migrazione: **Kubuntu/Linux → Windows → macOS**. In questa fase il nuovo Python è destinato soltanto a Linux. Bash e PowerShell restano disponibili fino al raggiungimento della parità funzionale e alla verifica su tutte e tre le piattaforme.

Questa cartella è la fonte canonica per progettazione, configurazione, inventario, stato e verifiche dello strumento. La documentazione Kubuntu contiene soltanto lo stato sintetico e il rimando a questa pagina.

## Struttura

```text
scripts/setup/update-environment/
├── update-environment.py
├── params.example.json
├── params.json                 # locale, non versionato
├── README.md                   # documentazione canonica
└── tests/
    ├── test_update_environment.py
    └── fixtures/
        └── params.test.json
```

`params.example.json` è il modello versionato; `params.json` è la configurazione operativa locale ed è escluso da Git tramite `**/params.json`. La fixture è una configurazione ridotta per i test. Il Python presente nello scaffold carica e valida la configurazione: non è ancora il sostituto operativo del Bash.

## Contratto JSON e CLI

- `platform` ammette `linux`, `windows`, `macos`; per ora è implementato soltanto `linux`.
- I target Linux sono `desktop`, `web`, `android`.
- Ogni target e ogni modulo ha un campo booleano `enabled`.
- Un modulo potrà essere eseguito soltanto se piattaforma, target e modulo sono tutti abilitati.
- Gli `enabled` sono impostati manualmente in questa fase; in futuro saranno governati dalla configurazione globale.
- Il JSON è l'unica fonte dei parametri operativi. L'unico argomento CLI ammesso è `-path FILE`, facoltativo, per selezionare il file JSON da caricare.
- Sintassi: `python3 scripts/setup/update-environment/update-environment.py -path {path/nomefile.json}`.
- Se `-path` è presente, il percorso relativo è risolto rispetto alla directory corrente da cui viene avviato il comando; sono accettati anche percorsi assoluti.
- Se `-path` è omesso, viene caricato `params.json` dalla cartella dello strumento (`scripts/setup/update-environment/params.json`).
- Il programma mostra il percorso effettivo del JSON caricato. Se il file predefinito non esiste, segnala il percorso cercato e non ripiega automaticamente sul modello.
- Per usare il modello versionato senza creare una copia locale, passare esplicitamente `-path scripts/setup/update-environment/params.example.json`.
- Non sono previsti prompt interattivi né parametri operativi posizionali.

### Politiche di versione

Per Trunk il modello usa `latest`. I manifest Web del progetto richiedono `>=0.22.2`: questo evita che il controllo interno di Trunk rifiuti una versione aggiornata, conservando il requisito minimo già verificato. L’aggiornamento alla release più recente non equivale però a una certificazione automatica di compatibilità: la build Web deve essere verificata dopo ogni aggiornamento effettivo.

Sono ammesse soltanto tre politiche:

| Politica | Semantica |
|---|---|
| `exact` | Installa o mantiene la versione indicata in `required_version`; se necessario è ammesso il downgrade alla versione richiesta. |
| `latest` | Segue l'ultima versione stabile della fonte ufficiale. Non effettua downgrade se la versione installata è più recente. È il valore predefinito se omesso. |
| `range` | Mantiene una versione nell'intervallo inclusivo `min_version`–`max_version`. Se quella installata è fuori intervallo, seleziona una versione disponibile compatibile; se non esiste, segnala errore senza installare una versione incompatibile. |

Per `range` entrambi gli estremi sono obbligatori e inclusivi. Non sono ammesse altre policy (per esempio `minimum` o `major`). Le versioni remote devono essere rilevate presso la fonte ufficiale del componente (APT, rustup, PyPI, Android SDK repository, distribuzione ufficiale Gradle, crates.io, VS Code Marketplace, ecc.).

## Classificazione dei programmi/eseguibili e operazioni

La progettazione viene riesaminata distinguendo la **categoria tecnica** del componente dal tipo di operazione da eseguire. Per i programmi invocati come eseguibili di sistema è stata individuata la categoria `executables`; ogni eseguibile mantiene il proprio identificativo e il proprio campo `enabled`. Installazione e aggiornamento sono operazioni distinte, con comandi separati. Questa direzione è concordata, mentre lo schema completo e la sua validazione devono ancora essere definiti.

### Prima analisi: eseguibile Rustup

È stata analizzata soltanto la gestione dell'eseguibile `rustup`, senza estendere questa conclusione alla toolchain Rust o agli altri componenti.

- `rustup --version` restituisce la versione locale del gestore Rustup. L'output comprende anche righe informative; per ottenere soltanto la prima riga occorre considerare che le informazioni aggiuntive sono emesse su stderr e unire i due flussi prima del filtraggio.
- Il comando di aggiornamento del gestore è `rustup self update`. Lo script Bash esistente usa proprio questo comando e, in caso di impossibilità, avvisa che Rustup potrebbe essere gestito da un package manager esterno.
- Per questa operazione non è stata definita una `version_policy`: l'aggiornamento viene delegato al comando nativo di Rustup, senza introdurre un secondo meccanismo di selezione/versionamento non necessario.
- Nel Bash esaminato non è presente un comando che installi Rustup quando è assente. Di conseguenza `install.command` resta da individuare e verificare; non va inventato né riempito con un segnaposto operativo.
- `rustup update stable` è un comando distinto: aggiorna la toolchain stable gestita da Rustup, non l'eseguibile Rustup stesso. Non viene incluso in questa prima analisi dell'eseguibile.

Il frammento attualmente supportato dai fatti verificati è quindi limitato all'aggiornamento:

```json
{
  "executables": {
    "rustup": {
      "enabled": true,
      "update": {
        "command": "rustup self update"
      }
    }
  }
}
```

Questo è un frammento di analisi, non ancora il modello JSON complessivo definitivo. La parte `install` sarà aggiunta soltanto dopo aver identificato e verificato il metodo effettivo d'installazione. Le altre categorie e gli altri eseguibili saranno ricavati dallo script Bash, uno alla volta, senza dedurre comandi o policy non verificati.

## Inventario iniziale Linux

L'inventario deriva dal confronto con `scripts/setup/update-environment.sh`. È una baseline da completare durante la conversione: non implica che i moduli siano già implementati.

| Target | Moduli presenti nel modello | Ambito |
|---|---|---|
| Desktop | `apt_packages`, `rust`, `rustfmt`, `clippy`, `vscode_extensions` | Dipendenze desktop Linux, Rust stable e strumenti Native/debug. |
| Web | `rust_wasm`, `trunk`, `pip`, `playwright`, `chromium`, `vscode_extensions` | WebAssembly, Trunk, virtualenv Python, Playwright/browser e debug WebAssembly. |
| Android | `rust_android`, `java`, `android_cli`, `android_sdk_cmdline_tools`, `android_platform_tools`, `android_emulator`, `android_platform`, `android_build_tools`, `android_ndk`, `android_system_image`, `gradle` | Target Rust Android, JDK, SDK/NDK, emulator, piattaforma, build tools, system image e Gradle. |

Le verifiche diagnostiche sono configurate separatamente nel blocco `checks` (repository, Linux, Rust, Web e Android); non sono moduli installabili.

### Aspetti da riesaminare

1. Python, strumenti CLI e pacchetti APT di base sono prerequisiti condivisi, ma i moduli sono collocati sotto i target. Definire come evitare duplicazioni e come garantire i prerequisiti quando un target è disabilitato.
2. Rust stable è condiviso da Desktop, Web e Android; i target Rust WebAssembly e Android sono specifici. Definire come gestire la dipendenza condivisa senza aggiornamenti duplicati.
3. Il JDK è necessario per Android, ma viene installato tramite package manager host: verificare la separazione fra pacchetto APT, versione Java effettiva e prerequisito Android.
4. Riesaminare la collocazione delle estensioni VS Code e verificare se mancano moduli rispetto allo script originale.
5. Confrontare puntualmente tutte le operazioni e diagnostiche Bash: fonti remote, casi di errore, cache, revisioni browser e verifiche finali.
6. Verificare la corrispondenza tra ogni voce JSON, modulo Python e adapter.

Questi sono punti aperti di inventario/progettazione, non comportamenti già implementati.

## Mappatura puntuale dello script Bash Linux

La tabella confronta le responsabilità effettive di `scripts/setup/update-environment.sh` con i moduli e i controlli del modello JSON. È una verifica documentale della copertura dichiarata, non prova che il nuovo Python esegua già queste operazioni.

| Responsabilità Bash Linux | Mappatura JSON attuale | Esito della revisione |
|---|---|---|
| APT: `build-essential`, `pkg-config`, `git`, `curl`, `python3`, `python3-venv`, librerie X11/Wayland/fontconfig, `openjdk-17-jdk`, `unzip`; `apt-get update` e installazione selettiva | `desktop.modules.apt_packages` contiene tutti tranne `openjdk-17-jdk`, che è in `android.modules.java.apt_package` | Copertura dei pacchetti presente. La collocazione dei prerequisiti condivisi è da rivedere: Web e Android possono essere abilitati senza Desktop, ma alcuni dipendono da Git, curl, unzip, Python o librerie comuni. |
| Aggiornamento di rustup e toolchain stable | `desktop.modules.rust` | Presente, ma Rust stable è prerequisito condiviso anche da Web e Android. |
| Componenti Rust `rustfmt` e `clippy` | `desktop.modules.rustfmt`, `desktop.modules.clippy` | Presenti; la loro appartenenza esclusiva a Desktop va verificata rispetto ai target effettivamente abilitati. |
| Target Rust WebAssembly `wasm32-unknown-unknown` | `web.modules.rust_wasm` | Presente. |
| Trunk e controllo della versione | `web.modules.trunk` con policy `latest` | Allineato: al 2026-12-23 l’ultima release stabile verificata è 0.22.2. I manifest accettano `>=0.22.2`, mantenendo il requisito minimo del progetto senza bloccare gli aggiornamenti successivi. La compatibilità di ogni nuova release resta da verificare con la build Web. |
| Python 3.11 o superiore per gli script E2E | Pacchetti `python3` e `python3-venv` in `desktop.modules.apt_packages`; `web.modules.playwright.python_version` contiene `3.11` | Requisito rilevato, ma non esiste ancora un modulo Python esplicito che governi installazione e controllo della versione host. La policy di versione non esprime da sola il requisito minimo 3.11. |
| Creazione virtualenv Web E2E e aggiornamento pip | `web.modules.playwright.venv`, `web.modules.pip` | Presenti nel modello; occorre definire se il modulo pip opera esclusivamente nel virtualenv e come viene creato/verificato l'ambiente. |
| Installazione/aggiornamento del pacchetto Playwright | `web.modules.playwright` | Presente con policy `latest`. |
| Dipendenze di sistema Playwright per Chromium (`playwright install-deps chromium`) | Nessun modulo distinto; potenziale responsabilità di `web.modules.chromium` | Da esplicitare: il comando installa dipendenze host tramite privilegi amministrativi e non coincide con il download dei browser. |
| Browser Chromium, Headless Shell e revisioni ausiliarie Playwright | `web.modules.chromium` | Presente in forma sintetica. Il comportamento da preservare è il confronto fra percorsi/revisioni richiesti da `playwright install --dry-run chromium` e inventario `playwright install --list`, installando solo ciò che manca. |
| Estensioni VS Code: OpenAI ChatGPT, Rust Analyzer, Slint, CodeLLDB, WASM DWARF | Liste in `desktop.modules.vscode_extensions` e `web.modules.vscode_extensions` | Tutte e cinque presenti e distribuite tra Desktop e Web. Il controllo Bash, però, verifica tutte le estensioni insieme dentro `check_rust`; i controlli vanno riallineati ai target/moduli abilitati. |
| Target Rust Android ARM64 e x86_64 | `android.modules.rust_android` | Presente. |
| JDK 17 (java e javac) | `android.modules.java`, policy `range`, pacchetto APT `openjdk-17-jdk` | Presente come installazione e requisito; verificare separatamente versione di `java` e `javac`, oltre alla selezione di `ANDROID_JAVA_HOME`. |
| Android CLI: individuazione ed esecuzione di `android update` | `android.modules.android_cli` | Presente come modulo nominale, ma va chiarito il rapporto con `android_sdk_cmdline_tools`: il CLI è anche il prerequisito usato per interrogare/installare i pacchetti SDK. |
| Android SDK Command-line Tools, Platform-Tools, Emulator | `android_sdk_cmdline_tools`, `android_platform_tools`, `android_emulator` | Presenti. Il CLI bootstrap è richiesto prima di poter interrogare l'inventario SDK. |
| Android SDK Platform 37.0 Beta, Build-Tools 37.0.0, NDK 30.0.16248370 | `android_platform`, `android_build_tools`, `android_ndk` | Presenti con versioni esatte e pacchetti SDK dichiarati. |
| System Image dell'AVD selezionato, fallback Google APIs Android 37.0 x86_64 | `android_system_image` | Presente. La selezione dipende da `image.sysdir.1` nel `config.ini` dell'AVD; il fallback è usato se la configurazione non è disponibile o non identifica una system image gestibile. |
| Gradle 9.3.1, archivio ufficiale, SHA-256, cache e verifica eseguibile | `android.modules.gradle` | Presente con URL e checksum. Restano da specificare nel comportamento dell'adapter la verifica dell'archivio e quella dell'installazione estratta. |

### Mappatura dei controlli diagnostici

| Controllo effettivo Bash | Gruppo JSON attuale | Lacuna o dettaglio da preservare |
|---|---|---|
| Root Git, presenza `Cargo.toml`/`Cargo.lock`, `cargo metadata --locked` | `checks.repository` | Copertura presente. |
| Integrità dpkg, `apt-get check`, unità systemd fallite, verifica journal | `checks.linux` | Copertura presente; mancano nell'elenco esplicito il controllo presenza pacchetti APT e la simulazione `apt-get -s install --only-upgrade`. |
| Rust MSRV 1.95, Cargo, toolchain stable, `rustup check`, rustfmt, clippy, target WASM | `checks.rust` | La lista attuale non esplicita MSRV e target WASM; `rustup_update` non equivale al controllo `rustup check`. Il controllo Trunk e quello delle estensioni sono attualmente incorporati in `check_rust` e vanno rappresentati separatamente. |
| Python >=3.11, virtualenv, versione Playwright, revisioni browser | `checks.web` | Versione Python e Playwright presenti; va mantenuta la verifica delle revisioni browser e dei componenti ausiliari, senza confonderla con la sola presenza di Chromium. |
| SDK root, NDK, JDK/java/javac, CLI, Platform, Build-Tools, ADB, Emulator, AVD, System Image, Gradle, target Rust Android | `checks.android` | La lista attuale non esplicita System Image, target Rust Android e confronto remoto/inventario dei pacchetti SDK. |
| Estensioni VS Code e confronto Marketplace | Attualmente inglobato in `check_rust` | Separare il controllo per gruppi Desktop/Web e rispettare gli abilitatori dei moduli. |

### Decisioni e lacune da risolvere prima degli adapter

1. **Dipendenze condivise:** definire come rappresentare Rust stable e i pacchetti host comuni senza collocarli sotto un target che può essere disabilitato mentre un altro target resta attivo. Non introdurre un quarto target `common` senza una decisione esplicita.
2. **Abilitazione effettiva:** la configurazione attuale contiene `platform` come stringa, mentre target e moduli hanno `enabled`. La regola concordata richiede che l'esecuzione rispetti piattaforma, target e modulo; il contratto deve chiarire come viene rappresentato l'eventuale stato `enabled` della piattaforma. Inoltre i controlli diagnostici devono rispettare i target/moduli disabilitati, salvo controlli globali esplicitamente dichiarati.
3. **Python host e virtualenv:** distinguere il prerequisito Python >=3.11, il pacchetto host, la creazione del virtualenv e l'aggiornamento pip al suo interno.
4. **Android CLI:** definire bootstrap e responsabilità, perché il comando `android` è necessario per installare/aggiornare il pacchetto Command-line Tools tramite l'inventario SDK.
5. **Diagnostica:** completare gli elenchi `checks` con tutti i controlli della tabella precedente e separare i controlli VS Code da quelli Rust.
6. **Trunk — decisione risolta:** usare `latest` per l’installazione e `>=0.22.2` nei manifest Web come requisito minimo. La versione 0.22.2 è stata verificata come ultima stabile il 2026-12-23; ogni release successiva dovrà essere validata con una build Web prima di considerare aggiornata la baseline di compatibilità.
7. **APT e privilegi:** documentare quali operazioni richiedono privilegi amministrativi, come vengono richiesti e come si comporta lo strumento se `sudo` non è disponibile o non può autenticarsi.

Le voci sopra sono lacune o decisioni aperte emerse dal confronto. Non sono state trasformate in codice né in nuove chiavi JSON in questa fase. La copertura va considerata completa solo dopo aver verificato anche lo script PowerShell e le differenze macOS nelle rispettive fasi della migrazione.

## Architettura prevista

- **Core:** caricamento/validazione JSON, valutazione degli abilitatori e coordinamento, senza conoscere i dettagli dei package manager.
- **Adapter:** rilevamento della versione installata, interrogazione della fonte ufficiale, confronto, selezione, installazione/aggiornamento e verifica finale.
- **Moduli:** componenti configurabili associati a un target.
- **Diagnostica:** stato iniziale, operazioni eseguite e controllo finale distinti.
- **Aggiornamento selettivo:** non installare indiscriminatamente; confrontare prima versione installata e versione disponibile/consentita. Per `range` non installare mai una versione fuori intervallo.

## Stato

| Fase | Stato |
|---|---|
| Cartella, modello JSON e fixture | PRESENTI |
| Caricamento e validazione JSON iniziale | PRESENTI NELLO SCAFFOLD |
| Inventario Linux Bash → JSON (prima revisione) | COMPLETATO; lacune e decisioni aperte registrate sopra |
| Adapter e confronto versioni remote | DA IMPLEMENTARE |
| Installazione/aggiornamento selettivo | DA IMPLEMENTARE |
| Diagnostica iniziale/finale equivalente | DA IMPLEMENTARE |
| Integrazione Web e Android | DA IMPLEMENTARE |
| Test scaffold configurazione su Kubuntu | Baseline precedente PASS: configurazione valida, 7/7 test (conferma utente 2026-12-23); il nuovo test CLI per `-path` senza valore è DA ESEGUIRE |
| Runtime installazione/aggiornamento toolchain su Kubuntu | NON ESEGUITO |
| Parità e verifica Windows | NON AVVIATE |
| Parità e verifica macOS | NON AVVIATE |
| Rimozione Bash/PowerShell | SOLO DOPO PARITÀ MULTIPIATTAFORMA |

I test della sola validazione JSON non certificano l'installazione o l'aggiornamento delle toolchain. Non attribuire PASS a prove non eseguite.

## Esecuzione

Dalla root del repository, per validare il modello versionato:

```bash
python3 scripts/setup/update-environment/update-environment.py -path scripts/setup/update-environment/params.example.json
```

Per usare la configurazione operativa locale predefinita:

```bash
python3 scripts/setup/update-environment/update-environment.py
```

Se non esiste ancora, crearla copiando il modello:

```bash
cp scripts/setup/update-environment/params.example.json scripts/setup/update-environment/params.json
```

`params.json` resta locale e non va aggiunto a Git. Il modello `params.example.json` può essere passato direttamente con `-path`, senza copiarlo e senza trasformarlo nella configurazione predefinita.

## Riferimenti

- Script Linux originale: [../update-environment.sh](../update-environment.sh)
- Script Windows originale: [../update-environment.ps1](../update-environment.ps1)
- Registro conversioni: [../../../docs/comuni/stato-strumenti.md](../../../docs/comuni/stato-strumenti.md)
- Roadmap configurazione/autorizzazione centralizzata: [../../../docs/generali/roadmap.md](../../../docs/generali/roadmap.md)

**Ultimo aggiornamento:** 2026-12-23 — documentata la risoluzione esplicita e predefinita del percorso JSON.
