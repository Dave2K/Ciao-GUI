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

Lo strumento Linux di verifica e aggiornamento dell'ambiente è implementato in Python in `scripts/setup/update-environment/update-environment.py`; la conversione Linux Bash → Python è completata, ma l'integrazione architetturale resta intermedia. Su VM Ubuntu vergine, il 2026-12-25, la suite `setup-environment` ha superato 38/38 test unitari e l'orchestratore ha restituito PASS. La prova runtime multi-target è riuscita; dopo la rimozione della sola directory installata, Gradle 9.3.1 è stato estratto ed eseguito correttamente senza workaround manuale. Sono state verificate anche la predisposizione delle directory e la diagnostica finale di Rustup, Cargo, Rustc e Gradle. Non è necessario ripetere la prova sull'host Kubuntu. Quando verrà definita la configurazione globale, questo script dovrà essere aggiornato per utilizzarla. Le implementazioni macOS/Windows restano fuori dal target Linux. Per dettagli consultare la [documentazione specifica di update-environment](../../../scripts/setup/update-environment/README.md).


## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.
