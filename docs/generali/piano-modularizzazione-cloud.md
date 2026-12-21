# Piano di modularizzazione dei provider Google Drive

> Stato: proposta tecnica elaborata a seguito di un rilievo architetturale classificato **DA SISTEMARE**. Non costituisce una decisione che il refactoring debba essere completato nel branch `feature/project-workspace-structure`. **Refactoring modulare non iniziato; prima tranche di baseline verificata il 20 dicembre 2026, copertura aggiuntiva ancora da valutare/completare.**
>
> Branch di riferimento: \`feature/project-workspace-structure\`.

## Finalità della proposta

Descrivere una possibile soluzione al rilievo di concentrazione delle responsabilità nei provider Google Drive Native e Web, rendendo espliciti i confini tra protocollo Drive, autenticazione, credenziali, adattatori di piattaforma e trasporto HTTP. La proposta resta subordinata a una decisione esplicita sull'avvio dell'intervento e sul suo perimetro.

Il refactoring deve essere strutturale: nessuna modifica intenzionale al comportamento, ai contratti HTTP, ai dati persistiti o al flusso OAuth. Non introdurre un crate condiviso tra Native e Web in questa fase: i due ambienti hanno modelli di autorizzazione, credenziali e lifecycle diversi. Prima isolare e testare i componenti all'interno dei rispettivi crate; valutare un'estrazione comune solo se emerge una porzione realmente identica e indipendente dalla piattaforma.

## 1. Provider Native

Sorgente attuale: \`sources/apps/native/src/cloud/mod.rs\` (circa 963 righe).

### Struttura proposta

\`\`\`text
sources/apps/native/src/cloud/
├── mod.rs                 # Facciata pubblica interna: upload/download/status
├── client.rs              # Costruzione reqwest::blocking::Client e TLS Android
├── gdrive.rs               # Google Drive REST: ricerca, download, upload, create/update
├── credentials.rs         # Configurazione Client ID/Secret e storage refresh token
└── oauth/
    ├── mod.rs              # Selezione provider per target, refresh e gestione access token
    ├── desktop.rs          # OAuth PKCE, callback loopback, apertura browser
    └── ios.rs              # ASWebAuthenticationSession, callback URL e scambio PKCE
\`\`\`

Android resta integrato attraverso l'adattatore già presente in \`crate::android\`: \`request_google_drive_access_token\` e invalidazione della cache dopo HTTP 401. Non creare un secondo storage di refresh token Android.

### Responsabilità e dipendenze

- \`mod.rs\`: mantiene le funzioni consumate dai chiamanti esistenti (\`upload_todo_json\`, \`download_todo_json\`, \`authorization_required\`). Nessun chiamante UI deve conoscere i moduli interni.
- \`client.rs\`: costruisce il client HTTP con timeout di 60 secondi e conserva la configurazione TLS Android basata su \`webpki_root_certs\`.
- \`gdrive.rs\`: contiene endpoint, metadati del backup, ricerca tramite \`appProperties\`, protezione contro backup duplicati, download UTF-8 e multipart upload/update. Riceve client e access token; non legge credenziali e non avvia OAuth.
- \`credentials.rs\`: conserva i nomi/percorsi/env correnti e gli identificativi Keychain. Su desktop usa \`keyring\`; su iOS \`security-framework\`; Android continua a delegare a Google Play Services.
- \`oauth/mod.rs\`: orchestra lettura credenziali, refresh, autorizzazione iniziale e dispatch per target. Conserva la logica Android di retry una sola volta su HTTP 401 e l'invalidazione del token tramite \`crate::android\`.
- \`oauth/desktop.rs\`: contiene PKCE S256, state, listener loopback, callback, timeout di tre minuti e apertura browser differenziata Linux/Windows/macOS.
- \`oauth/ios.rs\`: contiene schema callback derivato dal Client ID, bridge FFI verso \`ciao_ios_authenticate\`, validazione state/path/schema, gestione errori e scambio del codice. Il bridge Objective-C e il build script non vanno modificati in questa fase.

### Vincoli di compatibilità Native

1. Mantenere identici i nomi dei servizi/account del portachiavi e le variabili/file di configurazione.
2. Non modificare scope \`drive.file\`, endpoint OAuth/Drive, PKCE, parametri \`prompt=consent\` e \`access_type=offline\`.
3. Conservare il comportamento \`invalid_grant\`, inclusa la cancellazione del refresh token.
4. Conservare esattamente il retry Android: una sola ripetizione dopo HTTP 401, previa invalidazione della cache.
5. Conservare l'API interna della facciata, così i chiamanti Native non cambiano.
6. Mantenere separati i percorsi iOS, Android e desktop tramite \`cfg\`; nessuna dipendenza desktop deve finire nella build mobile.

## 2. Backend Web

Sorgente attuale: \`sources/apps/web-server/src/main.rs\` (circa 613 righe).

### Struttura proposta

\`\`\`text
sources/apps/web-server/src/
├── main.rs                 # Bootstrap del processo
├── config.rs               # Origine frontend, percorsi e credenziali OAuth
├── credentials.rs          # Accesso al portachiavi e refresh token
├── oauth.rs                # Scambio authorization code e refresh access token
├── gdrive.rs                # Operazioni Google Drive REST sul backup To Do
├── api.rs                  # Use case status/import/export e validazione TodoArchive
└── http/
    ├── mod.rs              # Listener loopback e gestione connessioni
    ├── request.rs          # Parsing request line, header e body
    ├── routes.rs           # Routing e controlli origine/anti-CSRF
    └── response.rs         # Risposte JSON, CORS e preflight
\`\`\`

### Responsabilità e dipendenze

- \`main.rs\`: avvia il listener e stampa gli stessi messaggi di avvio/configurazione.
- \`config.rs\`: mantiene \`127.0.0.1:8081\`, origine predefinita \`http://127.0.0.1:8080\`, \`CIAO_GUI_WEB_ORIGIN\`, nomi dei file e variabili OAuth.
- \`credentials.rs\`: mantiene servizio/account \`com.dave2k.Ciao-GUI.Web\` e \`google-drive-refresh-token\`, inclusi i casi NoEntry.
- \`oauth.rs\`: contiene scambio authorization code, verifica scope, persistenza refresh token, rinnovo access token e gestione \`invalid_grant\`.
- \`gdrive.rs\`: contiene ricerca file tramite appProperties, create/update/download e costruzione multipart.
- \`api.rs\`: orchestra status/import/export e validazione con \`TodoArchive\`; non conosce TCP, header o CORS.
- \`http/request.rs\`: isola la lettura e il parsing della richiesta, mantenendo timeout e limite body.
- \`http/routes.rs\`: mantiene gli endpoint e l'ordine dei controlli di sicurezza.
- \`http/response.rs\`: mantiene status code, header no-store, Content-Length, CORS e preflight.

### Contratti HTTP e sicurezza da preservare

| Contratto | Comportamento attuale da mantenere |
|---|---|
| Bind | Solo \`127.0.0.1:8081\` |
| Health | \`GET /api/health\` restituisce \`{"ok":true}\` prima del controllo Origin |
| Config | \`GET /api/config\` restituisce il Client ID, mai il Client Secret |
| Stato | \`GET /api/drive/status\` restituisce configured/connected |
| OAuth | \`POST /api/oauth/code\`; richiede Origin autorizzata e \`X-Requested-With: XmlHttpRequest\` |
| Export | \`POST /api/drive/export\`; valida il JSON To Do prima dell'upload |
| Import | \`POST /api/drive/import\`; valida il JSON remoto prima di restituirlo |
| Origin | Tutti gli endpoint diversi da health rifiutano un Origin non esattamente autorizzato |
| Preflight | \`OPTIONS\` con Origin ammessa; header e metodi CORS invariati |
| Body | Limite massimo 1 MiB |
| Timeout | 30 secondi per la lettura della connessione; 60 secondi per reqwest |
| Segreti | Client Secret e refresh token restano nel backend e nel portachiavi, mai nel bundle/browser |

Non cambiare il protocollo HTTP manuale durante la sola estrazione in moduli. La scelta di sostituirlo eventualmente con un framework HTTP è una decisione separata e richiede un audit di sicurezza e compatibilità.

## 2.1 Copertura test iniziale

Al momento dell'audit iniziale del 19 dicembre 2026 non erano presenti blocchi \`#[cfg(test)]\` né asserzioni inline in \`cloud/mod.rs\` Native o in \`web-server/src/main.rs\`. La baseline descritta sotto è stata aggiunta successivamente, direttamente nel branch.

La prima tranche caratterizza i comportamenti puri e i contratti HTTP locali più importanti, ma **non costituisce ancora la copertura completa necessaria per iniziare l'estrazione dei moduli**. Restano da rendere sostituibili e testare trasporto Google Drive, risposte OAuth e storage dei token.

I test automatici non devono chiamare Google in rete né usare credenziali reali. Usare server HTTP locali/mock e storage sostituibile; mantenere separati i test che richiedono dispositivi o portachiavi di sistema.

## 2.2 Baseline caratterizzante — prima tranche aggiunta

### Native

Nel modulo \`sources/apps/native/src/cloud/mod.rs\` sono stati aggiunti test desktop non dipendenti da credenziali o servizi Google:

- selezione del backup: nessun risultato, un risultato, più risultati;
- escape di backslash e apici nei valori della query Drive;
- challenge PKCE S256 confrontata con il vettore noto RFC 7636;
- formattazione della risposta OAuth \`invalid_grant\`;
- parsing dei parametri del callback desktop;
- accettazione del callback con \`state\` corrispondente e rifiuto dello \`state\` errato;
- risposta HTML del callback con intestazione \`Cache-Control: no-store\`.

Per rendere testabile la selezione del backup è stata isolata la funzione pura \`select_file_id\`; per evitare duplicazioni e fissare il comportamento PKCE è stata isolata \`pkce_challenge\`. Non cambia il flusso applicativo.

### Web backend

Nel modulo \`sources/apps/web-server/src/main.rs\` sono stati aggiunti test con connessioni TCP esclusivamente loopback:

- selezione del backup: nessun risultato, un risultato, più risultati;
- \`GET /api/health\` disponibile prima della verifica Origin;
- rifiuto di un Origin non autorizzato sugli endpoint protetti;
- preflight CORS consentito solo per l'origine configurata;
- obbligo dell'intestazione anti-CSRF su \`POST /api/oauth/code\`;
- rifiuto del body oltre 1 MiB;
- endpoint sconosciuto con risposta 404, CORS ammesso e \`Cache-Control: no-store\`.

Questi test non avviano il listener di produzione, non leggono il portachiavi, non usano credenziali e non contattano Google.

### Copertura ancora mancante

Prima di considerare completata la baseline occorre aggiungere test con dipendenze sostituibili per:

- ricerca Drive con zero/uno/più risultati attraverso la risposta HTTP;
- creazione, aggiornamento, download, multipart e gestione degli errori HTTP Drive;
- scambio e rinnovo OAuth, scope, refresh token assente e \`invalid_grant\`, inclusa la cancellazione dello storage;
- credenziali e storage token simulati, senza usare il portachiavi reale;
- retry Android dopo HTTP 401 e invalidazione della cache;
- validazione del callback iOS e relativi casi di errore, separando ciò che può essere testato host-side dai test su dispositivo.

**Stato esecuzione:** i test sono stati aggiunti al branch ma non sono ancora stati eseguiti in un ambiente locale. I risultati non vanno considerati superati fino all'esecuzione effettiva dei task 24 e 25 (o del task aggregativo 22).

### Verifica locale — 20 dicembre 2026

L'utente ha eseguito i task di test e ha riportato questi risultati:

- `ciao-core`: **21/21 test superati**; doc-test 0, nessun errore.
- Native: **10/10 test superati**, inclusi tutti gli 8 test Cloud e i 2 test di storage To Do. Il test `drive_query_values_escape_backslashes_and_quotes`, corretto nel fixture con il commit `fab2c9586868dd8e301d1f188f6a1acf74566751`, è ora superato.
- Web backend: **7/7 test superati**, inclusi health, Origin, preflight CORS, anti-CSRF, limite body e risposta 404.
- `cargo check --locked -p ciao-gui-native`: completato correttamente.

**Stato:** la prima tranche di baseline è stata eseguita con esito positivo per core, Native e Web; anche il check Native è riuscito. La copertura resta parziale rispetto ai casi elencati nella sezione “Copertura ancora mancante”. L'eventuale completamento della baseline e l'avvio delle estrazioni dipendono dalla decisione di procedere con questa proposta; non sono prerequisiti per la chiusura del branch workspace.

## 3. Sequenza di implementazione

1. **Preparazione test e baseline**: prima eseguire la prima tranche già aggiunta, poi completare la copertura mancante indicata nella sezione 2.2 introducendo trasporto HTTP e storage sostituibili. Non iniziare le estrazioni finché i test caratterizzanti della fase interessata non sono presenti e superati.
2. **Native — estrazione Drive e client**: spostare prima client HTTP e funzioni Drive; lasciare la facciata invariata.
3. **Native — credenziali e OAuth**: separare storage e flussi desktop/iOS, mantenendo l'orchestrazione per target e retry Android.
4. **Web — estrazione API e Drive/OAuth**: separare use case, Drive, OAuth e credenziali senza toccare il trasporto.
5. **Web — estrazione HTTP**: isolare parsing, routing e risposte mantenendo l'ordine dei controlli.
6. **Verifica incrociata**: eseguire i controlli Rust e le build per tutti i target interessati, quindi test funzionali Google Drive.

Ogni fase deve essere un commit distinto e deve lasciare il branch compilabile. Non iniziare la fase successiva se quella precedente non supera i controlli.

## 4. Matrice minima di verifica

| Area | Verifica richiesta |
|---|---|
| Workspace | \`cargo fmt --check\`, \`cargo check\` dei package interessati |
| Native Linux | check/build Native e percorso OAuth desktop |
| Native Windows | check/build Native e apertura browser/callback |
| Native macOS | check/build Native e Keychain |
| Native iOS | build device arm64, bridge FFI e Keychain iOS |
| Native Android | build arm64, TLS, Google Play Services e retry HTTP 401 |
| Web server | check/build su Linux e Windows |
| Backend Web | health, config, status, OAuth callback, import/export |
| Sicurezza HTTP | Origin non autorizzata, preflight, anti-CSRF, body oltre 1 MiB, no-store |
| Google Drive | nessun backup, un backup, duplicati, creazione, aggiornamento e download |
| Dati | JSON valido/non valido e compatibilità schema To Do |

I test che richiedono credenziali reali o dispositivi non vanno dichiarati superati senza esecuzione effettiva.

## 5. Rischi e decisioni rinviate

- Non unificare ancora il codice Drive Native e Web: le implementazioni hanno differenze di gestione errori e di orchestrazione OAuth. Dopo l'estrazione, confrontare le sole primitive HTTP/Drive per valutare una libreria condivisa.
- Non introdurre nuove dipendenze.
- Non cambiare il crate \`ciao-core\` o il formato degli archivi in questo intervento.
- Non cambiare il bridge iOS Objective-C/Swift né il codice Android Java/JNI.
- Non correggere incidentalmente comportamenti preesistenti durante lo spostamento: ogni correzione funzionale va registrata e testata separatamente.
- La sostituzione del server HTTP manuale è fuori ambito.

## Stato

Proposta tecnica definita sulla base della lettura statica. La prima tranche di test e le due funzioni pure di supporto alla verifica sono state aggiunte; la prima tranche è stata eseguita con esito positivo su core, Native e Web e il check Native è riuscito. La copertura resta parziale. Nessuna estrazione modulare è iniziata. L'eventuale prosecuzione richiede una decisione esplicita e non è condizione per completare il branch workspace.
