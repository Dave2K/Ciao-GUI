# Visual Studio Code

I workspace versionati sono distinti per host:

- `Ciao-GUI.Kubuntu.code-workspace`
- `Ciao-GUI.Windows.code-workspace`
- `Ciao-GUI.macOS.code-workspace`

Aprire il workspace corrispondente al sistema sul quale si lavora. Le configurazioni condivise sono in `.vscode/extensions.json`, `.vscode/settings.json`, `.vscode/tasks.json` e `.vscode/launch.json`; questi file versionati sono la fonte di verità.

## Regole

- Le task VS Code richiamano script del repository: per capire gli effetti consultare [Script](script.md) e la guida del target.
- Usare le configurazioni di debug solo sul target per cui sono state definite.
- La task `Ciao-GUI: prepara directory build` può essere avviata automaticamente con `folderOpen`.
- La task unica `30 UPDATE - Verifica e aggiorna ambiente` sostituisce le precedenti task 23 CONTROL e 30 UPDATE. Esegue un controllo diagnostico iniziale, installa i componenti mancanti, aggiorna quelli obsoleti, evita reinstallazioni non necessarie e ripete i controlli al termine. Gli script di controllo restano disponibili come helper interni, non come task separata.
- Su Windows l'aggiornamento usa UAC e apre Windows Terminal elevato; su Kubuntu e macOS usa i rispettivi gestori di pacchetti e strumenti di piattaforma.
- Non duplicare qui i comandi di build/test: sono nelle cartelle dei target.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** implementata la task unica multipiattaforma di verifica e aggiornamento ambiente.
