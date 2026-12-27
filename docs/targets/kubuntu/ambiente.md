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

Lo strumento Linux di verifica e aggiornamento dell'ambiente legge ora la configurazione da `project.json`, sezione `execution.environment`, tramite il lettore comune `tools/common/project_config.py`. La CLI mantiene `--platform` e `--target` come selettori del contesto e usa `-c FILE` per una fixture/configurazione alternativa; non usa più `params.json` come fonte operativa. La configurazione centralizzata comprende anche versioni e checksum Gradle, versioni Android e le estensioni VS Code. Le implementazioni Windows/macOS restano da migrare. CI Linux PASS 11/11 gruppi con i test aggiornati. Le baseline runtime del 2026-12-25/26 descrivono la precedente configurazione e non certificano la nuova integrazione. La verifica runtime sul clone Kubuntu è in corso; il controllo dei percorsi AVD è stato esteso per risolvere anche i profili con directory personalizzata dichiarata nel relativo file `.ini`. Per dettagli consultare la [documentazione specifica di update-environment](../../../scripts/setup/update-environment/README.md).


## Regole

- Usare il workspace VS Code Kubuntu.
- Tenere `build/` locale al clone.
- Android si compila su Kubuntu; preferire AVD per i test UI.
- Non considerare un test Linux come verifica Windows o macOS.
