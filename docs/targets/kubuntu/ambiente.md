# Ambiente — Kubuntu

**Ruolo:** host Linux principale per Native desktop, Android e sviluppo/test Web. La VM Windows e la VM macOS sono host distinti per i rispettivi target.

La root del clone locale non va duplicata qui: è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Linux](build.md)
- [Testing Native Linux](testing.md)
- [Android](../android/README.md)
- [Web](../web/README.md)

## Verifica e aggiornamento ambiente

È stata approvata la riorganizzazione multipiattaforma delle task ambiente: una sola task VS Code dovrà verificare i prerequisiti, installare i componenti mancanti, aggiornare quelli obsoleti, lasciare invariati quelli già aggiornati e ripetere i controlli al termine. Le anomalie non correggibili in sicurezza dovranno essere segnalate senza interventi automatici.

**Stato della transizione:** la task 23 e la task 30 sono ancora presenti nella configurazione e negli script correnti. La loro unificazione non è ancora stata implementata; fino a quel momento resta in uso la procedura separata attuale.

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** registrata l'approvazione dell'unificazione delle task 23 e 30 in una sola procedura di verifica e aggiornamento, comune a Windows, Kubuntu e macOS; implementazione ancora da eseguire.