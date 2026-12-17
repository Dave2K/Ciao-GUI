# Audit Ciao-GUI – Fase 2: revisione del codice

**Data:** 17 dicembre 2026  
**Riferimento:** ramo `main`, snapshot del repository `4cc3ac68e2d0f05ab5cdc09e7028bd4350b256cb`  
**Tipo di verifica:** revisione statica dei sorgenti e dei test versionati.

## Ambito esaminato

La revisione ha concentrato l'attenzione sui confini in cui errori e differenze di piattaforma possono compromettere lo stato dell'applicazione:

- dominio condiviso: `ciao-core`, in particolare modello, validazione e JSON To Do;
- persistenza, importazione ed esportazione To Do Native;
- persistenza, importazione ed esportazione To Do Web tramite IndexedDB;
- coordinamento dello stato e delle operazioni asincrone Web;
- integrazione JNI/Android e Objective-C/UIKit/iOS;
- entry point e gestione degli errori;
- test presenti e uso di `unwrap`, `expect`, `panic!` e `unsafe`.

La revisione non sostituisce le prove runtime sulle singole piattaforme. Le verifiche della Fase 1 sono considerate concluse sulla base del resoconto operativo; non sono state rieseguite in questo audit statico.

## Riepilogo dei rilievi

| ID | Priorità | Area | Rilievo | Stato |
|---|---|---|---|---|
| F2-01 | **Alta** | Persistenza Native e Web | Un archivio non leggibile può essere sostituito da un archivio vuoto dopo una successiva modifica | Da correggere |
| F2-02 | **Media** | Persistenza Native/Windows | La sostituzione del file elimina il precedente prima di completare il rename del temporaneo | Da correggere |
| F2-03 | **Media** | Dominio e import JSON | La validazione dell'archivio importato non applica i vincoli di unicità di gruppi e attività | Da decidere e correggere |
| F2-04 | **Media** | Persistenza Web | In caso di errore IndexedDB lo stato UI resta modificato anche se il salvataggio non è riuscito | Da decidere e correggere |
| F2-05 | **Bassa** | Dominio Indovinello | Il costruttore pubblico accetta numeri fuori intervallo nelle build Release | Hardening consigliato |

Le priorità indicano il rischio potenziale per i dati e l'affidabilità; non sono una valutazione di gravità CVSS.

---

## F2-01 – Archivio non leggibile potenzialmente sovrascritto

**Priorità: Alta**  
**Aree:** Native e Web To Do  
**Evidenza:** `apps/native/src/todo/storage.rs`, `apps/web/src/todo/storage.rs`, `apps/web/src/todo/mod.rs`.

### Evidenza nel codice

**Native:** se la lettura o la validazione di `todo.json` fallisce, `load_todo_archive()` registra l'errore e restituisce `TodoArchive::new()`. Il flusso di avvio continua con questo archivio vuoto. Una successiva operazione di modifica passa da `update_todo_archive()`, che chiama `save_todo_archive()` e sostituisce il file sul percorso originale.

Il commento della funzione dichiara che il file malformato non viene sovrascritto, ma questa protezione vale soltanto durante il caricamento: non impedisce una scrittura successiva.

**Web:** quando `load_todo_archive()` restituisce un errore, `TodoState::new()` imposta comunque `todo_archive_ready = true`, lascia il segnale dell'archivio al valore iniziale vuoto e visualizza un messaggio di errore. Le operazioni restano disponibili. Una successiva modifica può chiamare `save_todo_archive()` e sostituire il record IndexedDB non leggibile.

### Impatto

Un errore di lettura, un JSON non valido o un archivio che non supera la validazione può trasformarsi in perdita dei dati precedenti al primo salvataggio successivo. Il comportamento non è coerente con l'aspettativa che un archivio non leggibile venga preservato per il recupero.

### Correzione richiesta

Distinguere esplicitamente almeno questi stati: archivio assente, archivio caricato correttamente, archivio non leggibile e backend non disponibile. In caso di errore di caricamento:

- non autorizzare normali scritture sull'archivio vuoto;
- preservare il file/record originale;
- offrire un flusso esplicito di recupero o sostituzione;
- mostrare un messaggio che distingua un archivio vuoto da un archivio non leggibile.

Aggiungere test che simulino JSON corrotto, errore di lettura, errore di validazione e tentativo di modifica successivo. Verificare che i dati originali restino intatti.

---

## F2-02 – Sostituzione del file Native non completamente sicura in caso di errore

**Priorità: Media**  
**Area:** `apps/native/src/todo/storage.rs`  
**Percorso interessato soprattutto:** Windows, quando `rename` non sostituisce un file già esistente.

### Evidenza nel codice

`save_todo_archive()` scrive prima `todo.json.tmp`. Se `fs::rename()` fallisce e il file di destinazione esiste, il codice rimuove `todo.json` e poi riprova il rename.

Se la rimozione riesce ma il secondo rename fallisce, il file precedente è già stato eliminato e il nuovo archivio non è stato installato. Il temporaneo può restare sul disco, ma il percorso principale non contiene più il precedente archivio.

### Correzione richiesta

Adottare una strategia di sostituzione che non elimini l'unica copia valida prima che la nuova sia stata installata. Valutare un'API di replace atomico specifica per Windows oppure un protocollo con backup e ripristino verificato. Aggiungere prove d'errore nei punti compresi tra scrittura temporanea, sostituzione e rinomina finale.

