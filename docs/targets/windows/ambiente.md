# Ambiente — Windows

**Ruolo:** VM Windows per Native desktop e sviluppo/test Web. Android viene compilato su Kubuntu; iOS su macOS.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Windows](build.md)
- [Testing Native Windows](testing.md)
- [Web](../web/README.md)

## Verifica e aggiornamento ambiente

La task unica `30 UPDATE - Verifica e aggiorna ambiente` integra direttamente nello script PowerShell i controlli diagnostici iniziali e finali. I controlli iniziali segnalano lo stato prima delle correzioni; i prerequisiti mancanti che lo script può installare o ripristinare sono normalmente avvisi, ma Chromium Playwright non genera un avviso preliminare perché la sua installazione è già prevista esplicitamente nella fase di aggiornamento. Al termine la verifica finale determina l'esito della procedura e segnala come errori gli eventuali prerequisiti ancora mancanti. Non esistono script o task autonomi `check-environment`. La procedura installa i componenti mancanti, aggiorna quelli obsoleti e lascia invariati quelli già conformi. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali di Windows restano separati.

## Regole

- Usare il workspace `Ciao-GUI.Windows.code-workspace`.
- Aprire PowerShell configurato per MSVC e Windows SDK.
- Tenere `build/` locale alla VM.
- Non trasferire gli esiti dei test Kubuntu alla VM Windows.
