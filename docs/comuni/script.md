# Script del repository

La directory `scripts/` contiene launcher, build helper, test runner, controlli ambiente, aggiornamenti e configurazione specifici di Ciao-GUI. Gli strumenti generici riutilizzabili, non legati al funzionamento dell'applicazione, sono raccolti in `tools/`. Il codice degli script è la fonte di verità; questa pagina descrive le convenzioni comuni e rimanda alle guide specifiche.

## Strategia di migrazione multipiattaforma

La migrazione degli script in Python procede per fasi, con questo ordine vincolante:

1. **Kubuntu/Linux:** convertire progressivamente la logica degli script in Python e completare qui la prima implementazione funzionante.
2. **Windows:** riutilizzare la logica Python realizzata su Linux e adattare le sole differenze necessarie per il sistema operativo e i relativi strumenti.
3. **macOS/iOS:** riutilizzare la stessa base Python e affrontare separatamente le integrazioni specifiche Apple, Xcode, firma, provisioning e toolchain iOS.

Linux è la prima base di implementazione, Windows la seconda fase di adattamento e macOS/iOS la fase successiva. La logica comune non va riscritta tre volte e la compatibilità si dichiara soltanto dopo le verifiche effettive su ciascuna piattaforma.

## Linguaggio e organizzazione

Python è il linguaggio predefinito per la logica degli script, nuovi o convertiti. La logica condivisa deve risiedere in un'unica implementazione, con adattatori limitati alle differenze reali di sistema. Non creare wrapper Python che delegano la logica a Bash o PowerShell.

Gli strumenti generici devono essere autonomi e riutilizzabili anche fuori da Ciao-GUI. La struttura dedicata con codice, test, documentazione e configurazione di esempio viene applicata progressivamente; non spostare o rimuovere componenti funzionanti prima di aver preservato responsabilità, invocazioni e verifiche.

## Configurazione JSON obbligatoria

La configurazione operativa di ogni strumento Python risiede esclusivamente in un file JSON. La convenzione nasce in Ciao-GUI con l'obiettivo di essere riutilizzabile negli strumenti degli altri progetti.

Ogni strumento deve distribuire:
- `params.json`: configurazione effettiva locale;
- `params.example.json`: modello versionabile della configurazione.

L'unico argomento CLI di configurazione ammesso è `-path`, facoltativo, per indicare un file JSON alternativo. È riservato `--vscode` come flag di contesto per gli script che devono modificare il comportamento delle pause terminali quando invocati da una task VS Code; non è un parametro operativo e non va aggiunto agli strumenti che non ne hanno necessità. Se assente, lo strumento cerca `params.json` nella propria cartella. I percorsi relativi indicati con `-path` sono risolti rispetto alla directory corrente.

Non sono ammessi parametri operativi in linea né override tramite variabili d'ambiente. Profilo, seriale, timeout, modalità, dry-run e ogni altra scelta operativa appartengono al JSON. Eccezione circoscritta: il test runner `scripts/test/test-suite.py` accetta `--step`, `--target` e il flag di sola presentazione `--verbose`; quest'ultimo modifica esclusivamente la quantità di output mostrata, non la configurazione né l'esecuzione dei controlli. La suite espone inoltre il target trasversale `python-unit-tests`, che esegue la discovery di tutti i gruppi di test unitari Python censiti nel repository, indipendentemente dal sistema operativo host. Le informazioni tecniche individuabili (SDK, ADB, NDK, JDK, ABI e percorsi installati) continuano a essere rilevate automaticamente.

Il modulo condiviso e il contratto dettagliato sono descritti in [tools/common/config.md](../../tools/common/config.md). Gli strumenti non ancora migrati mantengono temporaneamente l'interfaccia precedente, esplicitamente registrata come legacy nel [registro di conversione](stato-strumenti.md); non si devono aggiungere nuove opzioni CLI a tali strumenti.

## Convenzione di messaggistica per test e verifiche

