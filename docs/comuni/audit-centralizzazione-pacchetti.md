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
| Linux host | `execution.environment.platform.linux.targets` in `project.json`: moduli APT `common`, `desktop`, `android`; pacchetti, requisito Python, repository VS Code e comandi di installazione/aggiornamento; Trunk e Playwright | `scripts/setup/update-environment/update-environment.py` raccoglie i pacchetti APT dai moduli selezionati, deduplica i nomi e li passa all'installazione. Ricava anche il pacchetto VS Code dai comandi dichiarati e consuma comandi/requisiti Rust, Trunk e Playwright dal manifest. | **CENTRALIZZATO** per l'updater Python attivo. |
| Android SDK | `linux.targets.android.modules.sdk.packages`, configurazione JDK e system image in `project.json` | L'updater Linux installa i pacchetti SDK dichiarati e seleziona dinamicamente Platform, Build-Tools, NDK e system image stabili dal catalogo Android. I pacchetti APT `default-jdk` e `unzip` sono prerequisiti dell'host Linux, non pacchetti installati dentro l'AVD. | **CENTRALIZZATO** nella preparazione toolchain; runtime AVD resta una verifica distinta. |
| macOS host | `execution.environment.platform.macos.targets`: formule Homebrew e policy, comando `brew update`, comandi/componenti/target Rust, requisiti Xcode, installazione Trunk e formula/interprete/pacchetti Playwright | Il task VS Code macOS seleziona `scripts/setup/update-environment-macos.py`. `macos_environment_settings()` deriva formule e policy dai moduli abilitati in `project.json`; gli aggiornamenti Homebrew e Rust, Trunk e Playwright usano quei dati. | **CENTRALIZZATO** nel percorso Python attivo. |
| Windows host | `execution.environment.platform.windows.targets`: Python `package_id`, versione minima, scope e policy update; Git `package_id`; Visual Studio `product_id`, componenti e argomenti; Trunk e Playwright | La task VS Code Windows richiama `scripts/setup/update-environment.ps1`. Il file non contiene riferimenti a `project.json` né parsing JSON: mantiene nel codice gli ID Winget `Python.Python.3.11` e `Git.Git`, le soglie Python e parte dei parametri di Visual Studio/Playwright. | **NON CENTRALIZZATO**: configurazione duplicata tra manifest e PowerShell. |

## Riscontri specifici

### Linux e Android

L'updater Linux legge `apt.packages` soltanto dai moduli abilitati dei target selezionati. `apt-get update` aggiorna gli indici dei repository; l'installazione usa l'elenco deduplicato del manifest. Per VS Code, i comandi dichiarati in `project.json` distinguono installazione e aggiornamento del solo pacchetto `code` con `--only-upgrade`: non viene invocato un aggiornamento generale del sistema operativo con `apt-get upgrade`.

I pacchetti SDK Android sono una configurazione separata dai pacchetti APT dell'host. La selezione delle versioni Android stabili è dinamica e basata sul catalogo SDK, non su un pin statico del manifest.

### macOS

Il percorso operativo corrente è l'updater Python. Le formule Homebrew sono raccolte dai target abilitati e le policy specifiche (per esempio requisito major Bash e build da sorgente su Intel) sono lette dalla configurazione. Il file `update-environment-macos.sh` conserva comandi e liste precedenti, ma non è il comando della task VS Code macOS corrente: non va considerato il consumer attivo del manifest.

### Windows

La task `30 UPDATE - Verifica e aggiorna ambiente` usa il file PowerShell. Una scansione del file (1.260 righe) non ha trovato `project.json` né `ConvertFrom-Json`; gli ID e le soglie che il manifest dichiara sono ripetuti nel codice. Sono inoltre presenti quattro blocchi di circa 239 righe con struttura quasi identica; il primo e il terzo sono identici, il secondo e il quarto differiscono soltanto per una frase diagnostica sulla versione Trunk. Il rilievo è statico: non viene dedotto che quei blocchi siano stati eseguiti quattro volte.

La documentazione Windows descrive la task e il comportamento dell'updater, ma non rimuove la divergenza tra dichiarazioni JSON e consumer PowerShell. Non è stato eseguito un aggiornamento runtime Windows in questo audit.

## Decisione e lavoro residuo

La parte Linux/macOS attiva è manifest-driven; l'updater Windows è l'eccezione che impedisce di considerare completata la centralizzazione multipiattaforma. Il lavoro Windows resta registrato in K18 e va affrontato nella fase Windows, non in questa fase macOS.

Nella fase Windows occorrerà allineare il consumer PowerShell al manifest (o al consumer condiviso scelto per l'architettura), rimuovere le ripetizioni interne e aggiungere test che confrontino gli argomenti effettivi con i valori dichiarati, oltre alla verifica runtime sulla VM Windows.

**Modifiche al codice in questo audit:** nessuna.
