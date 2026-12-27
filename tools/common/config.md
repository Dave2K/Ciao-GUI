# Configurazione comune degli strumenti Python

## Contratto canonico

La configurazione strutturale e operativa condivisa del progetto è mantenuta in `project.json` v2 nella root della repository. Il lettore comune è `tools/common/project_config.py`:

- carica il file canonico indipendentemente dalla directory corrente;
- accetta `-c FILE` per selezionare una fixture o configurazione alternativa;
- risolve i percorsi relativi rispetto alla root della repository;
- rifiuta JSON malformato, chiavi duplicate, radice non oggetto e versioni di schema non supportate;
- verifica la presenza della sezione `execution`.

Esempi:

```bash
python3 scripts/setup/setup-build.py
python3 scripts/setup/setup-build.py -c project-test.json
```

La validazione completa dello schema e dei vincoli semantici è eseguita da `scripts/project-config/validate-project.py`. Il lettore comune controlla il contenitore e la versione; ogni consumer deve validare anche i campi specifici della propria sezione prima di avviare operazioni con effetti collaterali.

## Dati persistenti e stato runtime

`project.json` contiene dati strutturali e operativi condivisi dell'istanza: ad esempio nome/package dell'app, profili, toolchain, timeout e layout di build. Non deve contenere segreti, credenziali, percorsi assoluti del clone o stato volatile dell'host.

Non registrare come preferenza persistente la selezione di un dispositivo collegato o di un AVD scelto per un singolo test. Per Android, `avd_name` e `serial` restano null nella configurazione condivisa; il runner riceve la scelta tramite `--avd-name NOME` oppure la richiede interattivamente. Il nome e il seriale vengono propagati soltanto nell'esecuzione corrente, anche tramite configurazioni temporanee per i processi figli.

I percorsi di build condivisi sono relativi a `build/` e dichiarati in `execution.build_layout`. Lo stato runtime (tool installati, dispositivi collegati, SDK disponibili) viene rilevato durante l'esecuzione e non memorizzato come configurazione statica.

## CLI

`-c FILE` è il selettore comune del file di configurazione. Se omesso, viene caricato `project.json` dalla root della repository. I parametri che selezionano la singola invocazione (per esempio `--target`, `--step`, `--scenario`, `--avd-name` o `--serial`) possono restare nella CLI quando descrivono il contesto di quel run e non devono aggiornare la configurazione persistente.

I parametri CLI non sono tutti universali: ogni strumento documenta le opzioni che effettivamente supporta. `--avd-name`, per esempio, è previsto dal runner Android e dai coordinatori che lo espongono, non da ogni utility Android.

Il flag `--vscode` resta un flag di contesto riservato agli strumenti che devono adattare la sola interazione del terminale; non modifica la configurazione operativa.

## Compatibilità legacy

`tools/common/config.py` implementa il precedente contratto per `params.json` e `-path`. È mantenuto temporaneamente per i consumer non ancora migrati; non va usato per nuovi strumenti o nuove integrazioni. I file `params.json` e `params.example.json` restano soltanto finché esistono consumer legacy che li richiedono. La rimozione avverrà dopo la migrazione e la verifica di tutti i consumer, inclusi Windows e macOS.

## Test

Esecuzione dalla root del repository:

```bash
python3 -m unittest tools.common.test_project_config -v
python3 scripts/project-config/validate-project.py
python3 -m unittest discover -s scripts/project-config/tests -p "test_validate_project.py" -v
```
