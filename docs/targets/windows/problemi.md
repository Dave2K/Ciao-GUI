# Problemi Windows

## K03 — Helper OAuth Desktop Windows: errore ACL

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21 17:14.
- **Stato:** DA SISTEMARE.
- **Target:** Windows / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** verifica ACL dell'helper OAuth Desktop non conclusa.
- **Prossimo passo:** ripetere il collaudo ACL con privilegi adeguati e verificare i permessi effettivi.

## K04 — Gestione dell'esito winget durante l'aggiornamento Git

- **Creato:** 2026-12-21.
- **Ultimo aggiornamento:** 2026-12-21 21:51.
- **Stato:** DA VERIFICARE.
- **Target:** Windows / ambiente.
- **Problema:** durante la task 30, winget ha indicato che non erano disponibili aggiornamenti per Git ma ha restituito -1978335189, il codice ufficiale APPINSTALLER_CLI_ERROR_UPDATE_NOT_APPLICABLE. Lo script ora tratta questo esito separatamente da un errore e lo segnala come assenza di aggiornamento applicabile, senza presentarlo come aggiornamento fallito.
- **Correzione applicata:** aggiunta una gestione esplicita del codice -1978335189 per gli aggiornamenti Git e Python.
- **Prossimo passo:** rieseguire la task 30 su Windows e verificare che Git senza aggiornamenti applicabili non produca più un avviso; mantenere DA VERIFICARE fino alla conferma runtime.
