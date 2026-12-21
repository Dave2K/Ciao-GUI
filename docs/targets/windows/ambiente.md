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

È stata approvata la riorganizzazione multipiattaforma delle task ambiente: una sola task VS Code dovrà verificare i prerequisiti, installare i componenti mancanti, aggiornare quelli obsoleti, lasciare invariati quelli già aggiornati e ripetere i controlli al termine. Le anomalie non correggibili in sicurezza dovranno essere segnalate senza interventi automatici.

**Stato della transizione:** la task 23 e la task 30 sono ancora presenti nella configurazione e negli script correnti. La loro unificazione non è ancora stata implementata; fino a quel momento, su Windows la task 30 continua a richiedere privilegi amministrativi e apre Windows Terminal elevato tramite UAC, con ripiego su PowerShell elevata se Windows Terminal non è disponibile. Il controllo della versione di Trunk evita la reinstallazione quando è già `0.22.2`.

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** documentata l'apertura di Windows Terminal elevato per la task 30, con ripiego PowerShell se `wt.exe` non è disponibile.

**Cronologia — 2026-12-21 19:35:** documentato il controllo della versione di Trunk per evitare reinstallazione e ricompilazione quando è già presente la versione `0.22.2`.

**Cronologia — 2026-12-21:** registrata l'approvazione dell'unificazione delle task 23 e 30 in una sola procedura di verifica e aggiornamento, comune a Windows, Kubuntu e macOS; implementazione ancora da eseguire.