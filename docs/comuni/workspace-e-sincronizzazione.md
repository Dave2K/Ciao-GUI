# Workspace e sincronizzazione Git

Ogni sistema usa un clone Git locale indipendente. Le tre root locali correnti sono:

| Host | Root locale |
|---|---|
| Linux | `/home/davide/My_Workspace/repos/Ciao-GUI` |
| Windows | `C:\Users\Davide\Desktop\repos\Ciao-GUI` |
| macOS | `/Users/davide/Desktop/repos/Ciao-GUI` |

Questi sono tre cloni indipendenti, non una working tree condivisa via SMB. Tutti usano il remote `https://github.com/Dave2K/Ciao-GUI.git`. `main` è il branch di integrazione e sincronizzazione ordinaria; le modifiche passano da branch dedicati e Pull Request.

## Regole

1. Ogni piattaforma modifica esclusivamente il proprio clone locale.
2. Sincronizzare tramite Git: commit, push e pull.
3. Prima di un pull verificare e salvaguardare le modifiche locali.
4. Usare `git pull --ff-only origin main` per la sincronizzazione ordinaria; non creare merge impliciti.
5. La directory `build/` è locale a ogni clone, ignorata da Git; non copiare cache o artefatti tra host.
6. Aprire il workspace VS Code specifico del sistema: `Ciao-GUI.Linux.code-workspace`, `Ciao-GUI.Windows.code-workspace` o `Ciao-GUI.macOS.code-workspace`.
7. La configurazione comune in `.vscode/settings.json` abilita `"git.autofetch": true`. VS Code esegue quindi periodicamente un fetch in background (intervallo predefinito 180 secondi), senza integrare automaticamente i commit nel clone. Il fetch automatico dipende anche da VS Code, rete, autenticazione Git e disponibilità del remote; non sostituisce il pull esplicito.

## Flusso di modifica e integrazione tramite Pull Request

1. Sincronizzare il clone locale con `main` e verificare che la working tree sia pulita.
2. Creare un branch dedicato alla modifica, senza lavorare direttamente su `main`.
3. Eseguire i controlli locali in modo progressivo: controlli mirati dopo modifiche circoscritte, suite pertinente dopo un insieme coerente, CI locale completa dopo una modifica sostanziale.
4. Revisionare il diff e creare commit coerenti dopo i controlli locali pertinenti; non attendere la conclusione delle Actions per committare o proseguire con attività indipendenti.
5. Pubblicare il branch e aprire o aggiornare la Pull Request verso `main`. Ogni push sul branch PR aggiorna la CI remota; le run superate possono essere annullate.
6. Proseguire con attività indipendenti mentre la CI è in corso. In caso di FAIL, correggere sullo stesso branch e pubblicare un nuovo commit.
7. Integrare la PR soltanto quando tutti i controlli richiesti sono PASS sullo SHA esatto della head corrente.
8. Dopo il merge, verificare la CI avviata dal push su `main` e sincronizzare i cloni locali.

La sincronizzazione ordinaria continua a usare `main`. **Nei comandi operativi destinati all'utente il branch va sempre selezionato esplicitamente**: invocare `scripts/chk-pull.py --branch main` per la sincronizzazione ordinaria e `--branch NOME` per qualsiasi altro branch. Non affidarsi al branch predefinito dello script o al branch che risulta già selezionato nel clone. La configurazione e il perimetro dei controlli sono descritti in [GitHub Actions e integrazione](github-actions.md).

## Avvio automatico del workspace VS Code

All'apertura del workspace, la task unica `40 SUPPORTO - Avvio workspace` (trigger `folderOpen`) esegue `scripts/setup/workspace-startup.py --vscode`. Il flag `--vscode` fa stampare il messaggio finale `Premi INVIO per chiudere...` senza bloccare il task in attesa dell'input; l'avvio manuale senza flag mantiene la pausa interattiva. Il coordinatore richiama in sequenza:

1. `scripts/setup/cleanup-macos-metadata.py`: rimuove i metadati AppleDouble/Finder (`._*`, `.DS_Store`), escludendo tutte le directory `.git` e i link/reparse point;
2. `scripts/setup/setup-build.py`: predispone le 70 directory build senza compilare né cancellare o spostare file. L'elenco non è più hardcoded nello script: è letto da `project.json` → `execution.build_layout`, distinto per host e target.

Se il primo passaggio fallisce, il secondo non viene avviato. Con `--vscode`, il coordinatore stampa `Premi INVIO per chiudere...` e termina senza leggere input: la gestione del terminale e la sua chiusura restano a VS Code. Senza il flag, l'avvio manuale attende INVIO soltanto quando stdin è un terminale interattivo; in input non interattivo non attende. Gli script figli non gestiscono pause proprie. La task 41 separata è stata rimossa: i due script sono componenti interni della sequenza di startup, non task indipendenti.

La preparazione delle directory è idempotente e locale al clone. Stato e copertura degli script sono registrati in [stato strumenti Python](stato-strumenti.md).

## Differenza tra fetch e pull

- **Fetch** (`git fetch origin`): aggiorna i riferimenti del remote, ad esempio `origin/main`, senza modificare il branch corrente o i file di lavoro.
- **Pull** (`git pull --ff-only origin main`): scarica e integra gli aggiornamenti nel branch locale, solo se è possibile avanzare senza creare un merge.

