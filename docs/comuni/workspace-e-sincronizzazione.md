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

## Preparazione delle directory build

All'apertura del workspace VS Code, la task `40 SUPPORTO - Prepara directory build` esegue `scripts/setup/setup-build.py`: usa `python3` su Linux/macOS e `python` su Windows, con trigger `folderOpen`. Lo script predispone le 70 directory senza compilare né cancellare o spostare file. Gli script Bash e PowerShell restano disponibili come riferimento/fallback. Stato e copertura sono registrati in [stato strumenti Python](stato-strumenti.md).

Lo script non usa `-path`: non carica un JSON né un percorso esterno, ma determina la root Git dalla propria posizione.

## Pulizia dei metadati macOS

La task VS Code `41 SUPPORTO - Pulisci metadati macOS` rimuove i soli file AppleDouble (`._*`) e `.DS_Store`. Su Kubuntu/Linux usa `python3 scripts/setup/cleanup-macos-metadata.py`; macOS mantiene lo script Bash e Windows lo script PowerShell. Il confronto operativo su Kubuntu ha rilevato un difetto nel Bash: elimina i metadati anche dentro `.git` annidate. Python esclude correttamente tutte le directory `.git`; questo comportamento è protetto da un test di regressione. Su Kubuntu, `py_compile`, la suite Python aggiornata (**9/9 test PASS**) e il test runtime operativo su repository temporanea sono PASS (2026-12-24): rimossi esattamente 4 metadati; conservati `.git` principale e annidata, file ordinari, symlink e file esterni. L'utente ha confermato l'esecuzione della task 41 in VS Code su Kubuntu: l'output precedente riporta la pulizia completata. Lo script Python identifica ora esplicitamente la task 41 e, su terminale interattivo, attende INVIO prima di terminare; la nuova pausa è coperta da test unitari e resta da confermare nel terminale VS Code. I test sugli altri host restano da eseguire. Dettagli e stato sono registrati in [stato strumenti Python](stato-strumenti.md).

## Differenza tra fetch e pull

- **Fetch** (`git fetch origin`): aggiorna i riferimenti del remote, ad esempio `origin/da-sistemare`, senza modificare il branch corrente o i file di lavoro.
- **Pull** (`git pull --ff-only origin da-sistemare`): scarica e integra gli aggiornamenti nel branch locale, solo se è possibile avanzare senza creare un merge.

Dopo il fetch automatico, VS Code può mostrare i commit in ingresso. Per avere i file aggiornati nel clone locale occorre comunque eseguire il pull.

## Utility check-pull per Kubuntu

L'utility eseguibile è collocata in `scripts/chk-pull.sh`. Avviata senza parametri, mantiene il comportamento ordinario e sincronizza `da-sistemare`:

```bash
./scripts/chk-pull.sh
```

Per passare a un altro branch remoto e sincronizzarlo:

```bash
./scripts/chk-pull.sh -b nome-branch
# oppure
./scripts/chk-pull.sh --branch nome-branch
```

La sequenza è: verifica del repository e del remote `origin`; controllo della working tree (inclusi i file non tracciati); `git fetch origin`; verifica dell'esistenza di `origin/BRANCH`; passaggio al branch locale esistente oppure creazione del branch locale con tracking del remoto; `git pull --ff-only`; verifica finale di branch, HEAD e working tree. Il parametro accetta soltanto nomi branch validi. Un branch remoto inesistente, una working tree sporca o una divergenza che impedisce il fast-forward causano l'arresto.

Lo script non esegue stash, reset, clean o cambi branch forzati. Se il branch locale esiste già ma è divergente dal remoto, il pull fast-forward viene rifiutato senza riscrivere la storia.

Il collaudo su Kubuntu 26.10 ha verificato con esito positivo la sincronizzazione standard su `da-sistemare`, la selezione del branch locale esistente, il rifiuto di un branch remoto inesistente e di un nome branch non valido, il blocco con working tree sporca, l'help `--help` (exit code 0) e la sintassi Bash tramite `bash -n` (exit code 0). Dopo i test il branch è rimasto `da-sistemare`, allineato a `origin/da-sistemare`, con working tree pulita. Il collaudo copre Kubuntu/Linux; non costituisce verifica su Windows o macOS.

## Procedura di avvio Kubuntu

Per una sessione ordinaria, dalla shell:

```bash
clear
cd /home/davide/My_Workspace/repos/Ciao-GUI || exit 1
./scripts/chk-pull.sh
```

La procedura termina dopo la sincronizzazione e le verifiche eseguite da `chk-pull.sh`: non apre VS Code e non avvia l'applicazione. L'apertura del workspace VS Code è un'operazione separata, da includere nelle future procedure dedicate allo sviluppo e alle attività da terminale.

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
