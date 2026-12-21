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

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** documentata l'apertura di Windows Terminal elevato per la task 30, con ripiego PowerShell se `wt.exe` non è disponibile.

**Cronologia — 2026-12-21 19:35:** documentato il controllo della versione di Trunk per evitare reinstallazione e ricompilazione quando è già presente la versione `0.22.2`.

**Cronologia — 2026-12-21:** implementata la task unica multipiattaforma di verifica e aggiornamento ambiente.

**Cronologia — 2026-12-21 20:00:** prima esecuzione della nuova task 30 su Windows completata in meno di un minuto. Verifica iniziale e finale: 21 OK, 0 avvisi, 0 errori. I componenti già conformi sono rimasti invariati e Trunk non è stato ricompilato. Rilevata un'anomalia non bloccante nella gestione del codice winget `-1978335189` durante il controllo aggiornamenti Git, da correggere.
