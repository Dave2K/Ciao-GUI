# Google Drive

## Ambito

Google Drive è un trasferimento manuale del backup To Do JSON, non una sincronizzazione automatica, un merge o un browser del Drive. Il file gestito è `Ciao-GUI-ToDo.json` nella root del Drive; l'app lo identifica tramite `appProperties` oltre al nome.

## Componenti

- Native desktop: autenticazione OAuth e trasferimento esplicito tramite API Google Drive.
- iOS: client OAuth di tipo iOS e flusso di autorizzazione mobile.
- Web: frontend Leptos e backend locale per custodire le credenziali e gestire OAuth/Drive.
- Lo scope desktop/Web deve restare il più limitato possibile: `drive.file`.

## Sicurezza

- Non inserire Client ID/Secret, token, keystore o credenziali nel repository.
- Non inserire Client Secret nel frontend Web.
- Le credenziali locali vanno salvate nelle directory utente previste dal codice, con permessi/ACL appropriati.
- Le app desktop sono client pubblici: PKCE è importante; non trattare un secret incorporato nel client come segreto affidabile.
- Non usare account o token reali nei test automatici: simulare le risposte HTTP/OAuth.
- Non registrare token o contenuti sensibili nei log.

## Configurazione e stato

Le credenziali OAuth sono specifiche per host e target; consultare la guida del target prima di configurarle. Gli stati aperti sono registrati in [Problemi trasversali](problemi-trasversali.md) e nelle guide problemi di Android, Windows, macOS e iOS.

### Configurazione OAuth Desktop su macOS

`scripts/configure/google-drive/configure-google-drive-macos.py` è la conversione Python del configuratore Bash Desktop macOS. Salva Client ID e Client Secret in `~/Library/Application Support/com.Dave2K.Ciao-GUI/`, acquisisce il secret senza eco, conserva i valori esistenti con Invio e applica permessi directory `700` e file `600`. Non contatta Google e non modifica portachiavi o refresh token. La suite dedicata contiene 14 test predisposti, non eseguiti; verifica runtime e permessi su macOS **DA TESTARE**. Il configuratore Bash macOS resta il riferimento operativo fino alla verifica della conversione Python.

### Configurazione OAuth iOS su macOS

`scripts/configure/google-drive/configure-google-drive-ios-macos.py` è la conversione Python del configuratore Bash e salva il solo Client ID del client OAuth iOS in `~/Library/Application Support/com.Dave2K.Ciao-GUI/google-drive-ios-client-id`, senza Client Secret. Mantiene il valore esistente con Invio, verifica il suffisso `.apps.googleusercontent.com` e applica permessi directory `700` e file `600`. La suite dedicata contiene 14 test predisposti, non eseguiti; verifica runtime, permessi e parità **DA TESTARE su macOS**. Il Bash ripristinato dalla versione integra della cronologia Git resta il riferimento operativo.

### Configurazione OAuth Desktop su Windows

`scripts/configure/google-drive/configure-google-drive-windows.py` è la conversione Python del configuratore PowerShell Native Windows. Salva Client ID e Client Secret sotto `%APPDATA%/Dave2K/Ciao-GUI/config/`, non mostra il secret, conserva i valori esistenti quando si preme Invio e applica ACL esplicite non ereditate per utente corrente, SYSTEM e Administrators. Non contatta Google né modifica il portachiavi o il refresh token. La suite isolata `scripts/configure/google-drive/tests/test_configure_google_drive_windows.py` ha restituito **14/14 PASS nel container Linux dell'assistente**; i comandi Windows `whoami.exe` e `icacls.exe` sono stati simulati. Verifica delle ACL NTFS reali e confronto con PowerShell **DA TESTARE su Windows**; PowerShell resta il riferimento operativo.

### Configurazione OAuth Web su Windows

`scripts/configure/google-drive/configure-google-drive-web-windows.py` è la conversione Python del configuratore PowerShell Web Windows. Salva le credenziali sotto `%APPDATA%/Dave2K/Ciao-GUI/config/`, verifica il suffisso `.apps.googleusercontent.com` del Client ID, acquisisce il Client Secret senza eco, conserva i valori esistenti con Invio e applica ACL esplicite non ereditate alla directory e ai file per utente corrente, SYSTEM e Administrators. Non contatta Google. La suite dedicata contiene 13 test predisposti, non eseguiti; SID e ACL NTFS reali **DA TESTARE su Windows**. Il PowerShell originale è stato ripristinato da una versione integra della cronologia Git e resta il riferimento operativo.

### Configurazione OAuth Desktop su Linux

Lo script `scripts/configure/google-drive/configure-google-drive-linux.py` è l'unica implementazione Linux operativa; il precedente configuratore Bash è stato rimosso. salva le credenziali localmente senza contattare Google, non mostra il Client Secret, applica permessi `700` alla directory e `600` ai file e rispetta `XDG_CONFIG_HOME` quando assoluto. Su Kubuntu 26.10 (2026-12-24), `py_compile` PASS e suite isolata `scripts/configure/google-drive/tests/test_configure_google_drive_linux.py` **10/10 PASS**. Verifiche runtime Python PASS: salvataggio, mantenimento con input vuoto, rifiuto di secret non valido senza sovrascrittura, permessi `700`/`600` e assenza di temporanei. CLI Python interattiva PASS tramite PTY: terminazione corretta, credenziali fittizie salvate, permessi verificati e Client Secret non visibile nell'output. Il confronto runtime Python/Bash tramite PTY è stato eseguito quando entrambe le implementazioni erano presenti e ha dato esito PASS negli scenari indicati; il risultato è storico e non implica che Bash sia ancora disponibile. Le prove hanno usato HOME/XDG temporanei e credenziali fittizie; nessun account/servizio Google o credenziale reale è stato coinvolto. OAuth reale e flusso di esportazione dall'app **DA TESTARE**. La versione Python è l'unico percorso operativo Linux.

### Configurazione OAuth Web su Linux

`scripts/configure/google-drive/configure-google-drive-web-linux.py` è la conversione Python del configuratore Bash Linux. Salva Client ID e Client Secret Web nella directory privata `ciao-gui` sotto `XDG_CONFIG_HOME` assoluto oppure `~/.config`; acquisisce il secret senza eco e applica permessi directory `700` e file `600`. Non contatta Google e non avvia il backend. La suite `scripts/configure/google-drive/tests/test_configure_google_drive_web_linux.py` ha restituito **8/8 PASS su Kubuntu 26.10 (2026-12-24)**, dopo la correzione del percorso dello script nel test. `py_compile` PASS. Runtime CLI Python e Bash tramite PTY PASS negli scenari verificati: configurazione con credenziali fittizie, Client Secret non visibile, directory `700`, file `600`, mantenimento dei valori esistenti con Invio e rifiuto di Client ID non valido senza sovrascrittura. **Confronto funzionale Python/Bash PASS negli scenari verificati su Kubuntu quando entrambe le implementazioni erano presenti**; è un'evidenza storica. Le prove hanno usato HOME/XDG temporanei; directory eliminate al termine. Nessun account o servizio Google contattato. Il configuratore Linux è oggi esclusivamente Python. OAuth reale, avvio backend e flusso di esportazione dall'app **DA TESTARE**.

## Riferimenti

- [Google OAuth 2.0 desktop apps](https://developers.google.com/identity/protocols/oauth2/native-app)
- [Google Drive API scopes](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [Search files and appProperties](https://developers.google.com/workspace/drive/api/guides/search-files)

**Cronologia introdotta:** 2026-12-21 17:29 (Europe/Rome).