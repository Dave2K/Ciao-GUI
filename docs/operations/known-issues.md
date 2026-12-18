# Problemi noti e debito tecnico

Questo documento raccoglie problemi osservati e aree che richiedono una revisione, ma che non bloccano il normale sviluppo. Le voci restano aperte finché il comportamento non è stato riprodotto, corretto e verificato sulle piattaforme interessate.

## Convenzioni

- **Priorità bassa / non urgente**: problema da tenere tracciato, senza pianificare ora un intervento.
- **Da verificare**: il comportamento è stato segnalato, ma non è stata completata una verifica riproducibile.
- **In revisione**: esiste una modifica nel codice, ma non è ancora dimostrato che risolva il problema in tutti i contesti.

Non considerare una modifica pubblicata come una correzione verificata: servono build e prove pratiche.

## Applicazione Web su macOS

| Campo | Valore |
|---|---|
| Stato | Aperto – differito dopo la Fase 1 dell'audit |
| Priorità | **Bassa / non bloccante per la prosecuzione dell'audit** |
| Ambito | Applicazione Web eseguita su macOS |
| Segnalazione | 17 dicembre 2026 |
| Riferimento | Fase 1 – stabilizzazione e baseline |

### Contesto

Durante la verifica della baseline, l'unica anomalia residua segnalata riguarda l'applicazione Web su macOS. La Fase 1 viene considerata conclusa; questo caso viene escluso temporaneamente dai blocchi e mantenuto nel registro dei problemi noti.

La segnalazione disponibile non contiene ancora dettagli sufficienti per descrivere in modo affidabile il sintomo, le condizioni di riproduzione, il browser coinvolto o la causa. Non viene quindi formulata alcuna diagnosi e non si considera il problema risolto.

### Decisione

Rinviare l'analisi e la correzione. Il problema non blocca l'avvio della Fase 2 dell'audit del codice. La voce rimane aperta fino a una riproduzione controllata e a una verifica della correzione.

### Informazioni da raccogliere quando verrà ripreso

- versione di macOS e browser;
- passaggi minimi per riprodurre il problema;
- comportamento effettivo e comportamento atteso;
- eventuali messaggi della console del browser;
- esito di una nuova prova dopo l'eventuale correzione.

## Interazione da tastiera dell'interfaccia

| Campo | Valore |
|---|---|
| Stato | Aperto – revisione complessiva da pianificare |
| Priorità | **Bassa / non urgente** |
| Ambito | To Do, dialoghi e controlli dell'interfaccia Native e Web |
| Segnalazione | 17 dicembre 2026 |
| Riferimento iniziale | Commit `4321586` – scorciatoie tastiera To Do |

### Contesto e sintomi osservati

La gestione da tastiera è cresciuta per correzioni puntuali, senza una definizione unica e verificata del comportamento atteso per tutti i controlli. Sono stati segnalati i seguenti casi:

1. **Completamento delle attività:** il controllo di spunta non risultava attivabile in modo affidabile da tastiera. È stata aggiunta una gestione di Invio e Spazio al testo dell'attività nelle viste Web e un'attivazione tramite il componente di navigazione da tastiera nella UI nativa. Queste modifiche sono un tentativo da verificare, non una conferma di risoluzione.
2. **Finestre di dialogo To Do:** focus, Invio e annullamento con Esc non hanno avuto un comportamento uniforme. Il codice attuale gestisce Invio/Esc per le modali applicative di avviso duplicato, conferma eliminazione e conferma importazione; la gestione Web è collegata al contenitore principale dell'applicazione. Anche questo comportamento richiede una prova end-to-end.
3. **Primo avviso di gruppo duplicato:** è stato segnalato un caso intermittente che si presenta entrando per la prima volta in To Do e inserendo subito un gruppo già esistente. Premendo Invio, il testo dell'avviso cambia da «Esiste già un gruppo con questo nome.» a «Inserisci il testo dell'attività.». È stata introdotta una modifica per evitare che il campo Nuova attività riceva il focus automaticamente al primo montaggio, ma la segnalazione deve rimanere aperta finché non viene riprodotta o esclusa con una verifica mirata.
4. **Importazione ed esportazione:** occorre distinguere le modali disegnate dall'applicazione dai selettori di file. La conferma di importazione è una modale applicativa; il selettore del file è invece gestito dal browser o dal sistema operativo. L'esportazione Web avvia un download, mentre l'esportazione nativa apre il selettore di salvataggio del sistema. La navigazione e i comandi interni di queste finestre esterne non sono controllati dai gestori di tastiera dell'applicazione.

