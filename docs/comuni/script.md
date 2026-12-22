# Script del repository

La directory `scripts/` contiene launcher, build helper, test runner, controlli ambiente, aggiornamenti e configurazione specifici di Ciao-GUI. Gli strumenti generici riutilizzabili, non legati al funzionamento dell'applicazione, sono raccolti in `tools/`. Il codice degli script è la fonte di verità: questa pagina è un indice, non duplica i parametri implementati.

## Allineamento multipiattaforma

**Windows è il riferimento** per l'allineamento degli script di Kubuntu e macOS. Le versioni Linux e macOS devono mantenere gli stessi obiettivi, comportamenti e criteri funzionali, conservando soltanto le differenze tecniche indispensabili per il rispettivo sistema operativo. L'allineamento comprende anche le task VS Code e la documentazione delle procedure: aggiornare questi elementi contestualmente agli script. Le attività specifiche restano aperte nelle guide [Kubuntu](../targets/kubuntu/README.md) e [macOS](../targets/macos/README.md); non confonderle con il distinto allineamento dei test UI E2E.


## Linguaggio per gli script multipiattaforma

Per i nuovi script che devono funzionare su Kubuntu/Linux, Windows e macOS, Python è il linguaggio predefinito. La logica condivisa deve risiedere in un'unica implementazione, con rilevamento della piattaforma e adattatori limitati alle differenze realmente necessarie (percorsi, eseguibili, processi e integrazioni del sistema). Evitare di mantenere tre implementazioni equivalenti in Bash, PowerShell e altri linguaggi. Gli script esistenti non sono considerati automaticamente migrati: si convertono in Python quando vengono riscritti o quando un intervento pertinente lo richiede. Eventuali wrapper specifici di piattaforma devono restare sottili e delegare la logica comune allo script Python. Le dipendenze e le variabili configurabili devono essere documentate nella guida canonica dello script.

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
