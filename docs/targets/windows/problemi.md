# Problemi Windows

## K03 — Helper OAuth Desktop Windows: errore ACL

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21.
- **Stato:** DA SISTEMARE.
- **Target:** Windows / Native.
- **Gravità/Priorità:** S3/P2.
- **Problema:** verifica ACL dell'helper OAuth Desktop non conclusa. La prima esecuzione del test su Windows si è interrotta perché il contatore della funzione `Read-Host` simulata non era accessibile dallo scope dello script helper.
- **Verifica automatica disponibile:** `scripts/test/test-google-drive-oauth-windows.ps1`, documentata in [Testing — Windows desktop](testing.md). Il test usa una configurazione temporanea e credenziali fittizie; non sostituisce il controllo della configurazione reale.
- **Prossimo passo:** correggere la condivisione del contatore tra gli scope PowerShell e ripetere il test ACL su Windows con l'account normale. Mantenere DA SISTEMARE fino alla prova runtime.

## K04 — Gestione dell'esito winget durante l'aggiornamento Git

- **Creato:** 2026-12-21.
- **Ultimo aggiornamento:** 2026-12-21 21:51.
- **Stato:** DA VERIFICARE.
- **Target:** Windows / ambiente.
- **Problema:** durante la task 30, winget ha indicato che non erano disponibili aggiornamenti per Git ma ha restituito -1978335189, il codice ufficiale APPINSTALLER_CLI_ERROR_UPDATE_NOT_APPLICABLE. Lo script ora tratta questo esito separatamente da un errore e lo segnala come assenza di aggiornamento applicabile, senza presentarlo come aggiornamento fallito.
- **Correzione applicata:** aggiunta una gestione esplicita del codice -1978335189 per gli aggiornamenti Git e Python.
- **Prossimo passo:** rieseguire la task 30 su Windows e verificare che Git senza aggiornamenti applicabili non produca più un avviso; mantenere DA VERIFICARE fino alla conferma runtime.
