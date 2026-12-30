# Script del repository

La directory `scripts/` contiene launcher, build helper, test runner, controlli ambiente, aggiornamenti e configurazione specifici di Ciao-GUI. Gli strumenti generici riutilizzabili, non legati al funzionamento dell'applicazione, sono raccolti in `tools/`. Il codice degli script è la fonte di verità; questa pagina descrive le convenzioni comuni e rimanda alle guide specifiche.

## Strategia di migrazione multipiattaforma

La conversione degli script in Python segue l'ordine Linux → Windows → macOS/iOS, ma **è temporaneamente subordinata alla centralizzazione della configurazione in `project.json`**. Prima si stabilizzano modello dati, schema, lettore comune e migrazione degli strumenti già disponibili; soltanto dopo riprende la conversione delle implementazioni Windows e macOS/iOS.

Quando la conversione riprenderà:
1. **Linux:** completare e validare la prima implementazione funzionante basata sul contratto centralizzato.
2. **Windows:** riutilizzare la logica Python realizzata su Linux e adattare le sole differenze necessarie per il sistema operativo e i relativi strumenti.
3. **macOS/iOS:** riutilizzare la stessa base Python e affrontare separatamente le integrazioni specifiche Apple, Xcode, firma, provisioning e toolchain iOS.

La logica comune non va riscritta tre volte e la compatibilità si dichiara soltanto dopo le verifiche effettive su ciascuna piattaforma.

## Linguaggio e organizzazione

Python è il linguaggio predefinito per la logica degli script, nuovi o convertiti. La logica condivisa deve risiedere in un'unica implementazione, con adattatori limitati alle differenze reali di sistema. Non creare wrapper Python che delegano la logica a Bash o PowerShell.

Gli strumenti generici devono essere autonomi e riutilizzabili anche fuori da Ciao-GUI. La struttura dedicata con codice, test, documentazione e configurazione di esempio viene applicata progressivamente; non spostare o rimuovere componenti funzionanti prima di aver preservato responsabilità, invocazioni e verifiche. La directory `tools/` è il punto di raccolta delle primitive e degli strumenti condivisi: [catalogo e confini di riutilizzabilità](../../tools/README.md). Non classificare automaticamente come generico un orchestratore solo perché è scritto in Python o usa `project.json`: vanno censite anche le dipendenze dal prodotto, dai package, dalle Activity, dal layout di build e dalle suite del repository.

## Configurazione centralizzata del progetto

La configurazione strutturale e operativa condivisa degli strumenti risiede nel file canonico `project.json` nella root della repository. Gli script non devono mantenere copie locali di parametri che descrivono il progetto, le piattaforme, i target, le funzionalità, le toolchain o le operazioni.

L'interfaccia comune per selezionare un file di configurazione è:

```text
python3 script.py
python3 script.py -c /percorso/project-test.json
```

- `-c FILE` è facoltativo; se omesso, viene individuato il `project.json` canonico della repository, indipendentemente dalla directory corrente.
- Ogni script legge soltanto la propria sezione identificata da ID stabili e valida il contratto prima di eseguire operazioni con effetti collaterali.
- Il lettore e il validatore comuni devono essere riutilizzati: non duplicare parsing, risoluzione dei percorsi o validazione nei singoli strumenti.
- I parametri di selezione di un test (per esempio step o scenario), i flag di presentazione e i parametri runtime di una singola invocazione possono restare nella CLI se documentati.
- Non introdurre opzioni CLI che duplicano preferenze persistenti del progetto. Un selettore temporaneo come `--avd-name NOME` rappresenta la scelta del dispositivo per quel run, non un valore da salvare in `project.json`.

Restano fuori dal file versionato soltanto i dati strettamente locali o sensibili: segreti, credenziali, identificativi di dispositivi, percorsi assoluti del clone e preferenze personali. Un file locale separato può essere mantenuto soltanto per questi valori e non deve ridefinire la configurazione condivisa.

La migrazione è progressiva ma il gruppo di consumer Linux Native/Web/Android è stato portato sul contratto v2: `setup-build`, updater Linux, launcher Native, helper Cargo, launcher Web, suite di test, Native UI E2E, Web E2E, Android Builder e App Test Runner leggono `project.json` tramite il lettore comune. I percorsi di build, cache, log, artefatti e report sono risolti da `execution.build_layout` con `resolve_build_layout_path`; i consumer non devono ricostruire `build/<host>/...` con costanti locali. La versione minima Trunk e i requisiti Playwright provengono dalla sezione ambiente dell'host; su Linux Playwright usa il Python globale. La riutilizzabilità Android non è uniforme: `avd_selection.py` e `app_process.py` sono primitive generiche; lifecycle è configurabile ma conserva fallback dell'istanza; builder e modalità `ui_e2e` del runner contengono assunzioni Ciao-GUI. Restano da completare gli altri consumer e le integrazioni Windows/macOS/iOS, non la conversione Bash→Python Linux. I JSON legacy non vanno eliminati finché tutti i consumer corrispondenti non sono migrati e verificati. I test passano un file fixture dedicato tramite `-c`, senza modificare il `project.json` reale.