Non considerare sufficiente il solo fatto che il temporaneo venga scritto prima del rename: va protetta anche la copia precedente.

---

## F2-03 – Import JSON: unicità dei nomi non verificata

**Priorità: Media**  
**Area:** `crates/ciao-core/src/todo.rs`.

### Evidenza nel codice

`add_group()` rifiuta gruppi con nomi duplicati senza distinguere maiuscole/minuscole e ignorando gli spazi esterni. `add_task()` applica la stessa regola alle attività dello stesso gruppo.

`TodoArchive::from_json()`, invece, delega a `validate()`, che verifica versione schema, campi testuali non vuoti e unicità degli ID, ma non controlla l'unicità dei nomi dei gruppi né quella dei testi delle attività all'interno di un gruppo.

Di conseguenza un JSON con ID distinti e nomi duplicati può superare la validazione, pur contenendo dati che le normali API di creazione non consentono di generare.

### Correzione richiesta

Confermare che l'unicità sia un'invariante dell'archivio, come suggerito dalle API di creazione. Se confermata, applicare in `validate()` gli stessi confronti usati da `add_group()` e `add_task()`, aggiungendo test per duplicati identici, differenze di maiuscole/minuscole, spazi esterni e duplicati in gruppi diversi.

Se invece l'importazione deve ammettere duplicati per compatibilità con archivi preesistenti, documentare esplicitamente questa eccezione e definire come la UI li gestisce.

---

## F2-04 – Errore di salvataggio Web senza ripristino dello stato UI

**Priorità: Media**  
**Area:** `apps/web/src/todo/storage.rs`.

### Evidenza nel codice

`persist_todo_archive()` aggiorna immediatamente il segnale Leptos con il nuovo archivio e avvia poi un salvataggio asincrono in IndexedDB. In caso di errore aggiorna il messaggio di stato, ma non ripristina il valore precedente del segnale e non mantiene un'operazione esplicita di retry.

Il comportamento è diverso da Native, dove `update_todo_archive()` conserva una copia precedente e la ripristina se il salvataggio fallisce.

### Impatto

L'interfaccia può continuare a mostrare modifiche che non sono state persistite. Il messaggio di errore è un feedback utile, ma dopo un ricaricamento o la chiusura del browser le modifiche non salvate possono andare perse.

### Decisione richiesta

Scegliere una politica esplicita:
- rollback dello stato UI se la persistenza fallisce; oppure
- mantenimento dello stato modificato come non salvato, con indicatore persistente e possibilità di riprovare.

Verificare inoltre l'ordinamento di salvataggi asincroni ravvicinati, affinché una scrittura precedente non possa sostituire uno stato più recente. Questo punto richiede un test runtime controllato e non viene dichiarato come race riprodotta.

---

## F2-05 – Invariante del numero segreto non imposta in Release

**Priorità: Bassa**  
**Area:** `crates/ciao-core/src/guess.rs`.

### Evidenza nel codice

`GuessGame::new(secret_number)` e la funzione che genera il numero della partita successiva verificano l'intervallo 1–100 tramite `debug_assert!`. Nelle build Release tali asserzioni non sono eseguite. Un chiamante che passa un valore fuori intervallo può quindi creare una partita senza un possibile tentativo vincente nell'intervallo ammesso dall'interfaccia.

Gli attuali chiamanti Native e Web generano correttamente valori tra 1 e 100; non è stato osservato un errore nei flussi applicativi correnti.

### Hardening consigliato

Rendere l'invariante esplicita nell'API, ad esempio tramite un costruttore fallibile o un tipo che rappresenti soltanto valori nell'intervallo valido. Aggiungere test per gli estremi e per gli input fuori intervallo.

---

## Osservazioni positive

- Le regole di Ciao, Indovinello e To Do risiedono nei crate condivisi; le interfacce invocano il dominio senza replicare le regole principali.
- I test del dominio coprono normalizzazione, input del gioco, operazioni To Do, duplicati nelle API di creazione, ID, JSON e versione schema.
- La ricerca statica non ha individuato `panic!` nel codice applicativo né chiamate di produzione a `unwrap()`; gli `unwrap()` emersi appartengono ai test. Gli `expect()` rimanenti sono concentrati nella build Slint, in valori statici/ABI e in alcuni accessi al mutex To Do.
- Il codice `unsafe` individuato è circoscritto all'integrazione JNI/Android e all'iniezione dei metodi UIKit/iOS. Non è emerso un difetto certo di comportamento indefinito dalla sola lettura; i percorsi richiedono comunque validazione sui dispositivi reali.

## Limiti e attività successive

Questa fase è una revisione statica. Non certifica la correttezza dei flussi su filesystem reali, IndexedDB, browser, Android o iOS.

La Fase 3 dovrà approfondire in modo specifico:
- integrità e recupero dei dati locali;
- importazione/esportazione JSON e limiti degli input;
- interruzioni durante la scrittura e sostituzione degli archivi;
- backup e recupero;
- dipendenze, vulnerabilità note e licenze.

Prima di chiudere i rilievi, riprodurre i casi con test mirati, correggere e ripetere le verifiche sui sistemi interessati. Nessun rilievo è considerato risolto dalla sola proposta di modifica.
