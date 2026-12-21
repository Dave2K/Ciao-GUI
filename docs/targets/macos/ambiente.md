# Ambiente — macOS

**Ruolo:** VM macOS per Native desktop, iOS/Xcode e sviluppo/test Web.

La root del clone locale è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native macOS](build.md)
- [Testing Native macOS](testing.md)
- [iOS](../ios/README.md)
- [Web](../web/README.md)

## Verifica e aggiornamento ambiente

La task unica `30 UPDATE - Verifica e aggiorna ambiente` esegue i controlli diagnostici iniziali, installa i componenti mancanti, aggiorna quelli obsoleti, lascia invariati quelli già conformi e ripete i controlli al termine. Gli script di controllo sono helper interni e non task autonome. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali del sistema operativo restano separati.

## Regole

- Usare il workspace `Ciao-GUI.macOS.code-workspace`.
- Usare Xcode completo per iOS; la sola Command Line Tools non basta.
- Distinguere test macOS desktop, iOS Simulator e iPhone reale.
- Tenere `build/` locale alla VM.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).

**Cronologia — 2026-12-21:** implementata la task unica multipiattaforma di verifica e aggiornamento ambiente.