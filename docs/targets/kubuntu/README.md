# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: configurazione centrale v2 integrata nei primi strumenti Linux.** `setup-build` ricava le directory da `execution.build_layout`; `update-environment` legge `execution.environment` e i parametri condivisi da `project.json`, tramite `-c FILE` opzionale. CI Linux PASS 11/11 gruppi, 0 FAIL. La verifica runtime sul clone Kubuntu è in corso; l'output del 27/12 ha evidenziato un test Native Logging che imponeva erroneamente `main` e un percorso AVD non risolto dal controllo ambiente. Dettagli nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).


Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-25.