Il flag `--vscode` resta riservato come contesto per gli script che devono adattare le pause terminali; non modifica la configurazione operativa.

## Convenzione comune di output degli script Python

Tutti gli script Python che eseguono operazioni, controlli o test espongono `--verbose`. La modalità predefinita è essenziale: non mostra l'output ordinario dei comandi figli, ma conserva gli esiti dei controlli eseguiti.

- Il report strutturato elenca i controlli a livello funzionale realmente eseguiti, senza comprimere l'intero processo in un unico `PASS`, e conserva i conteggi separati di `PASS`, `FAIL`, `BLOCKED` e `SKIP`. Il riepilogo terminale essenziale mostra i conteggi `PASS`, `FAIL` e `BLOCKED`; `SKIP` resta nel report e non viene stampato come anomalia.
- Nel riepilogo essenziale vengono mostrati prima gli errori, poi i warning, quindi i dettagli degli esiti `FAIL` e `BLOCKED`; seguono gli esiti nominativi e i conteggi. Non dichiarare un controllo PASS se è stato soltanto avviato un processo aggregato.
- I dettagli ordinari sono disponibili con `--verbose`; i log vengono conservati soltanto quando lo script prevede esplicitamente un file di log. Non presumere l'esistenza di un log.
- `--verbose` mostra il flusso leggibile dello script e dei comandi/processi figli, mantenendo identici controlli, classificazioni, report e codici di uscita. I payload strutturati acquisiti soltanto per il parsing restano catturati e non vengono riversati nel terminale; il relativo esito viene comunque riportato nel riepilogo.
- Errori e warning sono classificazioni diagnostiche e non sostituiscono gli esiti dei controlli. Un warning non determina da solo FAIL; un errore viene associato al controllo che lo ha prodotto e classificato secondo il risultato effettivo.
- Gli script delegati ricevono e propagano `--verbose` quando supportano la modalità; il coordinatore non deve nascondere output o risultati dei figli senza riportarli nel proprio riepilogo.

**Sequenza di adeguamento:** partire dagli script autonomi/figli, validarli singolarmente e soltanto dopo adeguare gli aggregatori e gli orchestratori. Non usare un aggregatore per validare per primo i propri script figli.

La convenzione è obbligatoria per gli script Python esistenti e nuovi. Procedere un file Python alla volta: dopo ogni modifica fermarsi per il test locale dell'utente; soltanto dopo il suo OK aggiornare lo stato nel trace e iniziare il file successivo.

## Esecuzione di uno script in modalità predefinita e verbose

Per collaudare un singolo script Python nelle due modalità, usare il comando `run-script PERCORSO/FILE` fornito da `tools/bin/run-script`, che delega a `scripts/test/run-script.py`. Il percorso può essere relativo/assoluto oppure un nome univoco sotto `scripts/`. Il comando pulisce il terminale all'avvio, esegue prima lo script senza flag e, se termina con codice 0, su terminale interattivo attende un tasto, pulisce lo schermo e lo esegue con `--verbose`. In un'esecuzione non interattiva procede senza pausa. Se la prima esecuzione fallisce, la seconda non viene avviata e l'output resta visibile. Il codice di uscita segnala il primo esito negativo. La pausa tra le due modalità è gestita dal runner: non aggiungere una seconda pausa manuale. Per invocare il comando senza prefissi di percorso, `tools/bin/` deve essere presente in `PATH` nella sessione corrente. Esempio:

```bash
run-script scripts/test/tests/test_chk_pull.py
```

## Attese e conferme operative

Gli script di test non applicano timeout applicativi né soglie di warning temporizzate ai comandi, alle build, ai test o alle attese di stato. I processi proseguono fino al completamento e il loro esito viene determinato dall'exit code; quando esiste una postcondizione osservabile, il flusso verifica anche lo stato risultante (per esempio PID assente dopo `force-stop`, package presente dopo installazione, Activity in foreground, mapping ADB presente o rimosso, seriale AVD disconnesso).

