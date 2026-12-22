# update-environment

Conversione progressiva dello strumento `scripts/setup/update-environment.sh` in Python.

## Stato della prima fase

La prima fase introduce la struttura dedicata, il modello JSON e la validazione della configurazione. Non installa né aggiorna ancora componenti: la gestione delle toolchain e i controlli diagnostici saranno integrati progressivamente.

## File

- `update-environment.py`: punto di ingresso Python.
- `params.example.json`: modello versionabile della configurazione Linux.
- `params.json`: configurazione operativa locale, ignorata da Git.
- `tests/test_update_environment.py`: test della configurazione.
- `tests/fixtures/params.test.json`: configurazione ridotta per i test.

## Politiche di versione

- `exact`: richiede `required_version`.
- `latest`: segue l'ultima versione stabile disponibile; è il valore predefinito.
- `range`: richiede `min_version`, `max_version` o entrambi; gli estremi sono inclusivi. È ammesso un solo estremo per rappresentare un limite aperto.

Il confronto semantico e la selezione delle versioni saranno implementati negli adapter dei singoli moduli.

Ogni target e ogni modulo ha `enabled`. Un modulo potrà essere elaborato soltanto quando piattaforma, target e modulo saranno abilitati. Per ora è supportata soltanto la piattaforma `linux`; Windows e macOS sono valori previsti per l'estensione futura.

## Configurazione locale

Dalla root del repository: `cp scripts/setup/update-environment/params.example.json scripts/setup/update-environment/params.json`.

`params.json` è escluso dal versionamento dalla regola `**/params.json` già presente in `.gitignore`.
