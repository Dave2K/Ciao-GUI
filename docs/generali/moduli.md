# Moduli e responsabilità

**Ambito:** mappa dei moduli Rust e dei componenti UI presenti nel repository.  
**Riferimento:** sorgenti del branch operativo `main`, snapshot verificato al commit `9e9e4d4348a2e05c4e6e81d5cc980479338fd764` (26 dicembre 2026). Aggiornare questa mappa quando cambiano i moduli o i percorsi.

Questa guida descrive dove risiede una responsabilità e quale livello deve essere modificato quando cambia una funzionalità. Per il grafo dei package Cargo vedere [Workspace e dipendenze](workspace-cargo.md); per il flusso complessivo vedere [Panoramica architetturale](architettura.md).

## 1. Dominio condiviso: \`sources/crates/ciao-core\`

\`src/lib.rs\` mantiene privati i moduli interni e pubblica i tipi e le funzioni necessari alle applicazioni.

| Modulo | Responsabilità | API pubblica rilevante |
|---|---|---|
| \`greeting.rs\` | Normalizzazione del nome e risultato del saluto, senza testo UI | \`prepare_greeting\`, \`GreetingOutcome\` |
| \`guess.rs\` | Stato della partita, validazione dei tentativi, conteggio e risultato | \`GuessGame\`, \`GuessOutcome\` |
| \`todo.rs\` | Modello dell'archivio, operazioni, validazione, versione schema e JSON | \`TodoArchive\`, \`TodoGroup\`, \`TodoTask\`, \`TodoError\`, \`TODO_SCHEMA_VERSION\` |
| \`tests.rs\` | Test unitari del comportamento condiviso | Nessuna API applicativa |

### Confine del dominio

Il dominio restituisce esiti e errori strutturati. Non decide come visualizzarli e non contiene componenti grafici.

Esempi:
- \`prepare_greeting\` restituisce \`EmptyName\` oppure \`Named(String)\`;
- \`GuessGame::submit_guess\` restituisce un \`GuessOutcome\`; il chiamante fornisce la funzione che genera il numero della partita successiva;
- \`TodoArchive\` applica le regole per gruppi e attività e valida l'archivio prima della serializzazione o dopo il parsing JSON.

Il modello To Do usa \`schema_version = 1\`. I nomi di gruppi e attività vengono ripuliti dagli spazi esterni e i duplicati sono confrontati senza distinguere maiuscole e minuscole. Queste regole appartengono al dominio e non devono essere replicate nelle interfacce.

## 2. Catalogo messaggi: \`sources/crates/ciao-i18n\`

Il modulo \`src/lib.rs\` contiene:
- \`Locale\`, con italiano (\`it-IT\`) come lingua predefinita;
- \`greeting_message\`, per gli esiti di Ciao;
- \`guess_outcome_message\`, per gli esiti del gioco;
- \`todo_error_message\`, per gli errori del dominio To Do.

Il catalogo converte tipi di \`ciao-core\` in stringhe da mostrare. Non contiene regole di validazione né stato applicativo. Per aggiungere una lingua, estendere il catalogo senza spostare le regole nel codice delle due interfacce.

## 3. Applicazione Native: \`sources/apps/native\`

### Livello Rust

| File o modulo | Responsabilità |
|---|---|
| \`src/main.rs\` | Entry point desktop; inizializza logging e panic hook e richiama \`ciao_gui_native::run()\` |
| \`src/lib.rs\` | Include i tipi generati da Slint, crea \`MainWindow\`, imposta le proprietà iniziali, collega i moduli e avvia il ciclo eventi |
| \`src/greeting.rs\` | Adatta l'evento Slint Ciao a \`ciao-core\` e \`ciao-i18n\` |
| \`src/guess.rs\` | Collega l'input UI a \`GuessGame\`; fornisce il generatore casuale nativo |
| \`src/cloud/mod.rs\` | API Google Drive Native: OAuth, access token, conservazione del refresh token e trasferimento del file JSON; include adattamenti specifici per desktop, iOS e Android |
| \`src/todo/mod.rs\` | Crea e coordina lo stato dell'archivio To Do e registra le callback |
| \`src/todo/actions.rs\` | Aggiunta, selezione, completamento ed eliminazione di gruppi e attività |
| \`src/todo/navigation.rs\` | Navigazione da tastiera fra gruppi e attività |
| \`src/todo/messages.rs\` | Adattatore dei messaggi di errore To Do al catalogo condiviso |
| \`src/todo/storage.rs\` | Lettura e scrittura del file locale, gestione degli errori e rollback in memoria |
| \`src/todo/transfer.rs\` | Importazione ed esportazione JSON tramite il file picker di sistema |
| \`src/todo/cloud_transfer.rs\` | Collega le azioni To Do alle operazioni Google Drive del provider \`cloud\` |
| \`src/todo/view.rs\` | Ordinamento, selezione e conversione dell'archivio nei modelli Slint |
| \`src/logging.rs\` | Logging dell'applicazione e supporto al panic hook |
| \`src/layout_diagnostics.rs\` | Diagnostica della geometria della UI nativa |
| \`src/android.rs\` | Integrazione Android: inizializzazione, Activity, chiusura e log nativi |
| \`src/ios_keyboard.rs\` | Adattamento UIKit per la tastiera numerica su iOS |

I moduli \`android\` e \`ios_keyboard\` sono inclusi tramite \`cfg(target_os = ...)\` e non sono componenti portabili condivisi con il Web.

### Livello Slint

La UI dichiarativa si trova in \`sources/apps/native/ui/\`:

| Percorso | Responsabilità |
|---|---|
| \`main.slint\` | Finestra radice, stato UI condiviso, navigazione e dichiarazione delle callback verso Rust |
| \`pages/ciao_page.slint\` | Schermata Ciao |
| \`pages/guess_page.slint\` | Schermata Indovinello |
| \`pages/todo_page.slint\` | Schermata To Do |
| `components/app_busy_dialog.slint` | Dialogo di attesa e operazioni in corso |
| `components/app_dialog.slint` | Dialogo applicativo riutilizzabile |
| `components/dark_text_field.slint` | Campo di testo riutilizzabile |
| \`components/sidebar_item.slint\` | Voce riutilizzabile della navigazione |
| \`components/todo_scroll_bar.slint\` | Componente di scorrimento To Do |
| `responsive.slint` | Breakpoint e proprietà responsive condivise |
| `theme.slint` | Palette e proprietà del tema |
| `assets/` | Risorse immagini utilizzate dalla UI Slint |

Il confine tra Slint e Rust è costituito da proprietà e callback dichiarate nei file \`.slint\`. Slint gestisce layout, input e visualizzazione; Rust registra le callback e delega le regole di dominio ai crate condivisi.

## 4. Applicazione Web: \`sources/apps/web\`

### Entry point e pagine

| File o modulo | Responsabilità |
|---|---|
| \`src/main.rs\` | Entry point, componente radice Leptos, segnali della navigazione e montaggio nel \`body\` |
| \`src/ciao.rs\` | Componente della pagina Ciao |
| \`src/guess.rs\` | Componente del gioco e generatore casuale del browser |
| \`src/todo/cloud.rs\` | Client HTTP del browser verso il backend locale Google Drive; gestisce autorizzazione, stato, importazione ed esportazione |
| \`src/todo/mod.rs\` | Stato reattivo To Do e coordinamento dei sottomoduli |
| \`style.css\` | Stili e layout responsive dell'interfaccia Web |
| \`index.html\`, \`index.debug.html\` | Documenti HTML di ingresso per Release e Debug |

### Sottomoduli Web To Do

| Modulo | Responsabilità |
|---|---|
| \`commands.rs\` | Comandi di modifica del modello: gruppi, attività e completamento |
| \`desktop.rs\` | Workspace e interazioni per il layout desktop |
| \`mobile.rs\` | Workspace e interazioni per il layout mobile |
| \`dialogs.rs\` | Conferme, avvisi e dialoghi |
| \`page.rs\` | Pagina To Do, importazione ed esportazione JSON |
| \`storage.rs\` | Caricamento e persistenza asincrona in IndexedDB |
| \`view.rs\` | Righe, ordinamento, selezione e supporto visivo |

La UI Web usa segnali Leptos e componenti HTML. Non importa widget Slint: il comportamento condiviso deriva da \`ciao-core\` e \`ciao-i18n\`, mentre layout, stato reattivo e interazioni sono implementati nel package Web.

## 5. Backend locale Web: `sources/apps/web-server`

Package Cargo: `ciao-gui-web-server`. Il punto di ingresso è `sources/apps/web-server/src/main.rs`.

Il package è un processo host indipendente dal client `sources/apps/web`. Le responsabilità principali sono:
- ascoltare esclusivamente su `127.0.0.1:8081`;
- leggere Client ID e Client Secret OAuth Web dalla directory di configurazione o dalle variabili d'ambiente;
- restituire al browser il solo Client ID pubblico e lo stato della configurazione/connessione;
- verificare l'origine Web consentita e l'intestazione anti-CSRF del passaggio del codice OAuth;
- scambiare il codice OAuth con Google e conservare il refresh token nel portachiavi del sistema tramite `keyring`;
- ottenere access token tramite refresh token e gestire l'autorizzazione Google Drive;
- validare il JSON To Do tramite `ciao-core` e creare, aggiornare o scaricare il file `Ciao-GUI-ToDo.json` nella root di Drive.

Endpoint implementati:

| Metodo | Percorso | Funzione |
|---|---|---|
| GET | `/api/health` | Controllo di disponibilità del processo |
| GET | `/api/config` | Restituisce il Client ID pubblico o `null` |
| GET | `/api/drive/status` | Stato di configurazione e collegamento |
| POST | `/api/oauth/code` | Scambio del codice OAuth dopo controllo anti-CSRF |
| POST | `/api/drive/export` | Validazione ed esportazione del JSON su Drive |
| POST | `/api/drive/import` | Download e validazione del JSON remoto |

Il backend usa `CIAO_GUI_WEB_ORIGIN` per configurare l'origine consentita; il default del codice è `http://127.0.0.1:8080`. I nomi delle variabili per le credenziali sono `CIAO_GUI_GOOGLE_WEB_CLIENT_ID` e `CIAO_GUI_GOOGLE_WEB_CLIENT_SECRET`. Le configurazioni dei file sono specifiche per il backend Web e non vanno confuse con i file OAuth Native Desktop.

