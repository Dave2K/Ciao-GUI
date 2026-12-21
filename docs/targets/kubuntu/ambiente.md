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

La task unica `30 UPDATE - Verifica e aggiorna ambiente` esegue i controlli diagnostici iniziali, installa i componenti mancanti, aggiorna quelli obsoleti, lascia invariati quelli già conformi e ripete i controlli al termine. Gli script di controllo sono helper interni e non task autonome. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali del sistema operativo restano separati.

## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** implementata la task unica multipiattaforma di verifica e aggiornamento ambiente.