### Decisione

Non estendere ora le scorciatoie in modo indiscriminato. La gestione completa della tastiera va riesaminata in un'attività dedicata, con priorità bassa, decidendo controllo per controllo se un comando da tastiera sia realmente utile e coerente con la piattaforma.

Le modifiche già presenti nel commit `4321586` sono da considerare **in attesa di validazione**. Non costituiscono ancora una specifica definitiva né una certificazione di parità tra Native e Web.

### Perimetro della futura revisione

La revisione dovrà inventariare almeno:

- ordine di navigazione con Tab e Shift+Tab e indicazione visibile del focus;
- semantica e attivazione di pulsanti, checkbox, righe di attività e gruppi;
- uso coerente di Invio e Spazio, evitando che un tasto attivi anche controlli sottostanti o invii involontariamente un campo;
- navigazione con frecce, dove utile, senza interferire con input e scorrimento;
- comportamento di Esc e Invio nelle modali, inclusi focus iniziale, contenimento del focus e ripristino del focus alla chiusura;
- differenze tra layout Web desktop/mobile e UI nativa sulle piattaforme supportate;
- etichette accessibili e feedback visivo per i controlli raggiunti da tastiera;
- confine tra modali applicative e finestre di dialogo esterne del browser/sistema operativo.

### Criteri per considerare chiusa la voce

La voce potrà essere chiusa dopo aver definito una piccola specifica per i controlli, implementato soltanto i comportamenti ritenuti sensati e verificato almeno:

- che ogni controllo dichiarato raggiungibile da tastiera abbia un focus visibile;
- che Invio e Spazio eseguano una sola azione coerente con il controllo;
- che le modali non lascino arrivare i tasti ai campi sottostanti e che Esc annulli senza eseguire l'azione primaria;
- che la chiusura di una modale non lasci il focus perso o in una posizione inattesa;
- che i campi di testo mantengano il proprio comportamento di digitazione e invio;
- che le prove distinguano chiaramente Web, Native e finestre esterne del sistema.

### Nota di manutenzione

Quando la revisione verrà pianificata, aggiornare questa voce con i casi riprodotti, le decisioni prese, le piattaforme effettivamente provate e i commit che risolvono ciascun problema. Non rimuovere la voce sulla sola base della presenza di gestori `keydown` nel sorgente.


## Google Drive Native su macOS — richiesta password durante importazione/esportazione Cloud

| Campo | Valore |
|---|---|
| Stato | Aperto — da sistemare; causa non identificata |
| Priorità | Da valutare dopo la diagnosi |
| Ambito | **Solo** importazione/esportazione tramite Google Drive (Cloud), Native macOS; esclusi import/export di file locali e altre funzioni |
| Segnalazione | 17 dicembre 2026 |
| Riferimento | [Prima integrazione Google Drive](../development/google-drive-proof-of-concept.md), sezione 7 |

### Contesto e sintomo

Durante l'importazione o l'esportazione **Google Drive (Cloud)**, sia la build **Debug** sia la build **Release** mostrano una finestra di sistema macOS che richiede la password dell'utente. Il problema riguarda esclusivamente questi trasferimenti Cloud: non si riferisce all'importazione/esportazione di file locali né ad altre funzioni dell'app. La password è stata inserita a ogni richiesta e l'operazione è proseguita.

### Stato della diagnosi

Il progetto prevede la conservazione del refresh token nel Portachiavi macOS tramite Keychain Services. Questo rende il Portachiavi un possibile elemento da esaminare, ma non dimostra che sia l'origine esatta della finestra: non sono stati acquisiti il testo completo del prompt né altri elementi sufficienti a identificare il processo o la risorsa protetta.

Non classificare la richiesta come errore OAuth Google e non considerare il problema risolto soltanto perché la password viene accettata.

### Verifiche da eseguire

- acquisire il testo completo della finestra macOS e identificare l'elemento per cui viene richiesta l'autorizzazione;
- confrontare l'accesso al Portachiavi tra Debug e Release;
- verificare separatamente il flusso browser/callback OAuth e il salvataggio/recupero del refresh token;
- registrare l'esito effettivo di esportazione e importazione, inclusa la verifica del contenuto remoto e locale.

Non disabilitare le protezioni del Portachiavi e non introdurre un salvataggio in chiaro del token come workaround.

## To Do — importazione e MessageBox

