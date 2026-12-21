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
- La task `30 UPDATE - Aggiorna ambiente` può essere usata nel normale workflow quando appropriato; l'aggiornamento Windows usa UAC.
- Non duplicare qui i comandi di build/test: sono nelle cartelle dei target.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).