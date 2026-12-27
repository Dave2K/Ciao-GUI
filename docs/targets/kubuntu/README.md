# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: configurazione centrale v2 integrata nei primi strumenti Linux.** `setup-build` ricava le 70 directory dalla sezione `execution.build_layout`; `update-environment` legge `execution.environment` e i parametri condivisi da `project.json`, tramite `-c FILE` opzionale. La nuova integrazione ha superato CI Linux (11/11 gruppi, 0 FAIL); le suite storiche Linux/VM restano baseline della precedente implementazione. La verifica runtime sul clone Kubuntu, inclusa la pipeline Android reale, resta da eseguire. Dettagli nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).


Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-25.