Gli strumenti Python che eseguono test o verifiche automatiche adottano, quando dispongono di output strutturato, la convenzione comune:
- modalità essenziale predefinita: esiti `PASS`, `FAIL`, `BLOCKED`, `SKIP` e motivazione sintetica per gli esiti negativi;
- modalità `--verbose`: diagnostica e output integrali;
- la modalità verbosa modifica soltanto la presentazione, mai controlli, esiti, report o codici di uscita.

La convenzione si applica alle conversioni future di script Bash/PowerShell che svolgono test o verifiche. Non va aggiunto `--verbose` agli script operativi che non sono runner di test. Gli script legacy non vengono convertiti singolarmente solo per preservarne l'interfaccia: le funzionalità necessarie vengono trasferite nelle implementazioni Python.

## Registro e tracciabilità

[Stato conversione strumenti Python](stato-strumenti.md) è la fonte canonica dell'avanzamento. Va aggiornato nel repository insieme a ogni fase significativa, indicando implementazione, configurazione JSON, test e risultati, stato distinto per Kubuntu/Linux, Windows e macOS/iOS, attività residue e decisioni aperte. Gli esiti sono PASS, FAIL, NON ESEGUITO e NON APPLICABILE. Un test simulato non sostituisce una prova runtime e un risultato su una piattaforma non certifica le altre.

## Aree

| Percorso | Responsabilità |
|---|---|
| `tools/` | Strumenti autonomi e riutilizzabili, non specifici di Ciao-GUI. |
| `scripts/run/` | Avvio/build per target desktop, Web, Android e iOS |
| `scripts/build/` | Helper di compilazione richiamati dai launcher o da Xcode |
| `scripts/test/` | Suite e verifiche automatizzate |
| `scripts/configure/` | Configurazioni locali, incluse credenziali OAuth |
| `scripts/setup/` | Preparazione directory `build/` e aggiornamento toolchain |
| `scripts/project-config/` | Validazione della configurazione descrittiva del progetto tramite JSON Schema e controlli semantici |
| `scripts/setup/update-environment/update-environment.py` | Diagnostica e aggiornamento selettivo dei componenti Linux; macOS e Windows mantengono le implementazioni specifiche di piattaforma |

## Procedura ambiente

La task VS Code `30 UPDATE - Verifica e aggiorna ambiente` è l'unico punto di ingresso per il mantenimento dell'ambiente su Windows, Kubuntu e macOS. I controlli diagnostici iniziali e finali sono integrati direttamente negli script di aggiornamento; non esistono helper autonomi `check-environment` né una task 23 separata.

Su Kubuntu/Linux la task invoca `scripts/setup/update-environment/update-environment.py` con la configurazione `params.example.json`; esegue i controlli iniziali, applica gli interventi previsti per i componenti mancanti o obsoleti e ripete i controlli. macOS e Windows usano ancora i rispettivi strumenti di piattaforma. Prima di ogni download confronta le versioni/revisioni installate con quelle richieste o disponibili, direttamente oppure tramite il package manager ufficiale. Per le estensioni VS Code, tutti gli script interrogano il Marketplace, confrontano le versioni installate e saltano i download non necessari; se il Marketplace non è raggiungibile, non forzano l'aggiornamento delle estensioni già presenti. Su Windows e Linux, per Playwright il controllo confronta le directory delle revisioni previste dal comando `install --dry-run chromium` con quelle presenti nell'inventario `install --list`, includendo Chromium, Headless Shell e componenti ausiliari; le revisioni mancanti o discordanti sono avvisi iniziali e vengono installate soltanto se necessario. Su Linux il pacchetto Python è isolato nel virtualenv `build/linux/web-e2e-venv` e le dipendenze di sistema Chromium sono predisposte tramite APT. I prerequisiti ancora mancanti diventano errori nella verifica finale. Le anomalie non correggibili automaticamente restano segnalate. Non esegue aggiornamenti generali del sistema operativo.

## Regole di sicurezza

- Leggere lo script prima di eseguirlo se gli effetti non sono chiari.
- Non inserire segreti nei parametri, log, repository o output condivisi.
- Non eseguire manualmente helper che sono chiamati da Xcode o da un altro launcher.
- Usare le guide del target per i comandi operativi e le variabili specifiche.
- Dopo una modifica a uno script, aggiornare la guida canonica interessata e il registro di conversione.
