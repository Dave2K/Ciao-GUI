# Prima integrazione Google Drive

**Stato:** prima implementazione Native/Linux; autenticazione e trasferimenti devono essere collaudati su Kubuntu.  
**Ambito:** un unico archivio To Do JSON nella root di Google Drive. Il Cloud Browser è una fase successiva e non fa parte di questa prova.

## Obiettivo

La prova verifica separatamente autenticazione Google, trasferimento HTTPS, individuazione stabile del file remoto e validazione dell'archivio. Non introduce sincronizzazione automatica, merge, cronologia, cartelle o navigazione del Drive.

Il file creato dall'applicazione si chiama **Ciao-GUI-ToDo.json** e rimane nella root del Drive. Ciao-GUI lo riconosce tramite una proprietà privata `appProperties`, oltre al percorso nella root, così le esportazioni successive aggiornano il file già creato invece di cercare il backup soltanto per nome.

Il nome è riservato al backup creato da Ciao-GUI. Un file creato manualmente con lo stesso nome non diventa automaticamente il backup gestito dall'app.

## 1. Configurazione Google Cloud

La configurazione va eseguita nel proprio progetto Google Cloud:

1. Crea o seleziona un progetto Google Cloud.
2. Nella API Library abilita **Google Drive API**.
3. Configura la schermata di consenso OAuth. Per una prova personale con un account Gmail, usa il tipo di pubblico **External** e lo stato **Testing**.
4. Nella sezione Audience / Test users aggiungi l'account Google con cui effettuerai il test.
5. In Data Access richiedi soltanto lo scope `https://www.googleapis.com/auth/drive.file`.
6. In Clients crea un client OAuth di tipo **Desktop app**.
7. Copia il **Client ID** generato. Il client secret dei programmi desktop non può essere mantenuto segreto e non viene usato da questa implementazione.

Riferimenti ufficiali:
- [OAuth 2.0 per applicazioni desktop](https://developers.google.com/identity/protocols/oauth2/native-app)
- [Scope OAuth specifici di Google Drive](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [Ricerca dei file Drive e appProperties](https://developers.google.com/workspace/drive/api/guides/search-files)

## 2. Configurazione locale su Kubuntu

Il Client ID non è una password, ma resta una configurazione locale e non deve essere inserito nel repository. Crea il file letto dall'app:

~~~bash
mkdir -p ~/.config/ciao-gui
printf '%s\n' 'INSERISCI_QUI_IL_CLIENT_ID.apps.googleusercontent.com' > ~/.config/ciao-gui/google-drive-client-id
chmod 600 ~/.config/ciao-gui/google-drive-client-id
~~~

È possibile usare `CIAO_GUI_GOOGLE_CLIENT_ID` come variabile d'ambiente al posto del file. Non inserire mai refresh token, access token o password nel file di configurazione.

Il refresh token viene conservato nel portachiavi Secret Service del desktop. Non è previsto un fallback in chiaro su file: se il portachiavi non è disponibile o non è sbloccato, l'operazione termina con un errore esplicito.

## 3. Primo utilizzo

1. Avvia Ciao-GUI Native su Kubuntu.
2. Apri To Do.
3. Usa il pulsante cloud con freccia verso l'alto (**Esporta su Google Drive**).
4. Il browser di sistema si apre sulla schermata di consenso Google. Accedi con il test user configurato e concedi l'accesso richiesto.
5. Al termine torna a Ciao-GUI: l'archivio viene caricato nella root di Drive come `Ciao-GUI-ToDo.json`.

La prima esportazione è il modo previsto per creare il backup remoto. L'importazione da Drive, prima che il file esista, restituisce un messaggio di file non presente.

## 4. Comportamento e protezioni

- Le esportazioni successive aggiornano il file associato all'app e alla proprietà privata `ciaoGuiBackup=todo-v1`.
- Se la ricerca trova più file contrassegnati nella root, l'operazione si interrompe senza modificare alcun file.
- L'importazione richiede conferma perché sostituisce l'archivio locale.
- Il JSON scaricato viene validato da `TodoArchive` prima di essere salvato localmente.
- Il file locale viene salvato con la procedura atomica già usata da To Do; lo stato in memoria viene sostituito soltanto dopo il salvataggio riuscito.
- Un errore di rete, OAuth, download, validazione o scrittura locale non sostituisce l'archivio in memoria.
- Le operazioni di rete vengono eseguite su un thread di lavoro e non bloccano il ciclo eventi Slint.
- Non c'è sincronizzazione automatica: l'utente decide quando esportare o importare.
- La prima implementazione espone i pulsanti cloud soltanto su Linux desktop. Gli altri target e la UI Web restano invariati.

## 5. Nota sullo stato OAuth Testing

Per un'app OAuth External lasciata in stato **Testing**, Google applica una scadenza di sette giorni ai refresh token che richiedono scope diversi dai soli scope di identità di base. È quindi possibile che la riconnessione diventi necessaria dopo sette giorni durante la prova.

Questo limite appartiene alla modalità di pubblicazione OAuth di Google, non al trasferimento Drive. Prima di considerare stabile un'autorizzazione persistente nel lungo periodo, occorre configurare e completare gli eventuali passaggi di verifica richiesti da Google per il passaggio a **In production**.

Riferimento ufficiale: [Scadenza dei refresh token e limiti di OAuth](https://developers.google.com/identity/protocols/oauth2#expiration).

## 6. Collaudo previsto

Eseguire le verifiche in quest'ordine:

1. Esportazione iniziale: compare un solo `Ciao-GUI-ToDo.json` nella root.
2. Modifica locale ed esportazione successiva: il contenuto remoto cambia e non viene creato un secondo backup.
3. Importazione: il contenuto remoto sostituisce il locale soltanto dopo conferma e validazione.
4. Interruzione della rete durante l'operazione: il contenuto locale deve restare invariato.
5. Revoca dell'accesso Google: l'errore deve essere mostrato senza perdita dei dati locali; una nuova operazione deve consentire la riconnessione.
6. File remoto non valido: l'importazione deve essere rifiutata e l'archivio locale deve restare intatto.

Solo dopo il superamento di queste prove si passerà al Cloud Browser e alla separazione di un'interfaccia comune per più provider.
