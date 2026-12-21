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

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).