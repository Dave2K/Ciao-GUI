# Problemi Windows

## K03 — Helper OAuth Desktop Windows: verifica ACL

- **Creato:** non ricostruibile.
- **Ultimo aggiornamento:** 2026-12-21.
- **Stato:** TESTATO E VERIFICATO.
- **Target:** Windows / Native.
- **Gravità/Priorità:** S3/P2.
- **Esito:** PASS del test `scripts/test/test-google-drive-oauth-windows.ps1` su Windows. Entrambi i file OAuth temporanei contengono i valori fittizi attesi e hanno ACL protette con accesso completo soltanto all'utente corrente, a SYSTEM e al gruppo Administrators.
- **Commit testato:** `b251a73bc81efdf81659a0ced386b2302e1c0b49`.
- **Ambito:** verifica isolata dell'helper e delle ACL; non certifica il consenso OAuth reale con Google né configurazioni preesistenti.

## K04 — Gestione dell'esito winget durante l'aggiornamento Git

- **Creato:** 2026-12-21.
- **Ultimo aggiornamento:** 2026-12-22 02:29 (Europe/Rome).
- **Stato:** TESTATO E VERIFICATO.
- **Target:** Windows / ambiente.
- **Problema:** durante la task 30, winget ha indicato che non erano disponibili aggiornamenti per Git ma ha restituito -1978335189, il codice ufficiale APPINSTALLER_CLI_ERROR_UPDATE_NOT_APPLICABLE. Lo script ora tratta questo esito separatamente da un errore e lo segnala come assenza di aggiornamento applicabile, senza presentarlo come aggiornamento fallito.
- **Correzione applicata:** aggiunta una gestione esplicita del codice -1978335189 per gli aggiornamenti Git e Python.
- **Verifica runtime:** task `30 UPDATE - Verifica e aggiorna ambiente` eseguita su Windows il 2026-12-22. Winget ha segnalato `No available upgrade found` / `No newer package versions are available from the configured sources` per Git e Python; entrambi sono stati classificati come `UPDATE_NOT_APPLICABLE`, senza avvisi. La diagnostica iniziale e finale ha riportato 23 OK, 0 avvisi e 0 errori; aggiornamento Visual Studio terminato con exit code 0 e messaggio «Non sono disponibili aggiornamenti». La procedura si è conclusa con codice 0. K04 è quindi chiuso.
