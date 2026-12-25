# Target Kubuntu / Linux

**ID nuovi:** `KUB-###`  
**Host:** Kubuntu. **Destinazioni:** Native Linux desktop e host Android; Web può essere sviluppato e testato anche qui.

## Guide
- [Ambiente](ambiente.md)
- [Toolchain](toolchain.md)
- [Build](build.md)
- [Testing](testing.md)

## Conversione di update-environment

**Stato: conversione Linux Bash → Python completata.** Launcher, helper e utility Linux usano Python; i corrispondenti script Bash e i riferimenti operativi sono stati rimossi. Su VM Ubuntu, il 2026-12-25, la suite `setup-environment` ha superato 38/38 test unitari e l'orchestratore ha restituito PASS. La prova runtime multi-target è riuscita; dopo la rimozione della sola directory installata, Gradle 9.3.1 è stato estratto ed eseguito correttamente senza workaround manuale. La verifica runtime su host Kubuntu resta distinta e non è ancora eseguita. Dettagli nella [documentazione di update-environment](../../../scripts/setup/update-environment/README.md).


Kubuntu non ha un file `problemi.md` perché non risultano problemi esclusivi del target nel registro precedente. Crearlo quando necessario.

**Ultimo aggiornamento:** 2026-12-25.
