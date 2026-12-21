# Panoramica applicativa

**Scopo:** documentare le funzionalità implementate, i confini tra dominio e interfaccia, il modello To Do, la persistenza e le limitazioni note. La mappa dei moduli e i dettagli di implementazione sono in [Architettura](architettura.md) e [Moduli e responsabilità](moduli.md).

## Funzionalità

### Ciao

Raccoglie il nome, normalizza gli spazi e presenta un saluto. La regola di dominio è condivisa in sources/crates/ciao-core; il testo presentato è generato da ciao-i18n.

### Indovinello

Gioco numerico con intervallo da 1 a 100. Gli input non numerici e fuori intervallo vengono rifiutati; i tentativi validi vengono confrontati con il numero segreto e il conteggio viene aggiornato. Dopo una vittoria è possibile avviare una nuova partita. Il dominio comune è in sources/crates/ciao-core; Native e Web forniscono il generatore casuale relativo alla piattaforma.

### To Do

Consente di organizzare le attività in gruppi, selezionare un gruppo, aggiungere attività e completarle, riaprirle o eliminarle. Il dominio applica la normalizzazione dei nomi e la verifica dei duplicati senza distinzione tra maiuscole e minuscole. I dati sono rappresentati da un archivio strutturato con versione schema.

Le operazioni applicative devono usare le API di ciao-core invece di replicare la validazione nelle UI. La presentazione dei messaggi di errore passa dal catalogo ciao-i18n e dagli adattatori dell'applicazione.

## Dati e schema

L'archivio To Do usa TodoArchive, TodoGroup e TodoTask definiti in sources/crates/ciao-core. La versione corrente dello schema è TODO_SCHEMA_VERSION = 1.

- I gruppi contengono una lista ordinata di attività.
- Ogni gruppo e attività ha un identificatore.
- Le attività conservano testo e stato completed.
- L'importazione valida la struttura, gli identificatori e la versione dello schema prima della sostituzione dell'archivio corrente.
- Il JSON è il formato di scambio comune tra le implementazioni Native e Web.

## Persistenza locale

| Interfaccia | Sistema di persistenza | Ambito |
|---|---|---|
| Native | File JSON nella directory dati dell'applicazione, individuata tramite ProjectDirs | Installazione/utente del sistema |
| Web | IndexedDB, database ciao-gui-local, object store todo, chiave current | Origine e profilo del browser |

Native mantiene una copia in memoria e salva le modifiche sul file locale; il modulo di storage protegge l'archivio precedente quando una modifica non viene salvata correttamente. Web mantiene lo stato reattivo e lo persiste in modo asincrono in IndexedDB.

**Non esiste sincronizzazione automatica** tra Native, browser o dispositivi. La condivisione del tipo Rust e del formato JSON non rende condiviso il contenuto degli archivi.

## Importazione ed esportazione

Native usa il selettore documenti della piattaforma per trasferire file JSON locali. Web usa le API del browser per selezionare o scaricare JSON.

È inoltre presente un flusso di trasferimento manuale Google Drive:
- il file gestito è Ciao-GUI-ToDo.json nella root del Drive;
- il file viene identificato tramite proprietà applicativa, non soltanto dal nome;
- il contenuto viene validato tramite il modello condiviso;
- non è previsto merge, sincronizzazione in background o storico versionato dei dati nell'applicazione.

I target, i meccanismi OAuth e lo stato delle prove sono descritti in [Prima integrazione Google Drive](../comuni/google-drive.md) e nella [guida alle piattaforme](../targets/README.md). Non considerare completato un flusso end-to-end solo perché il relativo codice o helper è presente.

## Localizzazione

Il crate sources/crates/ciao-i18n converte gli esiti e gli errori strutturati in testi presentabili. La lingua implementata è italiano (it-IT). Il dominio non deve contenere stringhe UI né dipendere dal catalogo linguistico.

Per aggiungere una lingua, estendere il catalogo centralizzato e verificare sia Native sia Web. Per i menu contestuali dei widget Slint standard consultare [Traduzioni dei widget Slint](../comuni/traduzioni-slint.md).

## Interfacce

- **Native:** Rust e Slint, target Linux, Windows, macOS, Android e iOS.
- **Web:** Rust, Leptos CSR e WebAssembly, con HTML/CSS e API browser.
- **Condivisione:** regole di dominio, modelli e catalogo messaggi; non vengono condivisi i componenti grafici o i rispettivi cicli eventi.

Le icone SVG comuni sono in sources/apps/shared/sources/assets/icons; altre risorse e comportamenti possono essere specifici per piattaforma.

## Impostazioni applicative

Non è attualmente documentata né dichiarata implementata una schermata generale Opzioni/Impostazioni che gestisca preferenze dell'utente e configurazione del logging. L'idea di un pannello con abilitazione/disabilitazione del logging, file di sessione separati, conservazione e rotazione è un obiettivo futuro, non una funzione esistente. È riportata in [Roadmap](roadmap.md).

## Confini e invarianti

1. Le regole di dominio appartengono a ciao-core.
2. I testi dell'interfaccia appartengono a ciao-i18n o ai cataloghi specifici della piattaforma.
3. La persistenza resta un adattatore dell'applicazione; non introdurre filesystem o IndexedDB in ciao-core.
4. Native e Web devono validare lo stesso formato JSON.
5. Google Drive è un trasferimento manuale e non deve essere descritto come sincronizzazione automatica.
6. Una UI o un flusso non va dichiarato verificato su tutti i target sulla base del solo successo della build.


**Ultimo aggiornamento:** 2026-12-21 17:29 — riferimenti aggiornati alla struttura documentale per ambito e target.
