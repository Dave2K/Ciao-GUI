# Primitive legacy per prompt interattivi

## Stato

Questo modulo appartiene alla precedente convenzione di prompt basata su `params.json` e modalità interattiva/non interattiva. È mantenuto temporaneamente per i consumer legacy che lo importano.

**Non usare questo modulo per nuovi strumenti o nuove conversioni.** La configurazione condivisa segue il contratto `project.json` v2 descritto in [config.md](config.md). Questo divieto riguarda le vecchie primitive generiche di raccolta parametri: non vieta interazioni esplicite che fanno parte del flusso funzionale di uno strumento.

## Interazioni attuali non basate sul modulo legacy

La selezione AVD è una specifica operazione di runtime, implementata in `tools/android/avd_selection.py`. Runner e suite Android:

- mostrano il menu quando `--avd-name` non è fornito, anche se è disponibile un solo AVD;
- accettano `--avd-name NOME` per una scelta non interattiva;
- mantengono la scelta soltanto per l'esecuzione corrente e non modificano `project.json`.

Questa selezione non usa le primitive legacy di `interaction.py` e non costituisce un ritorno alla raccolta interattiva di parametri di configurazione.

## File legacy

- `interaction.py`: primitive per prompt e richieste della convenzione precedente.
- `test_interaction.py`: test delle primitive precedenti.

Non rimuovere questi file finché gli strumenti che li importano non sono stati migrati e i riferimenti non sono stati verificati.
