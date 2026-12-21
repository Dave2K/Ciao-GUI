# Architettura di Ciao-GUI

**Verifica sul codice:** snapshot del ramo \`main\` \`366dd973adf14e03a8a1e7c03d0641d6684da4ed\`.  
Questa guida descrive l'architettura implementata, non una struttura futura o pianificata.

## Obiettivo e forma generale

Ciao-GUI è una singola applicazione di prodotto con due interfacce distinte:

- **Native**, realizzata in Rust e Slint, per Linux, Windows, macOS, Android e iOS;
- **Web**, realizzata in Rust, Leptos e WebAssembly, eseguita direttamente nel browser con rendering client-side; per le operazioni Google Drive usa un processo backend locale separato.

Le due applicazioni condividono il dominio e il catalogo dei messaggi. Non condividono i componenti grafici, il ciclo eventi né il backend di persistenza.

L'architettura è organizzata in quattro livelli logici:

1. **Dominio condiviso** — modelli, regole, validazione e risultati indipendenti dall'interfaccia.
2. **Localizzazione condivisa** — conversione degli esiti e degli errori in messaggi presentabili.
3. **Applicazioni e adattatori** — interfaccia, navigazione, input, persistenza e integrazione con le API specifiche della piattaforma.
4. **Servizio locale Web** — processo host separato, usato dal client Web per custodire le credenziali OAuth e accedere a Google Drive senza esporre il Client Secret al browser.

## Vista a livelli

~~~mermaid
flowchart TB
    subgraph Shared["Librerie condivise"]
        Core["ciao-core<br/>dominio e modelli"]
        I18n["ciao-i18n<br/>catalogo messaggi"]
        I18n --> Core
    end

    subgraph Native["Applicazione Native"]
        Slint["UI Slint"]
        NativeRust["Rust: callback e adattatori"]
        Slint <--> NativeRust
    end

    subgraph Web["Applicazione Web"]
        Leptos["UI Leptos / HTML"]
        WebRust["Rust: segnali e adattatori browser"]
        Leptos <--> WebRust
    end

    subgraph WebService["Backend locale Google Drive"]
        Backend["sources/sources/apps/web-server: 127.0.0.1:8081"]
    end

    NativeRust --> Core
    NativeRust --> I18n
    WebRust --> Core
    WebRust --> I18n
    Backend --> Core
    WebRust <-->|"HTTP loopback"| Backend
~~~

Le frecce continue rappresentano dipendenze e utilizzo delle API; il collegamento etichettato HTTP rappresenta la comunicazione runtime tra browser e backend locale. La UI Web usa CSR e può essere servita come contenuto statico: non richiede un server Rust per il rendering. Le operazioni Google Drive richiedono però il processo separato ciao-gui-web-server, che custodisce Client Secret e refresh token e comunica con Google tramite HTTPS.

## Responsabilità dei livelli

### Dominio: \`ciao-core\`

Il crate \`sources/sources/crates/ciao-core\` contiene:
- la normalizzazione del nome per Ciao;
- lo stato e le regole del gioco Indovinello;
- i modelli To Do, le operazioni su gruppi e attività, la validazione e la serializzazione JSON.

Le API restituiscono risultati ed errori tipizzati. Non generano messaggi destinati direttamente alla UI, non dipendono da Slint o Leptos e non gestiscono direttamente i file locali o IndexedDB.

Il gioco riceve dal chiamante la funzione che genera il numero della partita successiva. In questo modo le regole restano comuni, mentre Native e Web forniscono il generatore casuale disponibile sul rispettivo target.

### Localizzazione: \`ciao-i18n\`

Il crate \`sources/sources/crates/ciao-i18n\` traduce gli esiti e gli errori del dominio in stringhe. Il catalogo attualmente implementato è italiano (\`it-IT\`). Le regole di dominio restano indipendenti dalla lingua.

### Applicazione Native: \`sources/sources/apps/native\`

Il package \`ciao-gui-native\`:
- compila la UI Slint durante la build;
- registra in Rust le callback dichiarate nei file \`.slint\`;
- inizializza e aggiorna le proprietà della finestra;
- collega le schermate ai crate condivisi;
- contiene gli adattatori per filesystem, selettore documenti e funzionalità specifiche di Android/iOS.

La finestra principale è \`MainWindow\`, definita in \`sources/sources/apps/native/ui/main.slint\`. Il codice Rust la crea in \`src/lib.rs\`, collega i moduli applicativi e avvia il ciclo eventi Slint. L'entry point desktop è \`src/main.rs\`; Android entra tramite \`android_main\`.

Il package produce sia una libreria utilizzabile dal packaging mobile (\`rlib\`/\`cdylib\`) sia il binario desktop.

### Applicazione Web: \`sources/sources/apps/web\`

Il package \`ciao-gui-web\` monta il componente Leptos radice nel \`body\` del documento. Le pagine Ciao, Indovinello e To Do sono componenti Web; i segnali Leptos contengono lo stato dell'interfaccia e coordinano aggiornamenti e focus.

Trunk assembla HTML, CSS, asset statici e WebAssembly. Le configurazioni Release e Debug sono distinte; la variante Debug conserva i simboli necessari alla diagnostica WebAssembly.

### Backend locale Google Drive: sources/sources/apps/web-server

Il backend è un processo Rust host, non una parte del WebAssembly e non è richiesto per mostrare le schermate Web. Gli script previsti per Kubuntu/Linux e Windows lo compilano/avviano sulla porta 127.0.0.1:8081; il frontend Trunk usa normalmente 127.0.0.1:8080. L'origine autorizzata è verificata dal backend.

Il browser riceve il Client ID pubblico, invia il codice OAuth temporaneo al backend e riceve l'esito. Il backend legge il Client Secret dalla configurazione locale, scambia il codice con Google, conserva il refresh token nel portachiavi del sistema e svolge le richieste Drive. I token e il Client Secret non sono incorporati nel bundle WebAssembly né restituiti al browser.

Il backend valida gli archivi JSON con ciao-core prima dell'importazione/esportazione. Il file di backup gestito è Ciao-GUI-ToDo.json nella root di Drive ed è identificato anche tramite appProperties. Il flusso è un trasferimento manuale, non una sincronizzazione continua.

La configurazione e gli stati di collaudo per ogni host sono descritti in [Prima integrazione Google Drive](../comuni/google-drive.md). La futura pubblicazione statica richiederà un backend HTTPS remoto distinto: il processo locale su loopback non è raggiungibile da un sito pubblico.

## Flusso di una funzionalità condivisa

Il percorso tipico di un evento è:

1. l'utente interagisce con un controllo Native o Web;
2. il livello UI inoltra l'input al modulo Rust dell'applicazione;
3. il modulo applicativo invoca l'API di \`ciao-core\`;
4. l'esito strutturato viene convertito in un testo tramite \`ciao-i18n\`, quando serve;
5. l'applicazione aggiorna proprietà Slint o segnali Leptos.

Questo schema evita che la stessa regola venga implementata separatamente nelle due interfacce. Le differenze necessarie per tastiera, focus, navigazione, layout e API di sistema rimangono negli adattatori delle rispettive applicazioni.

## Persistenza: modello condiviso, backend separati

Il modello e la validazione dell'archivio To Do sono condivisi, ma il luogo di memorizzazione dipende dall'applicazione:

| Applicazione | Meccanismo | Ambito dei dati |
|---|---|---|
| Native | File JSON \`todo.json\` nella directory dati locale risolta da \`robius-directories\` | Installazione nativa/dispositivo |
| Web | IndexedDB, database \`ciao-gui-local\`, object store \`todo\`, chiave \`current\` | Origine e profilo del browser |

L'applicazione Native mantiene l'archivio in memoria e salva le modifiche su file; la scrittura passa da un file temporaneo e, in caso di errore durante una modifica, il modello in memoria viene ripristinato. La Web UI aggiorna lo stato reattivo e persiste in modo asincrono in IndexedDB.

Entrambe le applicazioni usano \`TodoArchive\` per validare i dati importati ed esportati in JSON. Native usa il selettore documenti del sistema; Web usa le API del browser.

**Non esiste sincronizzazione automatica** tra Native, browser o dispositivi. La condivisione del tipo Rust e del formato JSON non rende condiviso il contenuto degli archivi.

## Asset e interfacce

Le icone SVG comuni sono conservate in \`sources/sources/apps/shared/sources/sources/assets/icons\` e vengono incluse sia dalla UI Slint sia dalla distribuzione Web. Gli altri asset possono restare specifici dell'applicazione.

Slint e Leptos sono due implementazioni UI indipendenti. La coerenza funzionale deriva dalle librerie condivise e dal mantenimento allineato dei flussi; non esiste un toolkit grafico comune tra Native e Web.

## Vincoli architetturali da preservare

- Le regole condivise appartengono a \`ciao-core\`, non ai gestori degli eventi UI.
- I testi localizzabili appartengono a \`ciao-i18n\`.
- I crate condivisi non devono dipendere da Slint, Leptos o da API di sistema.
- La persistenza resta un adattatore dell'applicazione: filesystem su Native, IndexedDB su Web.
- Le differenze di piattaforma Native devono restare esplicite tramite dipendenze e moduli condizionali.
- Le modifiche a dominio e modelli vanno verificate su entrambi i target applicativi.
- Il formato JSON e la versione dello schema devono restare compatibili fra importazione ed esportazione Native/Web.

## Documenti collegati

- [Workspace Cargo e dipendenze](workspace-cargo.md)
- [Moduli e responsabilità](moduli.md)
- [Toolchain e dipendenze](../targets/README.md)
- [Script del repository](../comuni/script.md)
- [Struttura degli artefatti](../comuni/artefatti-build.md)


**Ultimo aggiornamento:** 2026-12-21 17:29 — riferimenti aggiornati alla struttura documentale per ambito e target.
