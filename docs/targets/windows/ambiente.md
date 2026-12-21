# Ambiente — Windows

**Ruolo:** VM Windows per Native desktop e sviluppo/test Web. Android viene compilato su Kubuntu; iOS su macOS.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Windows](build.md)
- [Testing Native Windows](testing.md)
- [Web](../web/README.md)

## Controllo codice sorgente Git in VS Code

Nel workspace Windows è disabilitato il pulsante **Sincronizza modifiche** (`git.showActionButton.sync: false`), che esegue sia pull sia push. Per ricevere gli aggiornamenti remoti usare il comando **Git: Pull** dalla tavolozza dei comandi o **Pull** dal menu `...` di Controllo codice sorgente. Il pulsante di sincronizzazione nella barra di stato è distinto e non viene modificato da questa impostazione.

## Task di aggiornamento ambiente

La task **30 UPDATE - Aggiorna ambiente** richiede privilegi amministrativi. Su Windows lo script apre una nuova finestra di **Windows Terminal** elevata tramite UAC ed esegue al suo interno PowerShell 7 (`pwsh.exe`). Se Windows Terminal non è disponibile, usa come ripiego una nuova sessione PowerShell elevata. Per Trunk verifica prima la versione installata: se è già `0.22.2`, salta l'installazione e la compilazione; esegue `cargo install` soltanto se Trunk manca o la versione è diversa. La task **23 CONTROL - Controllo ambiente** resta una verifica non distruttiva e non richiede elevazione.

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** documentata l'apertura di Windows Terminal elevato per la task 30, con ripiego PowerShell se `wt.exe` non è disponibile.

**Cronologia — 2026-12-21 19:35:** documentato il controllo della versione di Trunk per evitare reinstallazione e ricompilazione quando è già presente la versione `0.22.2`.