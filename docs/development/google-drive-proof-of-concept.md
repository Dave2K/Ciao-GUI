# Prima integrazione Google Drive

**Stato:** integrazione Native presente su Linux, Windows e macOS; il collaudo funzionale Windows Desktop è stato confermato il 18 dicembre 2026, ma la verifica ACL del relativo helper di configurazione non è conclusa. Il supporto iOS è stato integrato in `main` tramite [PR #10](https://github.com/Dave2K/Ciao-GUI/pull/10); il flusso OAuth e i trasferimenti end-to-end su iPhone restano da verificare. Su macOS, durante Import/Export Cloud, sia Debug sia Release mostrano una richiesta della password dell'utente; l'anomalia è aperta.  
**Ambito:** un unico archivio To Do JSON nella root di Google Drive. Il Cloud Browser è una fase successiva e non fa parte di questa prova.

## Obiettivo

La prova verifica separatamente autenticazione Google, trasferimento HTTPS, individuazione stabile del file remoto e validazione dell'archivio. Non introduce sincronizzazione automatica, merge, cronologia, cartelle o navigazione del Drive.

Il file creato dall'applicazione si chiama **Ciao-GUI-ToDo.json** e rimane nella root del Drive. Ciao-GUI lo riconosce tramite una proprietà privata `appProperties`, oltre al percorso nella root, così le esportazioni successive aggiornano il file già creato invece di cercare il backup soltanto per nome.

Il nome è riservato al backup creato da Ciao-GUI. Un file creato manualmente con lo stesso nome non diventa automaticamente il backup gestito dall'app.

## 1. Configurazione Google Cloud

La configurazione va eseguita nel proprio progetto Google Cloud:

1. Crea un nuovo progetto Google Cloud dedicato a Ciao-GUI.
2. Nella API Library abilita **Google Drive API**.
3. In **Google Auth Platform**, configura l'app in modalità **Personal** se la userai esclusivamente con il tuo account Google. È la scelta consigliata per questa prova: non richiede verifica OAuth e non ha la scadenza dei sette giorni prevista per i refresh token delle app External in Testing.
4. In Data Access richiedi soltanto lo scope `https://www.googleapis.com/auth/drive.file`.
5. Per Linux, Windows e macOS crea un client OAuth di tipo **Desktop app** (Google Auth Platform > Clients > Create client).
6. Copia sia il **Client ID** sia il **Client Secret** generati.
7. Per iOS crea, nello stesso progetto Google Cloud, un secondo client OAuth di tipo **iOS** e associa il bundle identifier **com.dave2k.ciaogui**. Il client iOS non usa un Client Secret; conserva soltanto il relativo Client ID.

Per le app desktop Google considera il client un client pubblico: il secret non può essere mantenuto riservato e la protezione del flusso si basa su PKCE. Questa implementazione invia comunque il client secret all'endpoint token, perché il servizio OAuth può rifiutare lo scambio del codice quando il parametro manca.

**Attenzione:** la modalità Personal consente l'autorizzazione soltanto all'account Google che ha creato l'app. Se in futuro Ciao-GUI dovrà essere usato da altri account, scegli invece **External** e aggiungi gli account di prova in Audience > Test users. Un progetto già configurato come External non può essere convertito in Personal: in quel caso crea un progetto separato.

Riferimenti ufficiali:
- [Guida introduttiva a Google Auth Platform e modalità Personal](https://support.google.com/cloud/answer/15544987)
- [Gestione del pubblico e stato di pubblicazione](https://support.google.com/cloud/answer/15549945)
- [OAuth 2.0 per applicazioni desktop](https://developers.google.com/identity/protocols/oauth2/native-app)
- [Scope OAuth specifici di Google Drive](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [Ricerca dei file Drive e appProperties](https://developers.google.com/workspace/drive/api/guides/search-files)

## 2. Configurazione locale su Linux, Windows e macOS

Le credenziali OAuth Desktop sono configurazioni locali e non devono essere inserite nel repository. Ciao-GUI legge i file dalla directory restituita da `ProjectDirs::from("com", "Dave2K", "Ciao-GUI")`:

| Sistema | Directory di configurazione |
|---|---|
| Linux | `$XDG_CONFIG_HOME/ciao-gui/`; se `XDG_CONFIG_HOME` non è impostata o non è assoluta, `~/.config/ciao-gui/` |
| macOS | `~/Library/Application Support/com.Dave2K.Ciao-GUI/` |
| Windows | `%APPDATA%\Dave2K\Ciao-GUI\config\` |

Su tutti i sistemi desktop i nomi dei file sono `google-drive-client-id` e `google-drive-client-secret`.

### Script per inserire o sostituire le credenziali

Gli helper sono strumenti manuali: non vengono richiamati dagli script di build o di avvio, non contattano Google e non accedono al portachiavi.

| Script | Sistema | Stato | Comportamento |
|---|---|---|---|
| `scripts/configure/google-drive/configure-google-drive-linux.sh` | Linux | **Test sintassi e smoke test isolato; da collaudare su Kubuntu** | Chiede Client ID e Client Secret; input del secret nascosto; permessi cartella 700 e file 600. |
| `scripts/configure/google-drive/configure-google-drive-macos.sh` | macOS | **Testato su macOS** | Chiede Client ID e Client Secret; input del secret nascosto; permessi cartella 700 e file 600. |
| `scripts/configure/google-drive/configure-google-drive-windows.ps1` | Windows PowerShell 5.1+ | **Helper eseguito; verifica ACL non conclusa** | Durante il setup è stato osservato un errore `Set-Acl` relativo a `SeSecurityPrivilege`; l'app Native Windows è stata collaudata separatamente. La voce ACL resta aperta in [Problemi noti](../operations/known-issues.md). |
| `scripts/configure/google-drive/configure-google-drive-ios-macos.sh` | macOS | **Eseguito con successo su macOS** | Chiede soltanto il Client ID iOS e scrive `google-drive-ios-client-id`; non richiede né salva un Client Secret. |
| `scripts/configure/google-drive/configure-google-drive-web-linux.sh` | Linux (Kubuntu) | **Aggiunto; compilazione e prova funzionale pendenti** | Chiede Client ID e Client Secret Web (input del secret nascosto) e salva entrambi localmente per il backend; non inserisce credenziali nel frontend. |
| `scripts/configure/google-drive/configure-google-drive-web-windows.ps1` | Windows PowerShell 5.1+ | **Eseguito con successo su Windows (18 dicembre 2026)** | Chiede Client ID e Client Secret Web (input del secret nascosto), crea i file OAuth Web distinti da quelli Desktop e applica ACL ristrette. Il backend viene avviato separatamente da `scripts/run/webOS-run.ps1`. |

### Client OAuth Web per il backend locale su Kubuntu e Windows

Il client Web usa Google Identity Services con il **Code Model in modalità popup**. Il browser riceve un codice temporaneo e lo inoltra al backend locale; il backend scambia il codice con Google, conserva il refresh token nel portachiavi nativo del sistema (Secret Service su Linux e Windows Credential Manager su Windows) e chiama le API Drive. Il Client Secret e i token non vengono mai inviati al browser né incorporati nel WebAssembly.

Per il client OAuth di tipo **Applicazione web** configurare in Google Cloud:

| Campo | Valore |
|---|---|
| Origini JavaScript autorizzate | `http://127.0.0.1:8080` |
| URI di reindirizzamento autorizzati | `http://127.0.0.1:8080` |

Nel flusso popup Google usa come `redirect_uri` l'origine della pagina chiamante, quindi in questo caso è lo stesso indirizzo. L'URI va registrato anche tra quelli autorizzati perché il codice viene scambiato dal backend. Se era stato lasciato vuoto durante la creazione del client, aggiungere ora questo URI. Non aggiungere `/oauth2callback` o altri percorsi: non sono usati da questo flusso.

Da Kubuntu, dalla root del repository, eseguire:

```bash
clear
bash scripts/configure/google-drive/configure-google-drive-web-linux.sh
```

Lo script chiede il Client ID Web (premere Invio per mantenere quello già salvato) e il Client Secret Web, richiesto senza mostrarlo nel terminale. Entrambi vengono salvati nella directory privata restituita da `ProjectDirs`, normalmente `~/.config/ciao-gui/`:
- `google-drive-web-client-id`
- `google-drive-web-client-secret`

La directory ha permessi 700 e i due file 600. Il Client Secret deve essere copiato dalla sezione credenziali del client Web in Google Cloud; non inviarlo in chat e non inserirlo nel repository.

Avviando `bash scripts/run/run-webOS.sh` su Kubuntu, lo script compila e avvia il backend Rust su `127.0.0.1:8081` e poi Trunk su `127.0.0.1:8080`.

**Limite macOS:** `scripts/run/run-webOS.sh` su macOS avvia il frontend Trunk ma non compila né avvia `ciao-gui-web-server`. Le operazioni Google Drive Web, che richiedono il backend locale su `127.0.0.1:8081`, non sono quindi disponibili con il solo script macOS. Il backend viene avviato dagli script Web su Kubuntu/Linux e Windows. Questo limite è riportato anche in [Problemi noti](../operations/known-issues.md).

Su Windows, dalla root del repository, usare PowerShell:

```powershell
Clear-Host
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run\webOS-run.ps1
```

Per avviare il frontend in Debug:

```powershell
Clear-Host
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\run\webOS-run.ps1 -Profile Debug
```

Lo script Windows compila `ciao-gui-web-server` nel target Cargo Windows, avvia il backend su `127.0.0.1:8081`, ne verifica l'endpoint `/api/health` e poi avvia Trunk su `127.0.0.1:8080`. Se trova un backend già attivo e sano sulla porta 8081 lo riutilizza; alla chiusura di Trunk arresta soltanto il processo backend avviato da quella stessa esecuzione dello script. I log sono salvati in `build/windows/web/logs/google-drive-server.stdout.log` e `google-drive-server.stderr.log`.

Il backend accetta richieste browser soltanto dall'origine locale prevista, verifica l'intestazione anti-CSRF richiesta dal popup OAuth, scambia il codice con Google e conserva il refresh token nel portachiavi del sistema. Il frontend riceve solo il Client ID pubblico e gli esiti delle operazioni.

Le configurazioni Trunk Debug e Release inviano `Cross-Origin-Opener-Policy: same-origin-allow-popups`, necessario per la comunicazione con il popup OAuth Google.

**Ambito attuale:** backend automatico e script di avvio sono predisposti per Kubuntu/Linux e Windows. L'avvio Web su macOS non avvia ancora questo backend. La futura pubblicazione statica su GitHub Pages richiederà un backend remoto dedicato; non si potrà pubblicare il Client Secret nella pagina statica.

### Preparazione delle credenziali Web su Windows

Dalla root del repository, in PowerShell, eseguire:

```powershell
Clear-Host
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\configure\google-drive\configure-google-drive-web-windows.ps1
```

Lo script chiede il Client ID e il Client Secret del client OAuth di tipo **Applicazione web**. Il Client Secret viene richiesto con input nascosto; premere Invio su un campo già configurato mantiene il valore esistente. I file vengono creati nella cartella di configurazione Windows:

```text
%APPDATA%\Dave2K\Ciao-GUI\config\google-drive-web-client-id
%APPDATA%\Dave2K\Ciao-GUI\config\google-drive-web-client-secret
```

I due file Web hanno nomi distinti da `google-drive-client-id` e `google-drive-client-secret`, usati dall'integrazione Native Desktop. Lo script restringe le ACL della cartella e dei file all'utente corrente, a SYSTEM e agli amministratori locali. Non contatta Google, non mostra il Client Secret, non modifica il portachiavi e non aggiunge credenziali al repository.

L'helper prepara soltanto i file locali e non contatta Google. Per avviare il servizio, `scripts/run/webOS-run.ps1` compila il backend Rust per Windows, ne verifica la disponibilità e avvia il frontend Trunk. Il backend legge i due file da questa stessa directory e conserva il refresh token nel Windows Credential Manager; non invia Client Secret o refresh token al browser. Se il backend non si avvia, controllare i due log in `build/windows/web/logs/`.

Per i tre helper Desktop:
- Inserire un nuovo valore sostituisce quello esistente; premere Invio senza digitare nulla mantiene il valore già salvato.
- Client ID e Client Secret sono controllati soltanto per presenza e assenza di spazi/a-capo. **Non vengono verificati con Google**: è intenzionale, così si possono inserire credenziali deliberatamente errate e collaudare la gestione degli errori OAuth.
- Il Client Secret viene richiesto senza mostrarlo nel terminale.
- Gli script scrivono soltanto i file locali delle credenziali. Non modificano refresh token, access token o autorizzazioni nel portachiavi.
- Gli helper macOS e Linux applicano permessi 700 alla directory e 600 ai file. Lo script Windows applica ACL ristrette all'utente corrente, a SYSTEM e agli amministratori locali.

Dalla root del repository, eseguire l'helper corrispondente al sistema.

Linux (Kubuntu):

```bash
clear
bash scripts/configure/google-drive/configure-google-drive-linux.sh
```

macOS:

```bash
clear
bash scripts/configure/google-drive/configure-google-drive-macos.sh
```

Windows PowerShell:

```powershell
Clear-Host
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\configure\google-drive\configure-google-drive-windows.ps1
```

Lo script Windows è un'implementazione da collaudare: verificare percorso effettivo, creazione/sostituzione dei due file, ACL, input nascosto del secret e compatibilità PowerShell 5.1 prima di dichiararlo testato su Windows.

### Test con credenziali intenzionalmente errate

Per verificare la gestione degli errori OAuth, eseguire l'helper Desktop e inserire un Client ID e/o un Client Secret errati ma senza spazi. I valori vengono salvati localmente senza un controllo remoto; poi avviare Ciao-GUI e scegliere un'operazione Google Drive.

Il portachiavi è indipendente dai file di configurazione. Se è già presente un refresh token, l'app proverà a usarlo con il Client ID e il Client Secret appena configurati: il test può quindi fallire durante il rinnovo del token senza aprire il browser. L'helper non cancella il refresh token e non revoca l'accesso Google. Per ripristinare il funzionamento, rieseguire lo stesso helper e reinserire il Client ID e il Client Secret corretti.

È possibile usare `CIAO_GUI_GOOGLE_CLIENT_ID` e `CIAO_GUI_GOOGLE_CLIENT_SECRET` come variabili d'ambiente al posto dei file. Non inserire mai refresh token, access token o password nel file di configurazione. Il Client Secret Desktop non è un segreto confidenziale: non protegge l'app da sola e non sostituisce PKCE.

Il refresh token viene conservato nel portachiavi nativo del sistema: Secret Service su Linux, Windows Credential Manager su Windows e Portachiavi (Keychain Services) su macOS e iOS. Non è previsto un fallback in chiaro su file: se il portachiavi non è disponibile, l'operazione termina con un errore esplicito.

### Client OAuth iOS e configurazione del Mac di build

Per iOS, il Client ID deve appartenere al client OAuth di tipo **iOS** creato nello stesso progetto Google Cloud e associato al bundle identifier `com.dave2k.ciaogui`. Non usare il Client ID Desktop e non creare o inserire un Client Secret iOS.

Sul Mac usato per compilare l'app, dalla root del repository eseguire:

```bash
clear
bash scripts/configure/google-drive/configure-google-drive-ios-macos.sh
```

Lo script chiede il solo Client ID iOS e crea o aggiorna:

```text
~/Library/Application Support/com.Dave2K.Ciao-GUI/google-drive-ios-client-id
```

Se il file contiene già un Client ID, premere Invio al prompt per mantenerlo. Lo script verifica il suffisso Google, scrive il file tramite sostituzione atomica e applica permessi 700 alla cartella di configurazione e 600 al file. Non modifica il repository e non stampa né richiede un Client Secret.

Questa è soltanto una configurazione locale di **build**: il Mac non viene collegato all'account Google e non conserva il refresh token iOS. Durante la fase Cargo richiamata da Xcode, `sources/apps/native/ios/build_for_ios_with_cargo.bash` legge il file ed esporta `CIAO_GUI_GOOGLE_IOS_CLIENT_ID`; il build script Rust lo incorpora nell'eseguibile iOS. Il Client ID Desktop e il relativo Client Secret continuano a essere usati invariati dalle build desktop.

Dopo la configurazione, avviare la procedura iOS con `bash scripts/run/run-iOS.sh`. L'app installata sull'iPhone avvia l'autenticazione tramite `ASWebAuthenticationSession`; il refresh token viene conservato nel Keychain dell'iPhone, non sul Mac.

## 3. Primo utilizzo

1. Avvia Ciao-GUI Native su Linux, Windows, macOS oppure iOS.
2. Apri To Do.
3. Usa il pulsante cloud con freccia verso l'alto (**Esporta su Google Drive**).
4. Prima di avviare l'autenticazione, Ciao-GUI mostra un message box che spiega come proseguire. Conferma con **Apri browser**.
5. Su Linux, Windows e macOS il browser predefinito del sistema si apre sulla schermata di consenso Google. Su iOS si apre la sessione di autenticazione protetta di sistema. Accedi con l'account autorizzato e concedi l'accesso richiesto.
6. Dopo il consenso, il risultato torna automaticamente a Ciao-GUI; attendi il messaggio di esito. L'archivio viene caricato nella root di Drive come `Ciao-GUI-ToDo.json`.

La prima esportazione è il modo previsto per creare il backup remoto. L'importazione da Drive, prima che il file esista, restituisce un messaggio di file non presente.

## 4. Comportamento e protezioni

- Le esportazioni successive aggiornano il file associato all'app e alla proprietà privata `ciaoGuiBackup=todo-v1`.
- Se la ricerca trova più file contrassegnati nella root, l'operazione si interrompe senza modificare alcun file.
- L'importazione richiede conferma perché sostituisce l'archivio locale.
- Il JSON scaricato viene validato da `TodoArchive` prima di essere salvato localmente.
- Il file locale viene salvato con la procedura atomica già usata da To Do; lo stato in memoria viene sostituito soltanto dopo il salvataggio riuscito.
- Un errore di rete, OAuth, download, validazione o scrittura locale non sostituisce l'archivio in memoria.
- Le operazioni di rete vengono eseguite su un thread di lavoro e non bloccano il ciclo eventi Slint.
- Durante **esportazione** e **importazione** viene mostrata una finestra modale di attesa non interrompibile, con l'immagine statica degli ingranaggi (senza animazione) e testo esplicito: **Esportazione in corso** oppure **Importazione in corso**.
- La finestra di attesa viene aperta prima dell'avvio del lavoro in background e rimane visibile fino alla ricezione dell'esito. Al termine viene chiusa e viene mostrato il normale messaggio di completamento o di errore.
- Durante il trasferimento non è possibile chiudere la finestra di attesa con Esc. In questa versione Ciao-GUI non offre un comando **Annulla**: l'operazione prosegue fino al completamento o alla segnalazione di errore.
- La UI resta reattiva perché il trasferimento viene eseguito fuori dal ciclo eventi; la finestra modale comunica chiaramente che l'app sta lavorando.
- Non c'è sincronizzazione automatica: l'utente decide quando esportare o importare.
- I pulsanti cloud Native riutilizzano la stessa logica di trasferimento JSON su Linux, Windows, macOS, iOS e Android.
- Desktop usa OAuth con browser di sistema e callback loopback; iOS usa `ASWebAuthenticationSession`, PKCE e Keychain.
- Android usa Google Play Services `AuthorizationClient` per richiedere lo scope `drive.file`. L'SDK restituisce access token temporanei e, alle operazioni successive, tenta il recupero silenzioso o richiede nuovamente il consenso.
- Il client OAuth Android è associato in Google Cloud al package `com.dave2k.ciaogui` e all'impronta SHA-1 del certificato. L'app non legge né incorpora Client ID o Client Secret Android e non conserva un refresh token Android.
- La UI Web espone i comandi Collega Drive, Importa da Drive ed Esporta su Drive. Su Kubuntu e Windows il client usa Google Identity Services Code Model in popup e un backend locale su loopback; Client Secret e refresh token restano sul backend e nel portachiavi nativo del sistema.

## 5. Nota sulle modalità OAuth

La modalità **Personal** è adatta a un'installazione privata legata all'account che ha creato l'app: non richiede verifica OAuth e non è soggetta alla scadenza di sette giorni dei token di prova.

Con un'app **External** lasciata in stato **Testing**, invece, Google fa scadere dopo sette giorni le autorizzazioni e i refresh token degli utenti di prova, salvo il caso in cui siano richiesti soltanto gli scope base di identità. Per distribuire l'app ad altri account si dovrà valutare il passaggio a **In production** e gli eventuali requisiti di verifica applicabili agli scope richiesti.

Riferimenti ufficiali:
- [Google Auth Platform: modalità Personal](https://support.google.com/cloud/answer/15544987)
- [Google Auth Platform: stato Testing e scadenza](https://support.google.com/cloud/answer/15549945)
- [Scadenza dei refresh token e limiti di OAuth](https://developers.google.com/identity/protocols/oauth2#expiration).

## 6. Collaudo previsto

La lista seguente raccoglie le verifiche funzionali e di robustezza ancora da completare o da registrare con un esito riproducibile. Windows Desktop e Web sono stati confermati con esito positivo il 18 dicembre 2026. Restano comunque distinte le prove di resilienza e gli scenari limite elencati sotto.

1. Esportazione iniziale: compare un solo `Ciao-GUI-ToDo.json` nella root.
2. Modifica locale ed esportazione successiva: il contenuto remoto cambia e non viene creato un secondo backup.
3. Importazione: il contenuto remoto sostituisce il locale soltanto dopo conferma e validazione.
4. Durante importazione ed esportazione verificare che la finestra modale compaia subito, mostri l'ingranaggio statico, resti visibile per tutta l'operazione e venga chiusa prima del messaggio finale.
5. Interruzione della rete durante l'operazione: il contenuto locale deve restare invariato.
6. Revoca dell'accesso Google: l'errore deve essere mostrato senza perdita dei dati locali; una nuova operazione deve consentire la riconnessione.
7. File remoto non valido: l'importazione deve essere rifiutata e l'archivio locale deve restare intatto.
8. Su macOS: l'avvio dell'app Native in **Debug** è stato confermato. Durante Import/Export Cloud, sia in **Debug** sia in **Release**, macOS mostra una richiesta della password dell'utente; la password è stata inserita a ogni richiesta e l'operazione è proseguita. Restano da verificare e registrare separatamente il flusso completo browser/callback OAuth e la persistenza/lettura del refresh token nel Portachiavi; il prompt in entrambi i profili è descritto nella sezione 7 e in [Problemi noti](../operations/known-issues.md).
9. **Windows Desktop: OK (18 dicembre 2026).** Collaudo dell'app Native Windows confermato con esito positivo.
10. **Windows Web: OK (18 dicembre 2026).** Collaudo dell'esecuzione Web su Windows confermato con esito positivo. Anche l'helper delle credenziali OAuth Web è stato eseguito con successo e il backend viene avviato da `scripts/run/webOS-run.ps1`. Le verifiche di resilienza e degli scenari limite restano quelle elencate nei punti 1–7.
11. Su iOS: verificare il primo consenso tramite `ASWebAuthenticationSession`, il ritorno del callback con verifica di `state`, lo scambio PKCE, la persistenza del refresh token nel Keychain e i successivi trasferimenti senza nuovo consenso.
12. Su Web/Kubuntu: verificare l'avvio automatico del backend locale, il caricamento del Client ID, il consenso tramite popup GIS, lo scambio del codice nel backend e la persistenza del refresh token nel portachiavi Linux.
13. Su Web/Kubuntu e Windows: verificare prima esportazione, aggiornamento dello stesso backup, importazione con conferma e validazione prima della sostituzione di IndexedDB; verificare anche credenziali mancanti, revoca, indisponibilità del backend e arresto del processo backend all'uscita da Trunk.

Solo dopo il superamento di queste prove si passerà al Cloud Browser e alla separazione di un'interfaccia comune per più provider.

## 7. Collaudo macOS — stato Debug e Release

L'integrazione Native Google Drive è presente anche su macOS. Le osservazioni raccolte durante il collaudo sono:

| Profilo | Risultato osservato |
|---|---|
| **Debug** | Durante Import/Export Cloud macOS mostra una finestra di sistema che richiede la password dell'utente. La password è stata inserita e l'operazione è proseguita. |
| **Release** | Durante Import/Export Cloud macOS mostra una finestra di sistema che richiede la password dell'utente. La password è stata inserita e l'operazione è proseguita. |

La richiesta è quindi presente in entrambi i profili. Non è stato identificato con certezza il componente che la genera. Il progetto usa il Portachiavi macOS per conservare il refresh token, quindi Keychain Services è un possibile punto da verificare, non una causa dimostrata.

Queste osservazioni documentano l'integrazione e il comportamento rilevato, ma non costituiscono da sole una certificazione dell'intero flusso OAuth end-to-end. Restano da registrare con un esito esplicito l'apertura del browser, il callback locale, il salvataggio/recupero del refresh token e la correttezza dei dati dopo esportazione e importazione.

**Azione aperta:** confrontare Debug e Release per identificare l'origine della richiesta di password, mantenendo attiva la protezione nativa di macOS. Non eliminare il prompt né introdurre un fallback in chiaro prima di averne compreso la causa. Il problema è tracciato anche in [Problemi noti](../operations/known-issues.md).