La funzione comune `report(message, verbalize)` centralizza l'avanzamento: in modalità essenziale stampa timestamp, un punto e il nome del controllo all'avvio; alla conclusione stampa il timestamp senza un secondo punto. stdout e stderr dei processi figli sono inoltrati in tempo reale, riga per riga, e conservati nei log. In modalità `--verbose` vengono aggiunti intestazioni e dettagli dei comandi senza duplicare l'output dei figli. Quando viene passato `-c FILE`, la suite mantiene lo stesso documento selezionato anche negli step figli, nei passaggi attraverso App Test Runner e nello script `test-native-ui-e2e.py`, sia per Native Desktop sia per Android. `Ctrl+C` è l'interruzione manuale: il coordinatore termina il processo figlio e i relativi discendenti, quindi registra l'interruzione senza convertirla in PASS. I limiti `timeout-minutes` e `emulator-boot-timeout` dei job CI restano guardrail dell'infrastruttura GitHub Actions e non vengono passati agli script applicativi. Le verifiche Android usano la release Gradle stabile più recente installata nel percorso dichiarato da `execution.environment.platform.<host>.targets.android.modules.gradle`.

## Registro e tracciabilità

[Stato conversione strumenti Python](stato-strumenti.md) è la fonte canonica dell'avanzamento. Va aggiornato nel repository insieme a ogni fase significativa, indicando implementazione, configurazione JSON, test e risultati, stato distinto per Linux, Windows e macOS/iOS, attività residue e decisioni aperte. Gli esiti sono PASS, FAIL, NON ESEGUITO e NON APPLICABILE. Un test simulato non sostituisce una prova runtime e un risultato su una piattaforma non certifica le altre.

## Aree

| Percorso | Responsabilità |
|---|---|
| `tools/` | Primitive e strumenti condivisi; il catalogo distingue componenti generici, configurabili e ancora specifici dell'istanza. |
| `scripts/run/` | Avvio/build per target desktop, Web, Android e iOS |
| `scripts/build/` | Helper di compilazione richiamati dai launcher o da Xcode |
| `scripts/test/` | Suite e verifiche automatizzate |
| `scripts/configure/` | Configurazioni locali, incluse credenziali OAuth |
| `scripts/setup/` | Preparazione directory `build/` e aggiornamento toolchain |
| `scripts/project-config/` | Validazione della configurazione strutturale e operativa del progetto tramite JSON Schema e controlli semantici |
| `scripts/setup/update-environment/update-environment.py` | Diagnostica e aggiornamento selettivo dei componenti Linux; macOS e Windows mantengono le implementazioni specifiche di piattaforma |

## Procedura ambiente

La task VS Code `30 UPDATE - Verifica e aggiorna ambiente` è l'unico punto di ingresso per il mantenimento dell'ambiente su Windows, Linux e macOS. I controlli diagnostici iniziali e finali sono integrati direttamente negli script di aggiornamento; non esistono helper autonomi `check-environment` né una task 23 separata.

Su Linux la task invoca `scripts/setup/update-environment/update-environment.py`, che legge la sezione `execution.environment` di `project.json`; esegue i controlli iniziali, applica gli interventi previsti per i componenti mancanti o obsoleti e ripete i controlli. macOS e Windows usano ancora i rispettivi strumenti di piattaforma. Prima di ogni download confronta le versioni/revisioni installate con quelle richieste o disponibili, direttamente oppure tramite il package manager ufficiale. Per le estensioni VS Code, tutti gli script interrogano il Marketplace, confrontano le versioni installate e saltano i download non necessari; se il Marketplace non è raggiungibile, non forzano l'aggiornamento delle estensioni già presenti. Su Windows e Linux, per Playwright il controllo confronta le directory delle revisioni previste dal comando `install --dry-run chromium` con quelle presenti nell'inventario `install --list`, includendo Chromium, Headless Shell e componenti ausiliari; le revisioni mancanti o discordanti sono avvisi iniziali e vengono installate soltanto se necessario. Su Linux Playwright usa lo stesso Python globale impiegato dall'updater e dalla suite; il pacchetto è installato nel site-packages dell'utente con `pip --user --break-system-packages`, senza virtualenv nella repository. Il pacchetto APT `python3-pip` fornisce pip e `playwright install --with-deps chromium` prepara le dipendenze native. I prerequisiti ancora mancanti diventano errori nella verifica finale. Le anomalie non correggibili automaticamente restano segnalate. Non esegue aggiornamenti generali del sistema operativo.

## Regole di sicurezza

- Leggere lo script prima di eseguirlo se gli effetti non sono chiari.
- Non inserire segreti nei parametri, log, repository o output condivisi.
- Non eseguire manualmente helper che sono chiamati da Xcode o da un altro launcher.
- Usare le guide del target per i comandi operativi e le variabili specifiche.
- Dopo una modifica a uno script, aggiornare la guida canonica interessata e il registro di conversione.

**Ultimo aggiornamento:** 2026-12-27 — chiariti i confini tra configurazione persistente, parametri per-run e strumenti riutilizzabili.


**Ultimo aggiornamento:** 2026-12-30 — convenzione comune di output essenziale/verboso per tutti gli script Python; adeguamento sequenziale file per file.