| Campo | Valore |
|---|---|
| Stato | In revisione — chiusura del gruppo implementata in Native e Web; test pratici pendenti. MessageBox ancora aperto. |
| Priorità | Da valutare |
| Ambito | Applicazione Ciao-GUI, gestione To Do e finestre di dialogo |
| Segnalazione | 18 dicembre 2026 |

### Problemi da sistemare

1. **Chiusura del gruppo aperto durante l'importazione — implementata, verifica pendente:** dopo una sostituzione riuscita dell'archivio, Native e Web azzerano selezione e gruppo espanso. La vista deve quindi rimanere senza un gruppo aperto, sia dopo importazione da file sia dopo importazione Google Drive su Native.
2. **Dimensioni del MessageBox e del TextEdit:** la finestra del MessageBox che contiene il TextEdit è troppo piccola. Sistemare il dimensionamento della finestra e dell'area di testo, in modo che il contenuto sia visualizzabile e modificabile comodamente.

### Stato delle verifiche

I due punti sono segnalazioni da correggere. Non è ancora stata definita né verificata una soluzione tecnica. Dopo l'intervento, provare l'importazione con un gruppo aperto e verificare il MessageBox con contenuti di testo di dimensioni differenti.

## To Do — pulsanti di esportazione con lista gruppi vuota

| Campo | Valore |
|---|---|
| Stato | In revisione — esportazioni disabilitate in Native e Web; test pratici pendenti. |
| Priorità | Da valutare |
| Ambito | To Do, esportazione dati |
| Segnalazione | 18 dicembre 2026 |

### Problema

Quando la lista dei gruppi To Do è vuota, i comandi di esportazione sono disabilitati in Native (JSON locale e Google Drive) e Web. I callback Native includono anche una protezione per ignorare un'eventuale richiesta di esportazione con archivio vuoto. Verificare che i comandi tornino disponibili quando viene creato o importato almeno un gruppo.

## Applicazione Web — trasformazione in PWA

| Campo | Valore |
|---|---|
| Stato | Aperto — da progettare |
| Priorità | Da valutare |
| Ambito | Applicazione Web |
| Segnalazione | 18 dicembre 2026 |

### Obiettivo

Valutare e documentare gli interventi necessari per rendere installabile la versione Web di Ciao-GUI come Progressive Web App (PWA).

### Aspetti da analizzare

- manifest Web App: nome, icone, colori e modalità di visualizzazione;
- service worker e strategia di caching delle risorse;
- comportamento offline e limiti delle funzionalità che richiedono rete;
- installazione e aggiornamento su browser desktop e dispositivi mobili;
- gestione degli aggiornamenti della PWA senza lasciare l'utente su una versione incoerente;
- verifica del funzionamento delle funzionalità esistenti, inclusi importazione/esportazione e OAuth Google Drive.

La voce è una richiesta di analisi e progettazione: non implica che la PWA sia già supportata né stabilisce in anticipo una strategia tecnica.

## Interfaccia desktop — aggiungere le icone

| Campo | Valore |
|---|---|
| Stato | Aperto — da definire e implementare |
| Priorità | Da valutare |
| Ambito | Versione Native desktop |
| Segnalazione | 18 dicembre 2026 |

### Problema e intervento richiesto

Completare la versione desktop inserendo le icone previste nell'interfaccia. Le icone da aggiungere e le relative posizioni dovranno essere individuate durante l'intervento, verificando la coerenza con il layout e con le altre versioni dell'applicazione.

## UI — indicatore di attività durante i trasferimenti

| Campo | Valore |
|---|---|
| Stato | Aperto — da sistemare |
| Priorità | Da valutare |
| Ambito | Finestre di attesa durante importazione/esportazione |
| Segnalazione | 18 dicembre 2026 |

### Problema e intervento richiesto

Sostituire l'immagine statica degli ingranaggi mostrata durante le operazioni di importazione ed esportazione con il controllo standard Slint che rappresenta un indicatore circolare di avanzamento indeterminato (cerchio che si colora/ruota senza indicare una percentuale).

Mantenere la finestra di attesa e il testo che identifica l'operazione in corso. L'indicatore deve essere animato finché il trasferimento è attivo e scomparire alla conclusione, senza modificare la logica di importazione/esportazione.

### Stato delle verifiche

Voce da implementare e verificare sulle piattaforme Native supportate. Controllare che l'indicatore sia visibile durante entrambe le operazioni e che venga rimosso correttamente al termine o in caso di errore.
