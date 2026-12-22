# Script del repository

La directory `scripts/` contiene launcher, build helper, test runner, controlli ambiente, aggiornamenti e configurazione specifici di Ciao-GUI. Gli strumenti generici riutilizzabili, non legati al funzionamento dell'applicazione, sono raccolti in `tools/`. Il codice degli script è la fonte di verità: questa pagina è un indice, non duplica i parametri implementati.

## Strategia di migrazione multipiattaforma

La conversione degli script esistenti in Python procede per fasi, con questo ordine vincolante:

1. **Kubuntu/Linux:** convertire progressivamente la logica degli script in Python e completare qui la prima implementazione funzionante.
2. **Windows:** riutilizzare la logica Python realizzata su Linux e adattare le sole differenze necessarie per il sistema operativo e i relativi strumenti.
3. **macOS/iOS:** riutilizzare la stessa base Python e affrontare separatamente le integrazioni specifiche Apple, Xcode, firma, provisioning e toolchain iOS.

Linux è quindi la prima base di implementazione, Windows la seconda fase di adattamento e macOS/iOS la fase successiva, potenzialmente più complessa. Il lavoro Linux costituisce la parte comune da riutilizzare: non si devono progettare o riscrivere da zero tre implementazioni equivalenti.

## Linguaggio per gli script

Python è il linguaggio predefinito per la logica degli script del repository, sia nuovi sia progressivamente convertiti. La logica condivisa deve risiedere in un'unica implementazione, con rilevamento della piattaforma e adattatori limitati alle differenze realmente necessarie (percorsi, eseguibili, processi, toolchain e integrazioni del sistema). Non mantenere tre implementazioni equivalenti in Bash, PowerShell e altri linguaggi e non creare wrapper Python che si limitano a delegare la logica a Bash o PowerShell.

La migrazione degli script esistenti è progressiva: non eliminare una versione funzionante prima che la sostituzione Python ne abbia coperto le responsabilità e superato le verifiche previste. Le differenze specifiche di ciascun sistema devono essere isolate e documentate; un test superato su Linux non certifica Windows o macOS. La compatibilità multipiattaforma si dichiara soltanto dopo le verifiche effettive su ciascun sistema.

## Modalità interattiva e automatica

Gli script Python che possono essere usati direttamente o richiamati da altri programmi devono supportare entrambe le modalità. L'avvio diretto da terminale è interattivo: i parametri e le decisioni operative mancanti vengono richiesti all'utente. L'invocazione da un orchestratore o da un altro programma è non interattiva: il chiamante passa esplicitamente i parametri necessari e lo script segnala quelli obbligatori mancanti, senza mostrare prompt.

Non usare valori predefiniti silenziosi per decisioni operative. Rilevare automaticamente le informazioni tecniche disponibili; richiedere soltanto le scelte dell'utente che mancano. Un valore già fornito da configurazione JSON, ambiente o CLI non viene richiesto nuovamente. Il chiamante deve forzare la modalità non interattiva per i componenti secondari, anche quando il processo eredita un terminale. Le primitive condivise sono documentate in [tools/common/interaction.md](../../tools/common/interaction.md).

## Aree

| Percorso | Responsabilità |
|---|---|
| `tools/` | Strumenti autonomi e riutilizzabili, non specifici di Ciao-GUI. |
| `scripts/run/` | Avvio/build per target desktop, Web, Android e iOS |
| `scripts/build/` | Helper di compilazione richiamati dai launcher o da Xcode |
| `scripts/test/` | Suite e verifiche automatizzate |
| `scripts/configure/` | Configurazioni locali, incluse credenziali OAuth |
| `scripts/setup/` | Preparazione directory `build/` e aggiornamento toolchain |
| `scripts/setup/update-environment.ps1` e `scripts/setup/update-environment.sh` | Aggiornamento toolchain con diagnostica iniziale e finale integrata negli stessi script |

## Procedura ambiente

La task VS Code `30 UPDATE - Verifica e aggiorna ambiente` è l'unico punto di ingresso per il mantenimento dell'ambiente su Windows, Kubuntu e macOS. I controlli diagnostici iniziali e finali sono integrati direttamente negli script di aggiornamento; non esistono helper autonomi `check-environment` né una task 23 separata.

La procedura esegue i controlli iniziali, applica gli interventi previsti per i componenti mancanti o obsoleti e ripete i controlli. Prima di ogni download confronta le versioni/revisioni installate con quelle richieste o disponibili, direttamente oppure tramite il package manager ufficiale. Per le estensioni VS Code, tutti gli script interrogano il Marketplace, confrontano le versioni installate e saltano i download non necessari; se il Marketplace non è raggiungibile, non forzano l'aggiornamento delle estensioni già presenti. Su Windows e Linux, per Playwright il controllo confronta le directory delle revisioni previste dal comando `install --dry-run chromium` con quelle presenti nell'inventario `install --list`, includendo Chromium, Headless Shell e componenti ausiliari; le revisioni mancanti o discordanti sono avvisi iniziali e vengono installate soltanto se necessario. Su Linux il pacchetto Python è isolato nel virtualenv `build/linux/web-e2e-venv` e le dipendenze di sistema Chromium sono predisposte tramite APT. I prerequisiti ancora mancanti diventano errori nella verifica finale. Le anomalie non correggibili automaticamente restano segnalate. Non esegue aggiornamenti generali del sistema operativo.

## Regole di sicurezza

- Leggere lo script prima di eseguirlo se gli effetti non sono chiari.
- Non inserire segreti nei parametri, log, repository o output condivisi.
- Non eseguire manualmente helper che sono chiamati da Xcode o da un altro launcher.
- Usare le guide del target per i comandi operativi e le variabili specifiche.
- Dopo una modifica a uno script, aggiornare solo la guida canonica interessata e verificarne i riferimenti.
