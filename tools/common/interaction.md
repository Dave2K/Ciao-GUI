# Primitive legacy per prompt interattivi

## Stato

Questo modulo appartiene alla precedente convenzione basata su prompt e modalità interattiva/non interattiva. È mantenuto temporaneamente perché alcuni strumenti non sono ancora migrati.

**Non usare per nuovi strumenti o nuove conversioni.** Il contratto attuale è la configurazione JSON obbligatoria descritta in [config.md](config.md): l'unico argomento CLI ammesso è `-path`, senza prompt per raccogliere parametri operativi.

## File legacy

- `interaction.py`: primitive per prompt e richieste interattive.
- `test_interaction.py`: test delle primitive precedenti.

Non rimuovere questi file finché gli strumenti che li importano non sono stati migrati e i riferimenti non sono stati verificati.
