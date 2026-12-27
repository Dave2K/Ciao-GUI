# Primitive legacy per prompt interattivi

## Stato

Questo modulo conserva primitive di input/menu nate nella precedente convenzione basata su `params.json`. Non è il lettore della configurazione e non deve essere usato per raccogliere parametri operativi da salvare: la configurazione condivisa segue `project.json` v2, descritto in [config.md](config.md).

**Uso attuale:** `tools/android/avd_selection.py` importa `interactive_mode` e `choose_value` per presentare menu espliciti di selezione AVD. Questo uso è circoscritto a una scelta runtime e non scrive alcun dato nella configurazione persistente. Non rimuovere o modificare le primitive finché questo consumer e gli altri import residui non sono stati migrati e verificati.

## Selezione AVD

Runner e suite Android:

- mostrano il menu quando `--avd-name` non è fornito, anche se è disponibile un solo AVD;
- accettano `--avd-name NOME` per una scelta non interattiva;
- mantengono la scelta soltanto per l'esecuzione corrente e non modificano `project.json`.

La selezione usa le primitive di menu di questo modulo, ma non reintroduce il vecchio modello di raccolta interattiva della configurazione.

## File legacy

- `interaction.py`: primitive per prompt e richieste della convenzione precedente.
- `test_interaction.py`: test delle primitive precedenti.

Non rimuovere questi file finché gli strumenti che li importano non sono stati migrati e i riferimenti non sono stati verificati.
