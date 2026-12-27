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

La validazione completa dello schema e dei vincoli semantici è eseguita da `scripts/project-config/validate-project.py`. Gli strumenti devono selezionare la propria sezione di `execution` e validare i dati specifici prima di avviare operazioni con effetti collaterali.

## Dati locali e sensibili

Non inserire in `project.json` segreti, credenziali, identificativi di dispositivi, percorsi assoluti del clone o preferenze personali. I percorsi di build condivisi sono relativi a `build/` e dichiarati in `execution.build_layout`. Lo stato runtime (tool installati, dispositivi collegati, SDK disponibili) viene rilevato durante l'esecuzione e non memorizzato come configurazione statica.

## CLI

`-c FILE` è l'unico selettore comune del file di configurazione. Se omesso, viene caricato `project.json` dalla root della repository. I parametri che selezionano la singola invocazione (per esempio `--target`, `--step`, `--silent` o `--verbose`) possono restare nella CLI quando descrivono il contesto dell'esecuzione e non duplicano valori persistenti del progetto.

Il flag `--vscode` resta un flag di contesto riservato agli strumenti che devono adattare la sola interazione del terminale; non modifica la configurazione.

## Compatibilità legacy

`tools/common/config.py` implementa il precedente contratto per `params.json` e `-path`. È mantenuto temporaneamente per i consumer non ancora migrati; non va usato per nuovi strumenti o nuove integrazioni. I file `params.json` e `params.example.json` restano soltanto finché esistono consumer legacy che li richiedono. La rimozione avverrà dopo la migrazione e la verifica di tutti i consumer, inclusi Windows e macOS.

## Test

Esecuzione dalla root del repository:

```bash
python3 -m unittest tools.common.test_project_config -v
python3 scripts/project-config/validate-project.py
python3 -m unittest discover -s scripts/project-config/tests -p "test_validate_project.py" -v
```