Dopo il fetch automatico, VS Code può mostrare i commit in ingresso. Per avere i file aggiornati nel clone locale occorre comunque eseguire il pull.

## Utility check-pull per Linux

L'utility Python è `scripts/chk-pull.py`. La CLI supporta un branch predefinito, ma nei comandi documentati e copiabili va sempre passato esplicitamente `--branch BRANCH`. Per la sincronizzazione ordinaria:

```bash
python3 scripts/chk-pull.py --branch main
```

Per passare a un altro branch remoto:

```bash
python3 scripts/chk-pull.py --branch nome-branch
```

La sequenza è: verifica del repository e del remote `origin`; controllo della working tree (inclusi i file non tracciati); `git fetch origin`; verifica dell'esistenza di `origin/BRANCH`; passaggio al branch locale esistente oppure creazione del branch locale con tracking del remoto; `git pull --ff-only`; verifica finale di branch, HEAD e working tree. Un branch remoto inesistente, una working tree sporca o una divergenza che impedisce il fast-forward causano l'arresto.

Su terminale interattivo, dopo una sincronizzazione completata lo script mostra `Premi un tasto per continuare...`, attende un singolo tasto e poi esegue `clear`. In esecuzioni non interattive non attende e non pulisce il terminale. In caso di errore non mostra il prompt e non cancella l'output, così la diagnosi resta visibile.

Lo script non esegue stash, reset, clean o cambi branch forzati. Se il branch locale esiste già ma è divergente dal remoto, il pull fast-forward viene rifiutato senza riscrivere la storia. Il precedente collaudo Bash è una baseline storica e non certifica la nuova implementazione Python, che sarà verificata nel giro di test successivo.

## Pause tra le verifiche locali

Per le sequenze di verifiche locali, eseguire uno script per volta e mantenere separato ogni comando: dopo un esito positivo mostrare `Premi un tasto per continuare...`, attendere un tasto e poi eseguire `clear` prima del comando successivo. In Bash il passaggio è `read -r -n 1 -s -p "Premi un tasto per continuare..." _; echo; clear`. Se uno script termina con un codice diverso da zero, non eseguire la pausa né `clear`: lasciare l'output visibile e fermarsi prima dello script successivo. Non aggiungere una pausa manuale dopo `scripts/chk-pull.py`: lo script gestisce già la pausa dopo il pull riuscito su TTY. Analogamente, `scripts/test/run-script.py` gestisce la pausa e la pulizia tra l'esecuzione predefinita e quella `--verbose`; non avvolgere il runner con un'ulteriore pausa.

## Procedura di avvio Linux

Per una sessione ordinaria, dalla shell:

```bash
clear
cd /home/davide/My_Workspace/repos/Ciao-GUI && python3 scripts/chk-pull.py --branch main
```

La procedura termina dopo la sincronizzazione e le verifiche eseguite da `chk-pull.py`: non apre VS Code e non avvia l'applicazione. L'apertura del workspace VS Code è un'operazione separata.

## Pull da terminale

Per gli altri host, prima di ogni pull controllare branch e modifiche locali. Se ci sono modifiche non salvate, fermarsi e gestirle prima di proseguire.

### Windows — PowerShell

```powershell
Clear-Host
Set-Location "C:\Users\Davide\Desktop\repos\Ciao-GUI"
git status --short --branch
git pull --ff-only origin main
# Fine verifica.
```

### macOS — Terminale

```bash
clear
cd /Volumes/My_Workspace/repos/Ciao-GUI && git status --short --branch && git switch main && git pull --ff-only origin main
```

Se il pull `--ff-only` viene rifiutato perché i branch sono divergenti, fermarsi e verificare la storia; non sostituirlo con un pull normale.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — percorsi e regole consolidati nella nuova fonte canonica comune.
- **2026-12-21 18:50:** abilitato il fetch automatico comune di VS Code e documentate differenze fetch/pull e procedure di pull per i tre host.
- **2026-12-26:** confermato `main` come branch di integrazione e allineata la sincronizzazione senza parametri di `chk-pull.py`.
- **2026-12-27:** introdotto il flusso branch dedicato → Pull Request → GitHub Actions PASS → merge; `main` resta il branch di sincronizzazione ordinaria.
- **2026-12-28:** i comandi operativi documentati selezionano sempre esplicitamente il branch con `--branch` (`--branch main` per la sincronizzazione ordinaria); allineato anche l'esempio per gli altri branch.
- **2026-12-28:** definite verifiche locali progressive e prosecuzione delle attività indipendenti durante la CI remota.
- **2026-12-29:** aggiornato il percorso canonico del clone macOS a `/Users/davide/Desktop/repos/Ciao-GUI`, in base al percorso corrente usato e confermato nel workspace locale.
- **2026-12-30:** `chk-pull.py` attende un tasto e pulisce il terminale dopo una sincronizzazione riuscita su TTY; le verifiche consecutive vengono eseguite una per volta, con pausa e pulizia tra gli script riusciti. `scripts/test/run-script.py` gestisce internamente la pausa tra modalità predefinita e `--verbose`, evitando pause manuali duplicate.
