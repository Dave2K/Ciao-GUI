# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: conversione Linux Bash → Python completata; integrazione architetturale ancora intermedia.** Su VM Ubuntu vergine, il 2026-12-25, `setup-environment` ha superato 38/38 test unitari; orchestratore e runtime multi-target PASS. Sono state verificate anche la predisposizione delle directory e la reinstallazione pulita di Gradle 9.3.1 senza workaround manuale. Non è necessario ripetere questa prova sull'host Kubuntu. Quando verrà definita la configurazione globale, `update-environment` dovrà essere adeguato per utilizzarla. Dettagli nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).


Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-25.
