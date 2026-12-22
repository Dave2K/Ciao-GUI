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

La task unica `30 UPDATE - Verifica e aggiorna ambiente` integra direttamente negli script di aggiornamento i controlli diagnostici iniziali e finali. I controlli iniziali segnalano lo stato prima delle correzioni; al termine la verifica finale determina l'esito della procedura. Non esistono script o task autonomi `check-environment`. La procedura installa i componenti mancanti, aggiorna quelli obsoleti e lascia invariati quelli già conformi. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali del sistema operativo restano separati.

**Ultima verifica documentata (22/12/2026, 03:24 CET):** `bash scripts/setup/update-environment.sh` completato su Kubuntu; controllo finale **31 OK, 1 avviso, 0 errori**. Playwright 1.66.1 e Chromium risultano presenti dopo la predisposizione automatica del virtualenv E2E, inizialmente assente. L'unico avviso riguarda `geoclue.service` in stato `failed`; nessun errore residuo. La verifica è precedente all'allineamento esteso di `update-environment.sh` (Python 3.11+, Playwright e confronto delle revisioni browser, oltre al confronto Marketplace delle estensioni VS Code): l'intera procedura deve essere rieseguita su Kubuntu prima di aggiornare questa baseline.

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.
