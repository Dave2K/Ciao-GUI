# Ambiente — Kubuntu

**Ruolo:** host Linux principale per Native desktop, Android e sviluppo/test Web. La VM Windows e la VM macOS sono host distinti per i rispettivi target.

La root del clone locale non va duplicata qui: è mantenuta esclusivamente in [Workspace e sincronizzazione Git](../../comuni/workspace-e-sincronizzazione.md).

## Guide operative

- [Toolchain](toolchain.md)
- [Build Native Linux](build.md)
- [Testing Native Linux](testing.md)
- [Android](../android/README.md)
- [Web](../web/README.md)

## Conversione di update-environment

Lo strumento Linux di verifica e aggiornamento dell'ambiente è implementato in Python in `scripts/setup/update-environment/update-environment.py`; la conversione degli script Linux è completata. La suite `setup-environment` è PASS (38/38 test unitari su VM Ubuntu, 2026-12-25). La prova reale multi-target è terminata con esito OK dopo un workaround manuale sul permesso eseguibile di Gradle. La correzione dell'estrazione ZIP che ripristina i permessi Unix è coperta da test unitario; la nuova estrazione runtime senza workaround resta da verificare. Le implementazioni macOS/Windows restano fuori dal target Linux. Per dettagli e stato aggiornato consultare la [documentazione specifica di update-environment](../../../scripts/setup/update-environment/README.md).


## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.
