# Audit della centralizzazione dei pacchetti e della toolchain

**Data:** 2026-12-29  
**Branch:** `feat/macos-python-scripts`  
**Revisione:** commit `b777880e`  
**Ambito:** configurazione dei componenti gestiti dagli updater Linux, macOS e Windows e distinzione tra pacchetti host e SDK Android.

## Esito

La centralizzazione è **parziale**: gli updater Python correnti Linux e macOS consumano le dichiarazioni pertinenti di `project.json`; l'updater PowerShell Windows è ancora autonomo e contiene valori ripetuti nel codice, benché il manifest dichiari già parte delle stesse policy. Non esiste quindi ancora una singola fonte effettiva per tutti i sistemi.

## Matrice delle evidenze

| Host / target | Fonte dichiarativa | Consumer effettivo | Esito |
|---|---|---|---|
| Linux host | `execution.environment.platform.linux.targets` in `project.json`: `common.modules.apt.update_command` e pacchetti APT dei moduli `common`, `desktop`, `android`; repository e comandi VS Code; requisito Python, Rust, Trunk e Playwright | `scripts/setup/update-environment/update-environment.py` consuma il comando configurato di refresh indici, raccoglie e deduplica i pacchetti dei soli target selezionati e usa i comandi VS Code dichiarati. L'upgrade APT è limitato al pacchetto `code` con `--only-upgrade`; non viene invocato `apt-get upgrade` globale. | **CENTRALIZZATO — runtime verificato:** 86/86 test e job updater desktop/Web PASS nella [CI PR #658](https://github.com/Dave2K/Ciao-GUI/actions/runs/52496284768), commit `1025afc394e687fd8d6fac25eb2a936795c9beef`; refresh degli indici e `--check-only` finale confermati nei log. |
| Android SDK | `linux.targets.android.modules.sdk.packages`, configurazione JDK e system image in `project.json` | L'updater Linux installa i pacchetti SDK dichiarati e seleziona dinamicamente Platform, Build-Tools, NDK e system image stabili dal catalogo Android. I pacchetti APT `default-jdk` e `unzip` sono prerequisiti dell'host Linux, non pacchetti installati dentro l'AVD. | **CENTRALIZZATO** nella preparazione toolchain; runtime AVD resta una verifica distinta. |
| macOS host | `execution.environment.platform.macos.targets`: formule Homebrew e policy, comando `brew update`, comandi/componenti/target Rust, requisiti Xcode, installazione Trunk e formula/interprete/pacchetti Playwright | Il task VS Code macOS seleziona `scripts/setup/update-environment-macos.py`. `macos_environment_settings()` deriva formule e policy dai moduli abilitati in `project.json`; gli aggiornamenti Homebrew e Rust, Trunk e Playwright usano quei dati. | **CENTRALIZZATO** nel percorso Python attivo. |
| Windows host | `execution.environment.platform.windows.targets`: Python `package_id`, versione minima, scope e policy update; Git `package_id`; Visual Studio `product_id`, componenti e argomenti; Trunk e Playwright | La task VS Code Windows richiama `scripts/setup/update-environment.ps1`. Il file non contiene riferimenti a `project.json` né parsing JSON: mantiene nel codice gli ID Winget `Python.Python.3.11` e `Git.Git`, le soglie Python e parte dei parametri di Visual Studio/Playwright. | **NON CENTRALIZZATO**: configurazione duplicata tra manifest e PowerShell. |

## Riscontri specifici

### Linux e Android

L'updater Linux legge `apt.packages` soltanto dai moduli abilitati dei target selezionati. Il comando `common.modules.apt.update_command` in `project.json` è la fonte del refresh degli indici ed è consumato anche quando occorre installare GPG o aggiornare VS Code. L'installazione usa l'elenco deduplicato dei pacchetti dichiarati nei moduli selezionati. Per VS Code, i comandi dedicati installano il pacchetto `code` oppure lo aggiornano con `apt-get install --only-upgrade`: non viene invocato `apt-get upgrade` generale. La diagnostica simula gli eventuali aggiornamenti dei soli pacchetti richiesti, senza applicarli. La CI PR [#658](https://github.com/Dave2K/Ciao-GUI/actions/runs/52496284768) sulla head `1025afc394e687fd8d6fac25eb2a936795c9beef` conferma 86/86 test, aggiornamento runtime desktop/Web e controllo finale `--check-only` PASS.

I pacchetti SDK Android sono una configurazione separata dai pacchetti APT dell'host. La selezione delle versioni Android stabili è dinamica e basata sul catalogo SDK, non su un pin statico del manifest.

I comandi `apt-get update` / `apt-get install` presenti in `.github/workflows/ci.yml` preparano i runner GitHub-hosted effimeri con le dipendenze necessarie ai job Linux/Android. Sono bootstrap della CI, separati dall'updater dell'ambiente dell'utente e non costituiscono un aggiornamento globale del sistema del progetto.

### macOS

Il percorso operativo corrente è l'updater Python. Le formule Homebrew sono raccolte dai target abilitati e le policy specifiche (per esempio requisito major Bash e build da sorgente su Intel) sono lette dalla configurazione. Il file `update-environment-macos.sh` conserva comandi e liste precedenti, ma non è il comando della task VS Code macOS corrente: non va considerato il consumer attivo del manifest.

### Windows

