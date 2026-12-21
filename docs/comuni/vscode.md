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
- È stata approvata una sola task multipiattaforma di verifica e aggiornamento ambiente, in sostituzione delle attuali task 23 CONTROL e 30 UPDATE. Dovrà eseguire controlli iniziali, installare/aggiornare solo i componenti necessari e ripetere i controlli al termine. La modifica a `.vscode/tasks.json` e agli script Windows/Linux/macOS è ancora da implementare: fino ad allora restano valide le task attuali.
- Non duplicare qui i comandi di build/test: sono nelle cartelle dei target.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** registrata l'approvazione della task unica multipiattaforma per verifica e aggiornamento ambiente; implementazione ancora da eseguire.