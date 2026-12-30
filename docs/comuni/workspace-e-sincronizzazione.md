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

La sincronizzazione ordinaria continua a usare `main`. **Nei comandi operativi destinati all'utente il branch va sempre selezionato esplicitamente**: invocare `chk-pull main` per la sincronizzazione ordinaria e `chk-pull NOME` per qualsiasi altro branch. Non affidarsi al branch predefinito dello script o al branch già selezionato nel clone. La configurazione e il perimetro dei controlli sono descritti in [GitHub Actions e integrazione](github-actions.md).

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

## Comandi diretti Linux

I comandi `chk-pull` e `run-script` sono launcher eseguibili in `tools/bin/` e delegano rispettivamente a `scripts/chk-pull.py` e `scripts/test/run-script.py`. Bash non cerca automaticamente i comandi nella directory corrente: dopo il `cd` alla root, aggiungere `tools/bin/` al `PATH` una sola volta per sessione terminale:

```bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
export PATH="$PWD/tools/bin:$PATH"
```

Nel clone che non ha ancora ricevuto i launcher, per il primo aggiornamento usare lo script di sincronizzazione già presente:

```bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
python3 scripts/chk-pull.py --branch NOME-BRANCH
export PATH="$PWD/tools/bin:$PATH"
```

Dopo questo allineamento, le sessioni successive possono usare direttamente `chk-pull BRANCH` e `run-script PERCORSO/FILE`.

Da quel terminale i comandi si invocano direttamente, senza `python3`, prefissi di percorso o estensione.

## Utility check-pull per Linux

Il comando operativo è `chk-pull BRANCH`; il launcher `tools/bin/chk-pull` richiama `scripts/chk-pull.py`. Il branch è un argomento posizionale; la forma `--branch BRANCH` resta disponibile per compatibilità. Il comando esegue `clear` all'avvio, verifica il repository e il remote `origin`, controlla la working tree (inclusi i file non tracciati), esegue `git fetch origin` e verifica che `origin/BRANCH` esista. Se il branch remoto non esiste, si arresta con errore senza cambiare branch. Se esiste, seleziona il branch locale oppure crea il tracking locale per quel branch remoto, quindi esegue `git pull --ff-only` e verifica branch, HEAD e working tree. Una working tree sporca o una divergenza che impedisce il fast-forward causano l'arresto.

Esempi:

```bash
chk-pull main
chk-pull nome-branch
```

Su terminale interattivo, `chk-pull` pulisce lo schermo all'avvio; dopo una sincronizzazione completata mostra `Premi un tasto per continuare...`, attende un singolo tasto e poi esegue nuovamente `clear`. In esecuzioni non interattive non attende e non pulisce il terminale. In caso di errore non mostra il prompt e non cancella l'output, così la diagnosi resta visibile.

Lo script non esegue stash, reset, clean o cambi branch forzati. Se il branch locale esiste già ma è divergente dal remoto, il pull fast-forward viene rifiutato senza riscrivere la storia. Il precedente collaudo Bash è una baseline storica e non certifica la nuova implementazione Python, che sarà verificata nel giro di test successivo.

## Pause tra le verifiche locali

Per la sincronizzazione usare `chk-pull BRANCH`: il comando pulisce il terminale all'avvio e, dopo pull e verifiche riusciti, attende un tasto e pulisce di nuovo. Per il test di un singolo file usare `run-script PERCORSO/FILE`: il comando pulisce il terminale, esegue la modalità predefinita, attende un tasto dopo un esito positivo, pulisce lo schermo e avvia `--verbose`. Se la modalità predefinita fallisce, la modalità verbose non parte e l'output resta visibile. Non aggiungere pause o `clear` manuali attorno a questi comandi.

## Procedura di avvio Linux

Per una sessione ordinaria, dalla shell:

```bash
cd /home/davide/My_Workspace/repos/Ciao-GUI
export PATH="$PWD/tools/bin:$PATH"
chk-pull main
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
- **2026-12-30:** aggiunti `tools/bin/chk-pull` e `tools/bin/run-script`; entrambi puliscono il terminale all'avvio. `chk-pull` rifiuta i branch remoti inesistenti e attende un tasto dopo il pull riuscito; `run-script` esegue default, pausa/pulizia e verbose.
