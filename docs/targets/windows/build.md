# Build e avvio — Windows desktop

**Host:** VM Windows. **Target:** Native / Slint desktop.

## Avvio

Aprire PowerShell nella root del clone:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/run/windowsOS-run.ps1
```

Lo script propone Release o Debug; Invio seleziona Release. Il terminale deve essere configurato per MSVC e individuare linker e librerie Windows SDK.

Le task VS Code `Ciao-GUI: run desktop Release` e `Ciao-GUI: run desktop Debug` selezionano direttamente il profilo e usano la directory `build/<host>/native/cargo`.

## Output

Gli artefatti restano nel clone Windows sotto `build/`; non copiarli su Kubuntu o macOS.

## Cronologia

- **Cronologia introdotta:** 2026-12-21 17:14 — procedura Native Windows separata dalla guida multipiattaforma.
- **Ultimo aggiornamento:** 2026-12-21 17:14.

Per i test vedere [testing.md](testing.md); per i prerequisiti [toolchain.md](toolchain.md).
