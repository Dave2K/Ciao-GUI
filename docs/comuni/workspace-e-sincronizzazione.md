# Workspace e sincronizzazione Git

Ogni sistema usa un clone Git locale indipendente. Le tre root locali correnti sono:

| Host | Root locale |
|---|---|
| Kubuntu | `/home/davide/My_Workspace/repos/Ciao-GUI` |
| Windows | `C:\Users\Davide\Desktop\repos\Ciao-GUI` |
| macOS | `/Volumes/My_Workspace/repos/Ciao-GUI` |

Questi sono tre cloni indipendenti, non una working tree condivisa via SMB. Tutti usano il remote `https://github.com/Dave2K/Ciao-GUI.git` e il branch operativo `da-sistemare`. Non passare a `main` durante la normale sincronizzazione.

## Regole

1. Ogni piattaforma modifica esclusivamente il proprio clone locale.
2. Sincronizzare tramite Git: commit, push e pull.
3. Prima di un pull verificare e salvaguardare le modifiche locali.
4. Usare `git pull --ff-only origin da-sistemare` per la sincronizzazione ordinaria; non creare merge impliciti.
5. La directory `build/` è locale a ogni clone, ignorata da Git; non copiare cache o artefatti tra host.
6. Aprire il workspace VS Code specifico del sistema: `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` o `Ciao-GUI.macOS.code-workspace`.
7. La configurazione comune in `.vscode/settings.json` abilita `"git.autofetch": true`. VS Code esegue quindi periodicamente un fetch in background (intervallo predefinito 180 secondi), senza integrare automaticamente i commit nel clone. Il fetch automatico dipende anche da VS Code, rete, autenticazione Git e disponibilità del remote; non sostituisce il pull esplicito.

## Avvio automatico del workspace VS Code

All'apertura del workspace, la task unica `40 SUPPORTO - Avvio workspace` (trigger `folderOpen`) esegue `scripts/setup/workspace-startup.py --vscode`. Il flag `--vscode` fa stampare il messaggio finale `Premi INVIO per chiudere...` senza bloccare il task in attesa dell'input; l'avvio manuale senza flag mantiene la pausa interattiva. Il coordinatore richiama in sequenza:

1. `scripts/setup/cleanup-macos-metadata.py`: rimuove i metadati AppleDouble/Finder (`._*`, `.DS_Store`), escludendo tutte le directory `.git` e i link/reparse point;
2. `scripts/setup/setup-build.py`: predispone le 70 directory build senza compilare né cancellare o spostare file.

Se il primo passaggio fallisce, il secondo non viene avviato. Con `--vscode`, il coordinatore stampa `Premi INVIO per chiudere...` e termina senza leggere input: la gestione del terminale e la sua chiusura restano a VS Code. Senza il flag, l'avvio manuale attende INVIO soltanto quando stdin è un terminale interattivo; in input non interattivo non attende. Gli script figli non gestiscono pause proprie. La task 41 separata è stata rimossa: i due script sono componenti interni della sequenza di startup, non task indipendenti.

La preparazione delle directory è idempotente e locale al clone. Stato e copertura degli script sono registrati in [stato strumenti Python](stato-strumenti.md).

## Differenza tra fetch e pull

- **Fetch** (`git fetch origin`): aggiorna i riferimenti del remote, ad esempio `origin/da-sistemare`, senza modificare il branch corrente o i file di lavoro.
- **Pull** (`git pull --ff-only origin da-sistemare`): scarica e integra gli aggiornamenti nel branch locale, solo se è possibile avanzare senza creare un merge.

Dopo il fetch automatico, VS Code può mostrare i commit in ingresso. Per avere i file aggiornati nel clone locale occorre comunque eseguire il pull.

## Utility check-pull per Kubuntu

L'utility Python è `scripts/chk-pull.py`. Avviata senza parametri, sincronizza `da-sistemare`:

```bash
python3 scripts/chk-pull.py
```

Per passare a un altro branch remoto:

```bash
python3 scripts/chk-pull.py -b nome-branch
# oppure
python3 scripts/chk-pull.py --branch nome-branch
```

La sequenza è: verifica del repository e del remote `origin`; controllo della working tree (inclusi i file non tracciati); `git fetch origin`; verifica dell'esistenza di `origin/BRANCH`; passaggio al branch locale esistente oppure creazione del branch locale con tracking del remoto; `git pull --ff-only`; verifica finale di branch, HEAD e working tree. Un branch remoto inesistente, una working tree sporca o una divergenza che impedisce il fast-forward causano l'arresto.

Lo script non esegue stash, reset, clean o cambi branch forzati. Se il branch locale esiste già ma è divergente dal remoto, il pull fast-forward viene rifiutato senza riscrivere la storia. Il precedente collaudo Bash è una baseline storica e non certifica la nuova implementazione Python, che sarà verificata nel giro di test successivo.

## Procedura di avvio Kubuntu

Per una sessione ordinaria, dalla shell:

```bash
clear
cd /home/davide/My_Workspace/repos/Ciao-GUI || exit 1
python3 scripts/chk-pull.py
```

La procedura termina dopo la sincronizzazione e le verifiche eseguite da `chk-pull.py`: non apre VS Code e non avvia l'applicazione. L'apertura del workspace VS Code è un'operazione separata.

## Pull da terminale

Per gli altri host, prima di ogni pull controllare branch e modifiche locali. Se ci sono modifiche non salvate, fermarsi e gestirle prima di proseguire.

### Windows — PowerShell

```powershell
Clear-Host
Set-Location "C:\Users\Davide\Desktop\repos\Ciao-GUI"
git status --short --branch
git pull --ff-only origin da-sistemare
# Fine verifica.
```

### macOS — Terminale

```bash
clear
cd /Volumes/My_Workspace/repos/Ciao-GUI || exit 1
git status --short --branch
git pull --ff-only origin da-sistemare
```

Se il pull `--ff-only` viene rifiutato perché i branch sono divergenti, fermarsi e verificare la storia; non sostituirlo con un pull normale.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — percorsi e regole consolidati nella nuova fonte canonica comune.
- **Registrato il:** 2026-12-21 18:50 — abilitato il fetch automatico comune di VS Code e documentate differenze fetch/pull e procedure di pull per i tre host.
