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

La task unica `30 UPDATE - Verifica e aggiorna ambiente` usa `scripts/setup/update-environment-macos.py` su macOS e integra nello script i controlli diagnostici iniziali e finali. I controlli iniziali segnalano lo stato prima delle correzioni; al termine la verifica finale determina l'esito della procedura. Il parametro `--verbose` mostra l'output completo dei comandi. Il file `update-environment-macos.sh` resta legacy e non è invocato dalla task. Non esistono script o task autonomi `check-environment`. La procedura installa i componenti mancanti, aggiorna quelli obsoleti e lascia invariati quelli già conformi. Le anomalie non correggibili automaticamente vengono segnalate; gli aggiornamenti generali di macOS e Xcode restano separati.

## Regole

- Usare il workspace `Ciao-GUI.macOS.code-workspace`.
- Usare Xcode completo per iOS; la sola Command Line Tools non basta.
- Distinguere test macOS desktop, iOS Simulator e iPhone reale.
- Tenere `build/` locale alla VM.
