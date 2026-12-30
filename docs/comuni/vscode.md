# Visual Studio Code

I workspace versionati sono distinti per host:

- `Ciao-GUI.Linux.code-workspace`
- `Ciao-GUI.Windows.code-workspace`
- `Ciao-GUI.macOS.code-workspace`

Aprire il workspace corrispondente al sistema sul quale si lavora. Le configurazioni condivise sono in `.vscode/extensions.json`, `.vscode/settings.json`, `.vscode/tasks.json` e `.vscode/launch.json`; questi file versionati sono la fonte di verità. Le task comuni restano in `.vscode/tasks.json`; le task esclusive di una piattaforma sono definite nella proprietà `tasks` del relativo file `.code-workspace`.

## Estensioni

Le estensioni raccomandate sono elencate in `.vscode/extensions.json`; gli script di aggiornamento ambiente ne verificano/installano l'elenco previsto. È ancora **DA SISTEMARE** l'aggiunta dell'estensione ufficiale Python (`ms-python.python`): vedere [K14 — Estensione Python mancante](problemi-trasversali.md#k14--estensione-python-mancante-in-visual-studio-code).

## Regole

- La configurazione condivisa `.vscode/tasks.json` e le task eventualmente definite nei workspace `.code-workspace` sono validate staticamente da `scripts/test/validate-vscode-tasks.py`: sintassi JSON senza chiavi duplicate, struttura delle task, tipi e override Windows/Linux/macOS, argomenti, opzioni, metadati, gruppi, presentation, problem matcher e runOptions, label univoche tra task condivise e workspace attivo (i workspace host sono mutuamente esclusivi), dipendenze risolte, directory workspace esistenti e script referenziati esistenti e confinati nella repository. Il controllo è incluso nello step generale `test-runner`/`all` e nella CI; la task VS Code `09 TEST - Runner e configurazione VS Code`, inclusa nella task aggregata `10 TEST - Esegue tutti i test`, richiama tale step. I relativi test unitari rientrano in `python-unit-tests`.

- Le task VS Code richiamano script del repository: per capire gli effetti consultare [Script](script.md) e la guida del target.
- I task di test usano la messaggistica essenziale del runner: mostrano gli esiti e la motivazione di FAIL/BLOCKED senza riversare l'output completo dei processi figli. Per la diagnostica completa rilanciare lo stesso comando `scripts/test/test-suite.py` aggiungendo `--verbose`; controlli, report e codici di uscita restano invariati.
- `.vscode/tasks.json` contiene le task condivise. Le task di avvio Android sono definite soltanto in `Ciao-GUI.Linux.code-workspace`: `05 [WS] RUN - Android Debug (Linux)` avvia la build Debug e `06 [WS] RUN - Android Release (Linux)` avvia la build Release, entrambe senza test funzionali. I test sono task condivise `16 TEST - Android (Linux)` e `17 TEST - Android tools (Linux)`, incluse nella task aggregata 10; sugli host diversi da Linux vengono registrate come `SKIP`. Le task iOS sono definite soltanto in `Ciao-GUI.macOS.code-workspace`. Il workspace Windows non dichiara task mobile.
- Usare le configurazioni di debug solo sul target per cui sono state definite.
- La task unica `40 SUPPORTO - Avvio workspace` viene avviata automaticamente con `folderOpen` e passa `--vscode` al coordinatore: stampa il messaggio finale e termina senza attendere INVIO. La chiusura/gestione del terminale è demandata a VS Code. L'avvio manuale senza flag attende INVIO soltanto su un terminale interattivo. Non esiste una task 41 separata per i due script.
- La task unica `30 UPDATE - Verifica e aggiorna ambiente` sostituisce le precedenti task 23 CONTROL e 30 UPDATE. Esegue un controllo diagnostico iniziale, installa i componenti mancanti, aggiorna quelli obsoleti, evita reinstallazioni non necessarie e ripete i controlli al termine. Gli script di controllo restano disponibili come helper interni, non come task separata.
- Su Windows l'aggiornamento usa UAC e apre Windows Terminal elevato; su Linux e macOS usa i rispettivi gestori di pacchetti e strumenti di piattaforma.
- Non duplicare qui i comandi di build/test: sono nelle cartelle dei target.

## Provenienza delle task

Il terminale VS Code mostra il titolo della task nella riga `Executing task`. Le task condivise in `.vscode/tasks.json` usano label semplici, senza il percorso del file sorgente. Le task specifiche del workspace Linux collocano prima il numero d'ordine e poi il prefisso `[WS]` (per esempio `05 [WS]`), così restano ordinate insieme alle task condivise. Il validatore controlla questa convenzione e risolve i riferimenti `dependsOn` e `preLaunchTask`. I workspace degli altri host mantengono temporaneamente le label precedenti fino alla rispettiva fase di aggiornamento.
