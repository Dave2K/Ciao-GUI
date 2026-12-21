# Script del repository

La directory `scripts/` contiene launcher, build helper, test runner, controlli ambiente, aggiornamenti e configurazione locale. Il codice degli script è la fonte di verità: questa pagina è un indice, non duplica i parametri implementati.

## Aree

| Percorso | Responsabilità |
|---|---|
| `scripts/run/` | Avvio/build per target desktop, Web, Android e iOS |
| `scripts/build/` | Helper di compilazione richiamati dai launcher o da Xcode |
| `scripts/test/` | Suite e verifiche automatizzate |
| `scripts/configure/` | Configurazioni locali, incluse credenziali OAuth |
| `scripts/update/` | Aggiornamento di componenti e dipendenze |
| `scripts/check/` | Controlli non distruttivi dell'ambiente |

## Regole di sicurezza

- Leggere lo script prima di eseguirlo se gli effetti non sono chiari.
- Distinguere launcher, build helper, test, controllo e aggiornamento: non sono intercambiabili.
- Non inserire segreti nei parametri, log, repository o output condivisi.
- Non eseguire manualmente helper che sono chiamati da Xcode o da un altro launcher.
- Usare le guide del target per i comandi operativi e le variabili specifiche.
- Dopo una modifica a uno script, aggiornare solo la guida canonica interessata e verificarne i riferimenti.

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).