La task `30 UPDATE - Verifica e aggiorna ambiente` usa il file PowerShell. Una scansione del file (1.260 righe) non ha trovato `project.json` né `ConvertFrom-Json`; gli ID e le soglie che il manifest dichiara sono ripetuti nel codice. Sono inoltre presenti quattro blocchi di circa 239 righe con struttura quasi identica; il primo e il terzo sono identici, il secondo e il quarto differiscono soltanto per una frase diagnostica sulla versione Trunk. Il rilievo è statico: non viene dedotto che quei blocchi siano stati eseguiti quattro volte.

La documentazione Windows descrive la task e il comportamento dell'updater, ma non rimuove la divergenza tra dichiarazioni JSON e consumer PowerShell. Non è stato eseguito un aggiornamento runtime Windows in questo audit.

## Policy di versione effettivamente dichiarate

Le policy attuali sono per lo più **soglie minime o canali mobili**, non pin esatti delle release. I requisiti che incidono sulla compatibilità del progetto sono:

| Componente | Policy dichiarata | Nota sul consumer |
|---|---|---|
| Rust / MSRV | `Cargo.toml` → `workspace.package.rust-version = 1.95`; toolchain `stable`, componenti `rustfmt`/`clippy` e target per host | Linux legge l'MSRV dal manifest Cargo. Windows ripete il minimo `1.95.0` nel PowerShell e anche in `project.json`: tre dichiarazioni da mantenere coerenti. Il canale `stable` non è un pin esatto. |
| Python | Linux minimo `3.11.0`; Windows minimo `3.11.0` e ID Winget `Python.Python.3.11`; Playwright macOS minimo `3.14.0`, formula `python@3.14` ed eseguibile `python3.14` | Linux e macOS leggono le rispettive policy dichiarate. Windows ripete il minimo e l'ID Winget nel PowerShell senza leggerli dal manifest. |
| Trunk | `version: latest` con compatibilità minima `0.22.2` su Linux, macOS e Windows | Linux e macOS confrontano la versione installata col minimo. Windows installa la release stable più recente e ne controlla il formato, ma il PowerShell non legge né verifica la soglia `0.22.2` di `project.json`. |
| JDK per Android | `minimum_major_version: 17` | È una soglia di compatibilità; i pacchetti SDK `cmdline-tools/latest`, `platform-tools` ed `emulator` seguono il catalogo Android stabile, non un pin numerico statico. |
| Bash Homebrew macOS | `minimum_major_version: 4`, formula `bash` | Viene verificata la major minima; patch/minor restano mobili. |
| Playwright | Pacchetto `playwright` aggiornato con pip; browser `chromium` e componenti/revisioni associati all'inventario della versione installata | Nessuna versione pip esatta è fissata. La coerenza browser viene verificata tramite dry-run/list e installando le revisioni richieste dalla versione effettivamente installata. Il minimo Python è separato dalla versione del pacchetto Playwright. |
| Visual Studio Windows | Famiglia `Microsoft.VisualStudio.2022.BuildTools` e componente MSVC `Microsoft.VisualStudio.Component.VC.Tools.x86.x64` | È dichiarata la famiglia prodotto e la capability necessaria, non una build/patch esatta. Il consumer PowerShell non legge questi campi JSON. |
| XcodeGen / ios-deploy / OpenSSL | Formule `xcodegen`, `ios-deploy`, `openssl@3`; `ios-deploy` richiesto per release iOS major 15 e 16 | OpenSSL ha vincolo di major 3 tramite il nome formula; non sono dichiarate versioni patch esatte per questi strumenti. |
| APT, Git e VS Code | Nomi pacchetto e canale repository stable; Git Windows tramite ID `Git.Git` e policy update | Nessun pin numerico generale per le librerie APT, Git o VS Code. Vengono installate/aggiornate le versioni offerte dal repository/package manager; i vincoli ABI/compatibilità sono espressi separatamente dove servono. |
| PowerShell Windows | Minimo dichiarato `5.1` | Requisito dell'interprete dello script, non versione di un pacchetto applicativo; anche questa policy è nel manifest, ma non viene letta dal consumer PowerShell. |

### Quali componenti richiedono una policy

Per la compatibilità del progetto è necessario mantenere una regola verificabile per: **Rust/MSRV, Python, Trunk, JDK Android, Bash usato dal wrapper macOS e Python/browser Playwright**. Per Visual Studio serve almeno la famiglia prodotto e il componente MSVC richiesto. Per gli strumenti di sistema distribuiti con APT, Homebrew o Winget non emerge un requisito di pin patch generalizzato: è preferibile mantenere package ID/formula e capability richieste, con soglie minime solo quando una dipendenza del progetto le giustifica.

La dichiarazione di una policy in `project.json` non garantisce che un consumer la applichi: il caso Windows dimostra che è necessario verificare anche la lettura e l'uso effettivo del valore.


## Decisione e lavoro residuo

La parte Linux/macOS attiva è manifest-driven; l'updater Windows è l'eccezione che impedisce di considerare completata la centralizzazione multipiattaforma. Il lavoro Windows resta registrato in K18 e va affrontato nella fase Windows, non in questa fase macOS.

Nella fase Windows occorrerà allineare il consumer PowerShell al manifest (o al consumer condiviso scelto per l'architettura), rimuovere le ripetizioni interne e aggiungere test che confrontino gli argomenti effettivi con i valori dichiarati, oltre alla verifica runtime sulla VM Windows.

**Modifiche al codice in questo audit:** nessuna.
