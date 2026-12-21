# Problemi Windows

## K03 — Helper OAuth Desktop Windows: errore ACL

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Cronologia introdotta:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Windows / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** verifica ACL dell'helper OAuth Desktop non conclusa.
- **Prossimo passo:** ripetere il collaudo ACL con privilegi adeguati e verificare i permessi effettivi.
- **Cronologia:** 2026-12-21 17:14 — Assistente: voce separata dal registro misto; timestamp di registrazione introdotto, data originaria non ricostruibile.

## K04 — Gestione dell'esito winget durante l'aggiornamento Git

- **Creato:** 2026-12-21.
- **Ultimo aggiornamento:** 2026-12-21 20:06.
- **Stato:** DA VERIFICARE.
- **Target:** Windows / ambiente.
- **Problema:** durante la task 30, winget ha indicato che non erano disponibili aggiornamenti per Git ma ha restituito il codice `-1978335189`, interpretato dallo script come avviso. La verifica diagnostica finale ha comunque riportato 21 OK, 0 avvisi e 0 errori.
- **Prossimo passo:** verificare il significato del codice restituito da winget e correggere la gestione del caso in cui non vi siano aggiornamenti disponibili.
