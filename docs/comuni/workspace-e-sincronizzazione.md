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
4. Usare `git pull --ff-only origin da-sistemare`; non creare merge impliciti.
5. La directory `build/` è locale a ogni clone, ignorata da Git; non copiare cache o artefatti tra host.
6. Aprire il workspace VS Code specifico del sistema: `Ciao-GUI.Kubuntu.code-workspace`, `Ciao-GUI.Windows.code-workspace` o `Ciao-GUI.macOS.code-workspace`.
7. La configurazione comune in `.vscode/settings.json` abilita `"git.autofetch": true`. VS Code esegue quindi periodicamente un fetch in background (intervallo predefinito 180 secondi), senza integrare automaticamente i commit nel clone. Il fetch automatico dipende anche da VS Code, rete, autenticazione Git e disponibilità del remote; non sostituisce il pull esplicito.

## Preparazione delle directory build

All'apertura del workspace VS Code, la task `40 SUPPORTO - Prepara directory build` esegue `scripts/setup/setup-build.py`: usa `python3` su Linux/macOS e `python` su Windows, con trigger `folderOpen`. Lo script predispone le 70 directory senza compilare né cancellare o spostare file. Gli script Bash e PowerShell restano disponibili come riferimento/fallback. Stato e copertura sono registrati in [stato strumenti Python](stato-strumenti.md).

Lo script non usa `-path`: non carica un JSON né un percorso esterno, ma determina la root Git dalla propria posizione.

## Pulizia dei metadati macOS

La task VS Code `41 SUPPORTO - Pulisci metadati macOS` rimuove i soli file AppleDouble (`._*`) e `.DS_Store`. Su Kubuntu/Linux usa `python3 scripts/setup/cleanup-macos-metadata.py`; macOS mantiene lo script Bash e Windows lo script PowerShell. Il confronto operativo su Kubuntu ha rilevato un difetto nel Bash: elimina i metadati anche dentro `.git` annidate. Python esclude correttamente tutte le directory `.git`; questo comportamento è protetto da un test di regressione. Su Kubuntu, `py_compile`, la suite Python aggiornata (**9/9 test PASS**) e il test runtime operativo su repository temporanea sono PASS (2026-12-24): rimossi esattamente 4 metadati; conservati `.git` principale e annidata, file ordinari, symlink e file esterni. L'invocazione della task VS Code 41 tramite Python su Kubuntu resta da verificare; i test sugli altri host restano da eseguire. Dettagli e stato sono registrati in [stato strumenti Python](stato-strumenti.md).

## Differenza tra fetch e pull

- **Fetch** (`git fetch origin`): aggiorna i riferimenti del remote, ad esempio `origin/da-sistemare`, senza modificare il branch corrente o i file di lavoro.
- **Pull** (`git pull --ff-only origin da-sistemare`): scarica e integra gli aggiornamenti nel branch locale, solo se è possibile avanzare senza creare un merge.

Dopo il fetch automatico, VS Code può mostrare i commit in ingresso. Per avere i file aggiornati nel clone locale occorre comunque eseguire il pull.

## Utility check-pull per Kubuntu

Nella root del repository è disponibile `chk-pull.sh`, una utility eseguibile per controllare e sincronizzare il clone Kubuntu. Può essere avviata dalla root con:

```bash
./chk-pull.sh
```

Lo script individua la root Git dalla propria posizione e verifica il repository `Dave2K/Ciao-GUI`, il branch `da-sistemare`, il remote `origin` e la working tree pulita. Solo dopo questi controlli esegue `git pull --ff-only origin da-sistemare`; infine confronta `HEAD` con `origin/da-sistemare` e ricontrolla la working tree. In caso di modifiche locali, branch errato, remote inatteso o divergenza, si arresta senza effettuare stash, reset o altre operazioni distruttive.

La utility automatizza i controlli descritti sotto, ma non sostituisce la gestione manuale delle modifiche locali: prima di avviarla la working tree deve essere pulita.

## Pull da terminale

Prima di ogni pull, controllare il branch e lo stato delle modifiche locali. Se ci sono modifiche non salvate, fermarsi e gestirle prima di proseguire. Il comando `--ff-only` impedisce di creare automaticamente un merge se il branch locale e quello remoto sono divergenti.

### Kubuntu

```bash
clear
cd /home/davide/My_Workspace/repos/Ciao-GUI || exit 1
git status --short --branch
git pull --ff-only origin da-sistemare
```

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

Se `git status` mostra modifiche locali, non eseguire il pull alla cieca: salvare o mettere da parte le modifiche prima. Se il pull `--ff-only` viene rifiutato perché i branch sono divergenti, fermarsi e verificare la storia; non sostituirlo con un pull normale.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — percorsi e regole consolidati nella nuova fonte canonica comune.
- **Registrato il:** 2026-12-21 18:50 — abilitato il fetch automatico comune di VS Code e documentate differenze fetch/pull e procedure di pull per i tre host.

Non duplicare questi percorsi in altri documenti: usare un collegamento a questa pagina.
