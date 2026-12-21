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

## Verifica e aggiornamento ambiente

La task unica `30 UPDATE - Verifica e aggiorna ambiente` esegue i controlli diagnostici iniziali, installa i componenti mancanti, aggiorna quelli obsoleti, lascia invariati quelli già conformi e ripete i controlli al termine. Gli script di controllo sono helper interni e non task autonome. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali del sistema operativo restano separati.

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.