Le integrazioni operative sono predisposte per Kubuntu/Linux e Windows. Il comportamento Web su macOS non va dichiarato supportato per il backend finché non viene collaudato e documentato separatamente.

## 6. Asset condivisi

\`sources/apps/shared/assets/icons/\` contiene le icone SVG usate dalle due interfacce:
- Slint le importa dai file UI tramite \`@image-url(...)\`;
- Trunk copia la directory condivisa nella distribuzione Web con il percorso \`assets\`.

Gli asset specifici dell'applicazione restano nelle rispettive directory, ad esempio \`sources/apps/native/ui/assets/\` e \`sources/apps/web/assets/\`. La condivisione delle icone non implica che i componenti UI siano condivisi.

## 7. Dove collocare una modifica

| Tipo di modifica | Livello da valutare per primo |
|---|---|
| Regola di gioco, normalizzazione, validazione o modello To Do usato da entrambe le app | \`sources/crates/ciao-core\` |
| Nuovo messaggio o traduzione | \`sources/crates/ciao-i18n\` |
| Layout, controlli o comportamento esclusivo Native | \`sources/apps/native/src\` e/o \`sources/apps/native/ui\` |
| Layout, controlli o comportamento esclusivo Web | \`sources/apps/web/src\` e/o \`sources/apps/web/style.css\` |
| Accesso a filesystem, IndexedDB, selettore documenti o API del sistema | Adattatore della piattaforma nell'applicazione interessata |
| Icona usata da entrambe le interfacce | \`sources/apps/shared/assets/icons\` |

### Regole di modularizzazione

1. Non inserire tipi Slint, componenti Leptos, oggetti browser o handle di sistema in \`ciao-core\`.
2. Non duplicare nelle UI le regole già implementate dal dominio.
3. Non inserire stringhe applicative localizzabili direttamente nelle callback quando appartengono al catalogo \`ciao-i18n\`.
4. Mantenere separati i meccanismi di persistenza Native e Web: condividono il modello, non il backend.
5. Tenere le differenze di piattaforma dietro moduli e dipendenze condizionali espliciti.
6. Dopo una modifica a una regola condivisa, verificare entrambe le applicazioni e aggiornare i test del dominio.
7. Aggiornare questa mappa quando si aggiungono, eliminano o spostano moduli.



## Modularizzazione dei provider Google Drive

Per la proposta di suddivisione interna dei provider Google Drive Native e Web, i confini di responsabilità, i vincoli di compatibilità e la sequenza di migrazione, vedere [Piano di modularizzazione dei provider Google Drive](piano-modularizzazione-cloud.md). Il piano è una proposta tecnica, non una decisione approvata: il refactoring non è iniziato e richiede una decisione esplicita sul perimetro.
