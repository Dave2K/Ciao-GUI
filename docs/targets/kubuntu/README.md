# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: conversione Linux Bash → Python completata.** Launcher, helper e utility Linux usano Python; i corrispondenti script Bash e i riferimenti operativi sono stati rimossi. La suite `setup-environment` è PASS (38/38 test unitari su VM Ubuntu, 2026-12-25). La prova reale multi-target su VM Ubuntu è terminata con esito OK dopo un workaround manuale per il permesso eseguibile di Gradle. Il ripristino automatico dei permessi Unix nell'estrazione ZIP è ora implementato e coperto da test unitario; resta da verificare una nuova estrazione runtime senza workaround. Architettura, configurazione, inventario, avanzamento e verifiche sono documentati nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).


Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-25.
