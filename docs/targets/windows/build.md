# Build e avvio — Windows desktop

**Host:** VM Windows. **Target:** Native / Slint desktop.

## Avvio

Aprire PowerShell nella root del clone:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/windowsOS-run.ps1
```

Lo script PowerShell propone Release o Debug; Invio seleziona Release. Il terminale deve essere configurato per MSVC e individuare linker e librerie Windows SDK.

È disponibile la conversione Python `scripts/run/windowsOS-run.py`, invocabile con `python scripts/run/windowsOS-run.py` oppure `--profile Release|Debug`. Mantiene gli stessi controlli, directory di build/log e comando Cargo. **DA TESTARE su Windows**: la build e l'avvio reali non sono stati verificati con Python. PowerShell resta il riferimento operativo e non è stato sostituito.

Le task VS Code `02 RUN - Desktop Release` e `01 RUN - Desktop Debug` selezionano direttamente il profilo e usano la directory `build/<host>/native/cargo`.

## Output

Gli artefatti restano nel clone Windows sotto `build/`; non copiarli su Kubuntu o macOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Windows separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).


## Launcher Web Windows — conversione Python

È disponibile `scripts/run/webOS-run.py`, conversione del launcher PowerShell `scripts/run/webOS-run.ps1`. Accetta `--profile Release|Debug` (default Release), verifica Trunk senza imporre una versione esatta e il target `wasm32-unknown-unknown`, usa le directory `build/windows/web`, verifica il backend Google Drive locale su `127.0.0.1:8081` e, se necessario, lo compila/avvia e lo arresta al termine di Trunk.

La suite dedicata è `python scripts/run/tests/test_web_os_windows.py -v` (16 test predisposti). **Non ancora eseguita** nell'ambiente assistente; nessuna build Cargo, verifica HTTP o sessione Trunk reale è stata eseguita. La conversione è **DA TESTARE su Windows**. `webOS-run.ps1` e le task VS Code restano il riferimento operativo.
