# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: conversione Linux Bash → Python completata.** Launcher, helper e utility Linux usano Python; i corrispondenti script Bash e i riferimenti operativi sono stati rimossi. La baseline della suite `setup-environment` è PASS (31/31 unit test su VM Ubuntu); sono stati aggiunti due test di regressione per il bootstrap Rustup, ancora da eseguire. La prima prova reale di installazione si è arrestata perché mancava il bootstrap Rustup; la correzione è ora implementata e la ripetizione della prova reale è il passaggio successivo. Architettura, configurazione, inventario, avanzamento e verifiche sono documentati nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).


Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-22.
