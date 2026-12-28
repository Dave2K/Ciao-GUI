# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: configurazione centrale v2 integrata nei principali strumenti Linux.** `setup-build` ricava le directory da `execution.build_layout`; `update-environment` legge `execution.environment` e i parametri condivisi da `project.json`, tramite `-c FILE` opzionale. La CI PR #60 ha superato 6/6 job e la correzione della selezione system image è integrata in `main` (commit `151d5afa31492c4226e574d8fa46636a095d3041`). La CI post-merge su `main` è in esecuzione; il nuovo aggiornamento e `--check-only` sul clone Kubuntu restano da eseguire dopo il PASS della CI post-merge. Dettagli nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md) e nella [guida testing](testing.md).

Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-28.
