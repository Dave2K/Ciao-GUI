# Problemi noti e debito tecnico

## Scopo e perimetro del branch `feature/project-workspace-structure`

> **Direttiva di lavoro:** questo branch riguarda il completamento della struttura multipiattaforma del progetto. La modularizzazione del codice Cloud Native e Web è stata rilevata e annotata come possibile intervento architetturale nella sezione **DA SISTEMARE**; la sua inclusione tra gli obiettivi e i criteri di completamento del branch non è stata deliberata.

### Obiettivi del branch

1. **Struttura dei workspace e dell'ambiente di sviluppo**
   - Mantenere workspace VS Code distinti e versionati per Kubuntu/Linux, Windows e macOS, con impostazioni ed esclusioni coerenti con ciascuna piattaforma.
   - All'apertura del workspace, predisporre automaticamente sotto `build/` le directory `logs`, `cache`, `artifacts` e infine `target`.
   - Limitare l'inizializzazione alla creazione delle directory mancanti: non ispezionare, modificare, spostare o cancellare i loro contenuti e non avviare build, run o installazioni.
   - Mantenere `build/` visibile nell'Explorer, esclusa dalla ricerca e non versionata da Git.

### Regole di lavoro

- Il perimetro operativo di questo branch è la struttura dei workspace e dell'ambiente multipiattaforma.
- La modularizzazione Cloud resta un rilievo architetturale **DA SISTEMARE**, con una proposta tecnica documentata separatamente; non è un requisito di completamento del branch in assenza di una decisione esplicita.
- Non dichiarare conclusa una fase senza le verifiche previste e senza registrare gli esiti effettivamente ottenuti.
- Nessun merge in `main` senza approvazione esplicita.

### Criteri di completamento

Il branch sarà pronto quando i workspace multipiattaforma e l'inizializzazione sicura di `build/` saranno coerenti e verificati sui rispettivi sistemi. La modularizzazione Cloud non rientra in questo criterio di completamento, salvo diversa decisione esplicita.

---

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

È inoltre emerso dal controllo degli script che `scripts/webOS-run.sh` e `scripts/webOS-run.ps1` avviano il backend Google Drive locale, mentre lo script macOS avvia soltanto Trunk. Il frontend Web usa `http://127.0.0.1:8081`: su macOS il solo avvio documentato non rende quindi disponibile il backend Cloud. Questo è un limite operativo certo, distinto dall'anomalia Web originariamente segnalata, la cui causa resta sconosciuta.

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

## To Do — dimensioni di MessageBox e TextEdit

| Campo | Valore |
|---|---|
| Stato | **Completata per il dimensionamento e la verifica grafica** |
| Priorità | Risolta per il perimetro grafico; attività di logging separate |
| Ambito | Applicazione Ciao-GUI Native, finestre di dialogo di errore e TextEdit |
| Segnalazione | 18 dicembre 2026 |
| Integrazione | PR #13, merge in `main` il 19 dicembre 2026 |

### Implementazione

- Per i MessageBox di errore, l'altezza viene misurata usando un TextEdit di misura invisibile con la stessa larghezza, font e wrapping del campo visibile.
- Il dialogo cresce in funzione dell'altezza effettiva del testo, tenendo conto dell'area verticale realmente disponibile.
- L'area complessiva dedicata ai testi può crescere fino a un massimo di **560 px**; quando sono presenti sia messaggio sia dettaglio, lo spazio viene ripartito in proporzione alle rispettive altezze misurate.
- Raggiunto il limite, il TextEdit visibile conserva il contenuto completo e usa la scrollbar verticale per consultare le parti non visibili.
- Il dimensionamento dei dialoghi non di errore non viene modificato da questa implementazione.

### Verifiche grafiche effettuate

- **Linux desktop/Kubuntu:** MessageBox di errore verificato con credenziali OAuth Desktop temporaneamente errate; risultato positivo. Credenziali originali ripristinate.
- **macOS:** MessageBox di errore verificato con credenziali OAuth Desktop temporaneamente errate; risultato positivo. Credenziali originali ripristinate.
- **Windows desktop:** MessageBox di errore verificato con credenziali OAuth Desktop temporaneamente errate; risultato positivo. Client ID e Client Secret originali ripristinati e verificati tramite hash. Durante la configurazione lo script ha segnalato un errore `Set-Acl` relativo a `SeSecurityPrivilege`; il problema è descritto nella voce separata relativa all'helper OAuth Desktop Windows.
- **iOS/iPhone:** MessageBox di configurazione mancante verificato temporaneamente senza Client ID OAuth iOS. Client ID originale ripristinato sul Mac e build Release normale reinstallata.
- **Android/emulatore:** build Release e installazione APK completate con successo; l'utente ha confermato l'esito positivo del MessageBox.
- **Selezione e copia:** verificate e confermate dall'utente sui target Native.

### Stato della verifica grafica

La verifica grafica del MessageBox, inclusa selezione e copia del testo, è completata su Linux, Windows, macOS, iOS e Android. Il lavoro residuo sulla gestione centralizzata degli errori, sul logging e sui test d'integrazione è tracciato separatamente nella voce **Native — gestione centralizzata degli errori, logging e test d'integrazione**.


## Linux — esito del helper OAuth Desktop da riconciliare

| Campo | Valore |
|---|---|
| Stato | **Aperto — documentazione delle prove discordante; verifica ripetibile da registrare** |
| Priorità | Bassa / documentale |
| Ambito | scripts/configure-google-drive-linux.sh e relativo collaudo |
| Segnalazione | 19 dicembre 2026 |

### Contesto

Le guide riportavano due livelli di verifica non perfettamente coerenti: la guida Google Drive descriveva test sintattico e smoke test isolato, con prova su Kubuntu ancora da completare; la guida degli script riportava invece un test su Kubuntu comprensivo di mantenimento credenziali e permessi directory/file.

Non si presume che una delle due descrizioni sia corretta. Questa voce serve a riconciliare le evidenze e a non certificare più di quanto sia stato osservato.

### Verifiche da registrare

- eseguire l'helper corrente su Kubuntu dalla root del repository;
- verificare input Client ID, input nascosto del Client Secret e mantenimento dei valori esistenti con Invio;
- verificare file generati, contenuto non vuoto, permessi directory 700 e file 600;
- controllare che nessun file OAuth sia stato scritto nel repository o nella directory condivisa dei sorgenti;
- aggiornare in modo coerente la guida Google Drive e la guida Script, riportando esattamente data e prove eseguite.

Questa attività riguarda l'helper di configurazione locale. Il collaudo end-to-end dell'autenticazione e dei trasferimenti Google Drive è un controllo separato.

## Windows — helper OAuth Desktop e applicazione delle ACL

| Campo | Valore |
|---|---|
| Stato | **Aperto — errore ACL osservato; verifica e correzione da completare** |
| Priorità | Da valutare |
| Ambito | scripts/configure-google-drive-windows.ps1, configurazione locale credenziali OAuth Desktop |
| Segnalazione | 18 dicembre 2026 |

### Contesto

Durante l'esecuzione dell'helper Desktop Windows è stato osservato un errore PowerShell `Set-Acl` relativo a `SeSecurityPrivilege`. Lo script non può essere considerato pienamente verificato solo perché il prompt delle credenziali si avvia o perché i file vengono scritti: va dimostrata l'applicazione delle ACL previste senza richiedere privilegi non necessari.

Le guide precedenti riportavano stati discordanti sul collaudo Windows. La descrizione viene quindi mantenuta prudente fino a una prova ripetibile sulla versione corrente dello script.

### Verifiche da eseguire

- ripetere l'helper sulla VM Windows con un account utente standard previsto;
- acquisire il messaggio completo di errore e individuare quale chiamata ACL lo genera;
- verificare con `Get-Acl` le autorizzazioni finali della directory e di entrambi i file;
- verificare che l'accesso sia limitato all'utente previsto, a SYSTEM e agli amministratori locali, senza aggiungere diritti di audit non richiesti;
- verificare mantenimento dei valori esistenti, sostituzione dei valori e gestione di input vuoti;
- aggiornare `scripts.md` e la guida Google Drive solo dopo aver osservato l'esito reale.

Non disattivare la protezione ACL e non eseguire PowerShell come amministratore come workaround automatico: prima identificare il requisito di autorizzazione effettivo.

## Native — gestione centralizzata degli errori, logging e test d'integrazione

| Campo | Valore |
|---|---|
| Stato | **Aperto — da progettare e sistemare** |
| Priorità | Da definire |
| Ambito | Errori applicativi Native su Linux, Windows, macOS, iOS e Android |
| Segnalazione | 19 dicembre 2026 |

### Problema

Il logger Native esiste e scrive su stderr e su un file distinto per avvio; il callback dei MessageBox in `sources/apps/native/src/lib.rs` registra inoltre il testo del dialogo quando viene emesso. È presente anche una funzione Android dedicata a Logcat. Questi elementi non dimostrano ancora un percorso centralizzato e uniforme end-to-end: occorre verificare che ogni errore significativo venga registrato con contesto e dettaglio originale **prima** della presentazione del MessageBox, senza duplicazioni e su tutti i target.

Sono assenti test d'integrazione dedicati al flusso completo. I test automatizzati presenti sono principalmente unitari e non verificano ordine, contenuto, unicità e comportamento in caso di guasto del logging.

### Evidenze rilevate nell'audit del codice

- `sources/apps/native/src/todo/cloud_transfer.rs` registra esplicitamente alcuni errori in `show_cloud_error`; l'apertura del relativo `AppDialog` attiva anche il callback generale di presentazione. Il flusso può quindi registrare due volte lo stesso errore.
- `sources/apps/native/src/logging.rs` scrive su `stderr` e, quando disponibile, su un file per avvio. Gli errori di scrittura/flush del file non vengono restituiti al chiamante: attualmente non è possibile verificare dal chiamante che la registrazione persistente sia riuscita.
- `sources/apps/native/src/android.rs` contiene una scrittura specifica in Logcat per alcuni eventi Android; la sua relazione con il logger comune deve essere resa uniforme e verificabile.

Queste sono osservazioni statiche del codice, non risultati di test runtime.

### Interventi da eseguire

- definire un unico percorso di segnalazione degli errori, con contesto e dettaglio originale;
- garantire che la registrazione avvenga prima della presentazione del MessageBox;
- eliminare le registrazioni duplicate dello stesso errore;
- completare l'inizializzazione e l'integrazione del logger Android con Logcat;
- introdurre test d'integrazione automatici per verificare ordine, contenuto, unicità e gestione dei guasti del logging;
- verificare gli adattatori di logging sulle piattaforme Native supportate.

La verifica grafica del MessageBox, inclusa selezione e copia del testo, è già stata completata su tutte le piattaforme Native e non rientra in questa voce.

## To Do — scrollbar di Gruppi e Attività

| Campo | Valore |
|---|---|
| Stato | **Completata — correzione integrata e provata manualmente dall'utente** |
| Priorità | Risolta |
| Ambito | Elenco dei Gruppi nella schermata To Do; scrollbar verticale su iPhone |
| Segnalazione | 19 dicembre 2026 |
| Correzione | PR #15, merge in `main` il 19 dicembre 2026 |

### Problema e correzione

Il problema riprodotto su iPhone riguardava la scrollbar con due o più gruppi. La PR #15 modifica il calcolo dell'altezza della scrollbar mobile usando esclusivamente i gruppi e le attività del gruppo espanso, mantenendo invariati il modello piatto completo e gli indici delle righe.

### Verifica ed evidenza

- L'utente ha provato manualmente la correzione e ne ha confermato l'esito positivo.
- La correzione è stata integrata in `main` tramite [PR #15](https://github.com/Dave2K/Ciao-GUI/pull/15).
- La build automatica non è stata verificata nella sessione della PR: non viene dichiarata superata.

La correzione funzionale è considerata completata sulla base della prova manuale confermata. L'eventuale verifica automatica/build resta una copertura non attestata, non un problema funzionale ancora aperto.

## Applicazione Web — valutare pubblicazione con GitHub Pages

| Campo | Valore |
|---|---|
| Stato | Aperto — da valutare; non pianificato |
| Priorità | Da valutare |
| Ambito | Distribuzione del client Web |
| Segnalazione | 18 dicembre 2026 |

### Situazione attuale

Attualmente il client Web viene utilizzato tramite il server locale eseguito su Kubuntu. Non è prevista, in questa fase, una pubblicazione pubblica.

### Obiettivo futuro

Valutare GitHub Pages come possibile hosting gratuito e HTTPS per il frontend statico di Ciao-GUI, ad esempio tramite un indirizzo del tipo `https://dave2k.github.io/Ciao-GUI/`.

### Aspetti da verificare

- verificare se il frontend Web può essere pubblicato come contenuto statico;
- distinguere il frontend dal backend Rust e individuare dove dovrà essere eseguito il backend, se necessario;
- il client Web usa ora un backend OAuth/Google Drive locale su Kubuntu (`127.0.0.1:8081`); per GitHub Pages servirà un backend remoto HTTPS separato, non raggiungibile tramite loopback e con credenziali mantenute lato server;
- verificare routing, risorse e percorsi compatibili con la pubblicazione sotto il percorso del repository;
- definire il dominio/origine definitivo prima di creare o configurare il client OAuth Google Web;
- aggiornare origini JavaScript autorizzate e URI di reindirizzamento OAuth solo dopo aver definito il flusso effettivo;
- valutare una pubblicazione automatica tramite GitHub Actions.

La valutazione di GitHub Pages è un'attività futura: non sostituisce il server locale Kubuntu attualmente utilizzato e non comporta una migrazione immediata.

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

## Google Drive Web — backend locale e flusso OAuth da collaudare

| Campo | Valore |
|---|---|
| Stato | In revisione — Windows verificato; Kubuntu da ricollaudare; macOS non avviato dallo script |
| Priorità | Media — completare il collaudo Linux e chiarire il supporto macOS |
| Ambito | Client Web su Kubuntu/Linux e Windows; macOS ha un limite di avvio backend |
| Segnalazione | 18 dicembre 2026 |

### Intervento presente

Il client Web espone i comandi per collegare Google Drive, importare il backup e esportare l'archivio To Do. Il flusso usa Google Identity Services Code Model in popup e un backend Rust locale su loopback. Il backend conserva il Client Secret in un file di configurazione protetto e il refresh token nel portachiavi Linux; il browser non riceve segreti o token.

Gli script di avvio avviano Trunk su `127.0.0.1:8080`. Su Kubuntu/Linux `webOS-run.sh` compila e avvia anche il backend su `127.0.0.1:8081`; su Windows `webOS-run.ps1` esegue la stessa operazione. Lo script macOS non avvia il backend, mentre il client Web usa comunque l'endpoint loopback: il flusso Cloud non è quindi pronto su macOS con il solo script ufficiale.

### Verifiche da eseguire

- **Windows:** configurazione OAuth Web, avvio del backend e client Web sono stati provati con esito positivo il 18 dicembre 2026; mantenere questa evidenza circoscritta al setup e ai casi effettivamente provati.
- **Kubuntu/Linux:** ripetere sullo stato corrente build del package `ciao-gui-web-server`, avvio, popup OAuth, scambio del codice, salvataggio/refresh token, export, aggiornamento dello stesso backup e import.
- verificare che un backup non valido o un errore di rete non alterino l'archivio IndexedDB;
- verificare arresto e gestione del processo backend tramite `scripts/webOS-run.sh` e `scripts/webOS-run.ps1`;
- decidere se aggiungere il supporto macOS al backend oppure dichiarare esplicitamente non supportato il Cloud Web su quel target.

Non dichiarare il supporto Web Cloud multipiattaforma sulla sola base del successo Windows.

## Applicazione Web — dialoghi modali per gli errori

| Campo | Valore |
|---|---|
| Stato | **Aperto — da progettare e implementare** |
| Priorità | Da valutare |
| Ambito | Applicazione Web, in particolare To Do e operazioni Google Drive/OAuth |
| Segnalazione | 19 dicembre 2026 |

### Problema

Nell'interfaccia Web gli errori delle operazioni Google Drive vengono attualmente riportati nella riga di stato della pagina To Do (`todo-status`). Non viene aperto un vero dialogo modale di errore come avviene nell'interfaccia Native.

La riga di stato è utile per gli aggiornamenti non bloccanti, ma non offre sufficiente evidenza e spazio per errori che richiedono l'attenzione dell'utente o che includono dettagli tecnici lunghi.

### Obiettivo

Progettare e implementare un componente Web riutilizzabile per i messaggi di errore, separando gli errori significativi dagli aggiornamenti ordinari di stato. Il componente dovrà essere una base coerente per le future funzioni Web, incluso il futuro Cloud Browser.

### Requisiti e verifiche

- mostrare gli errori significativi in un vero dialogo modale, non soltanto nella riga di stato;
- distinguere titolo, messaggio comprensibile e dettaglio tecnico originale, quando disponibile;
- gestire testo lungo con wrapping e area di dettaglio scorrevole, senza tagliare il contenuto;
- gestire correttamente focus iniziale, contenimento e ripristino del focus, chiusura da tastiera ed etichette accessibili;
- mantenere la riga di stato per operazioni in corso, conferme non bloccanti e messaggi informativi;
- evitare dialoghi ripetuti o sovrapposti per lo stesso errore;
- verificare almeno gli errori OAuth, indisponibilità del backend locale, errori HTTP Google Drive e backup remoto assente o non valido;
- conservare e mostrare il dettaglio originale senza esporre Client Secret, access token o refresh token.

La voce non modifica il comportamento Native già in revisione: riguarda il client Web e dovrà essere collaudata separatamente su browser desktop e mobile.


## Android — rinnovo del token Google Drive dopo HTTP 401

| Campo | Valore |
|---|---|
| Stato | In revisione — implementato; compilazione Release e verifica funzionale pendenti |
| Priorità | Da verificare |
| Ambito | Importazione/esportazione Google Drive su Android |
| Segnalazione | 18 dicembre 2026 |

### Intervento

Quando una richiesta a Google Drive restituisce HTTP 401 Unauthorized, l'app elimina dalla cache di Google Play Services il token rifiutato, richiede un nuovo token per l'account Google già selezionato e ripete l'operazione una sola volta.

La selezione dell'account è già stata verificata separatamente in Debug e Release. Questa voce riguarda esclusivamente il recupero automatico dopo un HTTP 401.

### Verifiche da eseguire

- completare una build Android Release;
- verificare importazione ed esportazione Google Drive;
- verificare, se si presenta un HTTP 401, che il rinnovo del token e il singolo nuovo tentativo avvengano correttamente;
- verificare che un secondo errore venga restituito e registrato correttamente, senza cicli di tentativi.

## Icona applicazione Native desktop — verificata

| Campo | Valore |
|---|---|
| Stato | **Completata — icona desktop verificata su Linux, Windows e macOS** |
| Priorità | Risolta |
| Ambito | Finestre Native Linux/Windows e bundle macOS; icone launcher Android/iOS preesistenti mantenute |
| Segnalazione | 18 dicembre 2026 |
| Verifica finale desktop | 18 dicembre 2026 |

### Implementazione

La grafica unica è il PNG canonico `sources/assets/branding/Robot italiano sorridente in primo piano ritagliato.png`. Tutti i target usano la stessa illustrazione; i sistemi mobili mantengono i cataloghi e i ritagli nativi già configurati.

- **Linux/X11 e Windows:** la finestra Slint usa la proprietà `Window.icon`.
- **Linux/Wayland/KDE:** Rust imposta l'XDG app ID `ciao-gui` prima di creare la finestra; `scripts/linuxOS-run.sh` crea o aggiorna `$XDG_DATA_HOME/applications/ciao-gui.desktop` con `Icon` collegata al PNG canonico. Il nome della desktop entry coincide con l'app ID, così KDE associa l'icona corretta alla finestra.
- **macOS:** `scripts/macOS-run.sh` genera il bundle `Ciao-GUI.app` sul disco locale, crea `Ciao-GUI.icns` dal PNG canonico, dichiara `CFBundleIconFile` e `PkgInfo`, valida il bundle e lo registra con LaunchServices prima dell'avvio. L'icona corretta è stata verificata in Finder e Dock.

### Verifiche completate

- **Linux/Kubuntu:** icona corretta verificata dall'utente.
- **Windows:** icona corretta verificata dall'utente.
- **macOS:** dopo la correzione del packaging, icona corretta verificata dall'utente in Finder e Dock.
- **Android e iOS:** cataloghi icona nativi esistenti mantenuti invariati; questa attività non ne modifica il packaging.

La voce è completata per i target desktop verificati: non sono necessari altri interventi sull'icona Linux, Windows o macOS.



## Layout responsive Native — allineamento al riferimento Web

| Campo | Valore |
|---|---|
| Stato | Aperto — prima tranche integrata in `main`; copertura responsive completa non ancora dimostrata |
| Priorità | Media — completare le verifiche per target |
| Ambito | UI Native Linux, Windows, macOS, Android e iOS |
| Segnalazione | 18 dicembre 2026 |
| Integrazione | PR #11, merge in `main` il 18 dicembre 2026 |

### Obiettivo

Portare Desktop e Mobile verso il comportamento adattivo già raggiunto dal client Web: pannelli elastici, layout che si riorganizzano in base allo spazio disponibile, breakpoint coerenti, contenuti scorrevoli e gestione corretta di safe area e tastiera virtuale.

Il Web resta il riferimento e non viene ridisegnato nell'ambito di questa attività. La UI Native continua a usare Slint; non si tenta di replicare CSS Grid/Flexbox con coordinate fisse.

### Prima tranche implementata

- Creato il global `AppResponsive` per centralizzare soglie e vincoli Native.
- Allineata la sidebar persistente alla soglia Web di 860 px.
- La modalità compatta To Do è determinata dalla larghezza della finestra principale e comprende la fascia desktop 860–955 px prevista dal Web.
- La sidebar si adatta a 198 px nella fascia 860–1120 px e 232 px oltre 1120 px.
- Ciao e Indovinello mantengono il titolo visibile a tutte le larghezze; cambiano dimensione e allineamento.
- La testata To Do organizza titolo e comandi su una o più righe, mantenendo icone e diciture.
- Sui target Android e iOS i quattro comandi To Do sono configurati come sole icone su un'unica riga, per contenere l'ingombro sugli smartphone.
- Sugli altri target Native, i comandi To Do si dispongono in due colonne sui display fino a 700 px e mantengono la larghezza naturale nella fascia desktop intermedia.
- Ciao e Indovinello usano vincoli di larghezza massima e centratura invece di formule che sottraggono manualmente sidebar e margini.
- To Do usa la larghezza dell'area contenuto.

### Da completare e verificare

- rivedere le geometrie relative nelle righe To Do e nelle relative hit-area;
- adattare i dialoghi a finestre basse e contenuti lunghi;
- verificare safe area, orientamento e tastiera virtuale su Android/iOS;
- verificare resize e larghezze intermedie su desktop;
- **iOS:** build Release e prova su iPhone completate con esito positivo il 18 dicembre 2026; verificata la disposizione dei quattro comandi To Do come sole icone su un'unica riga.
- completare build e prove pratiche su Linux, Windows, macOS e Android;
- completare sugli altri target la verifica di geometrie, hit-area, dialoghi, resize, safe area e tastiera virtuale.

Non considerare la voce risolta finché ogni target non è stato compilato e verificato nelle condizioni indicate in [Layout responsive multi-target](../development/responsive-layout.md).

## Build Native — directory degli artefatti e log non separati per piattaforma

| Campo | Valore |
|---|---|
| Stato | **Aperto — riorganizzazione implementata sulla branch `fix/log-directory-structure`; verifica multi-target ancora da eseguire** |
| Priorità | Alta — rischio di contaminazione degli output e diagnosi errata |
| Ambito | Build e logging Native su Kubuntu/Linux, Windows, macOS, Android e iOS |
| Segnalazione | 19 dicembre 2026 |

### Problema osservato

I file di log non venivano sempre scritti nella struttura esterna `build/Ciao-GUI-build`, separata per target e operazione. È stato individuato un log di un'esecuzione **Windows x86_64** nella directory interna al repository:

```text
W:\repos\Ciao-GUI\target\logs\ciao-gui-1797528026233-1456.log
```

Il contenuto del log conferma `sistema=windows | architettura=x86_64`. La destinazione attesa per quell'esecuzione, secondo la struttura documentata, è:

```text
build/Ciao-GUI-build/windows/native/logs/
```

La presenza del file in `Ciao-GUI/target/logs` indica che quella build/esecuzione ha utilizzato il target directory Cargo predefinito del repository, anziché la directory esterna prevista. La branch `fix/log-directory-structure` aggiorna script, task e configurazioni di build per usare esclusivamente `build/Ciao-GUI-build`. La verifica pratica deve ancora dimostrare che nessun entry point ricada nel `target` interno al repository.

### Causa tecnica da verificare

Il logger in `sources/apps/native/src/logging.rs` deve usare la directory `logs` dell'operazione/target corrente. Gli script desktop e le configurazioni VS Code impostano `CIAO_GUI_LOG_DIR`; il fallback ricava `native/logs` dalla posizione dell'eseguibile Cargo. Per Android e iOS i log runtime del dispositivo restano nei rispettivi sistemi nativi (Logcat e console Xcode); eventuali log esportati per l'analisi vanno conservati in `android/logs` e `ios/logs`.

Gli script e le configurazioni desktop impostano `CIAO_GUI_LOG_DIR`; il logger usa inoltre la directory `native/logs` come fallback per gli eseguibili desktop Cargo e per il bundle macOS. Gli script Web salvano i log backend in `{host}/web/logs`. Android salva i logcat diagnostici esportati in `android/logs`; iOS salva il log di build Xcode e i file diagnostici temporanei in `ios/logs`. La propagazione e la scrivibilità devono essere provate sui rispettivi host.

### Interventi da eseguire

- censire tutti i punti d'ingresso che compilano o avviano l'app: script per piattaforma, task VS Code, configurazioni debugger, helper Android/iOS e comandi Cargo documentati;
- configurare e verificare rust-analyzer/Flycheck: il launcher VS Code deve impostare `CARGO_TARGET_DIR` per l'host e `rust-analyzer.cargo.targetDir: true` deve confinare controlli, build script e proc-macro in `{host}/native/cargo/rust-analyzer`, senza ricreare `Ciao-GUI/target`;
- garantire che ogni build usi la directory esterna corretta, senza ricadere silenziosamente in `<repository>/target`; la struttura definitiva è `linux/`, `windows/`, `macos/`, `android/`, `ios/`, con `web/` sotto l'host compilatore;
- definire una regola unica e verificabile per la directory dei log, distinta per host e target, senza dedurla in modo fragile dal percorso dell'eseguibile;
- passare esplicitamente la directory prevista al processo (ad esempio tramite `CIAO_GUI_LOG_DIR`) e verificare che sia effettivamente applicata;
- separare Linux, Windows, macOS, Android e iOS, mantenendo distinti anche i componenti quando condividono lo stesso host; Android non deve stare sotto Linux e iOS non deve stare sotto macOS;
- verificare i permessi e la scrivibilità delle directory, in particolare per bundle e sandbox iOS, senza tentare di scrivere in directory di sola lettura;
- aggiornare documentazione e task in modo che percorsi dichiarati, output reali e log coincidano;
- verificare gli eseguibili desktop, il bundle macOS, gli APK Android e gli output Xcode iOS; per iPhone Release verificare anche `.xcarchive` e `.ipa` nelle rispettive directory esterne;
- avviare VS Code tramite il launcher su Linux, Windows e macOS, verificare la destinazione effettiva di rust-analyzer/Flycheck e accertare che `Ciao-GUI/target` non venga ricreato;
- decidere come gestire i vecchi file già presenti in `Ciao-GUI/target/logs`, senza cancellarli automaticamente.

### Criteri di chiusura

La voce potrà essere chiusa solo dopo aver eseguito almeno una build e un avvio per ciascun target supportato, verificando il percorso effettivo riportato dal logger e la presenza del file nella directory prevista. Va inoltre verificato che due target diversi non scrivano nella stessa cartella e che nessun avvio ufficiale ricrei output nel `target` interno al repository.



## Linux Native — inizializzazione XDG application ID prima della piattaforma Slint

| Campo | Valore |
|---|---|
| Stato | **Aperto — DA SISTEMARE; causa da approfondire** |
| Priorità | Bassa — non blocca l'avvio dell'applicazione |
| Ambito | Avvio Native Linux, in particolare KDE/Wayland e impostazione dell'XDG application ID |
| Segnalazione | 19 dicembre 2026 |

### Problema osservato

Durante l'avvio dell'applicazione su Kubuntu, sia in Debug sia in Release, il log registra il warning:

```text
Impostazione dell'XDG application ID fallita: No default Slint platform was selected, and no Slint platform was initialized
```

La finestra Slint viene comunque creata, l'applicazione funziona e il ciclo eventi termina regolarmente. Il warning non ha quindi impedito l'esecuzione nei test effettuati, ma indica che il tentativo di impostare l'XDG application ID avviene quando la piattaforma Slint non risulta ancora inizializzata o selezionata.

### Decisione

Non approfondire né correggere questo comportamento nell'ambito della verifica corrente delle directory di build e dei log. Mantenere la voce aperta nel registro DA SISTEMARE, senza considerare il warning risolto o innocuo a livello di integrazione desktop.

### Verifiche da eseguire quando la voce verrà ripresa

- esaminare l'ordine di inizializzazione della piattaforma Slint e del codice che imposta l'XDG application ID;
- verificare il comportamento con i backend grafici effettivamente supportati e con KDE/Wayland;
- individuare il punto corretto in cui impostare l'identificativo senza richiedere una piattaforma Slint non ancora inizializzata;
- verificare che l'icona e l'associazione della finestra con la desktop entry continuino a funzionare;
- ripetere le prove in Debug e Release e accertare che il warning non venga più emesso.

## Linux Web — conservazione dei log Trunk e artefatti interni

| Campo | Valore |
|---|---|
| Stato | **Completata — Debug e Release verificate il 19 dicembre 2026** |
| Priorità | Risolta |
| Ambito | `scripts/webOS-run.sh`, Web Debug e Release su Kubuntu/Linux |
| Segnalazione | 19 dicembre 2026 |
| Verifica finale | 19 dicembre 2026 |

### Intervento presente

Lo script `scripts/webOS-run.sh` crea la directory esterna dei log e conserva l'output combinato stdout/stderr di Trunk, mantenendolo visibile nel terminale, in due file distinti:

- `build/Ciao-GUI-build/linux/web/logs/trunk-debug.log`
- `build/Ciao-GUI-build/linux/web/logs/trunk-release.log`

Ogni avvio azzera il solo log del profilo avviato. Il backend Google Drive continua a usare il proprio file di log.

### Verifiche completate

Il 19 dicembre 2026 sono state completate con esito positivo le prove Web Debug e Release su Kubuntu/Linux:

- Trunk Debug e Release sono terminati con successo;
- i log `trunk-debug.log` e `trunk-release.log` sono stati conservati e controllati;
- i log non hanno evidenziato errori nelle verifiche effettuate;
- gli artefatti sono stati prodotti nella directory esterna `build/Ciao-GUI-build/linux/web/dist`;
- il backend Google Drive è stato avviato su `127.0.0.1:8081` e il relativo log è stato conservato;
- la directory `Ciao-GUI/dist` non è stata creata.

Questa verifica chiude esclusivamente la voce Linux Web. Non chiude le attività di logging Web Windows o Native desktop, che restano tracciate separatamente nella sezione [Logging build](#logging-build--lacune-individuate-nella-verifica-multipiattaforma).

## Logging build — lacune individuate nella verifica multipiattaforma

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE** |
| Priorità | Alta — completare la tracciabilità delle build |
| Ambito | Web Windows e build Native desktop Linux/Windows/macOS; verifica dei log su entrambi |
| Segnalazione | 19 dicembre 2026 |
| Branch di riferimento | `fix/log-directory-structure` |

### Attività ancora DA SISTEMARE

1. **DA SISTEMARE — Web Windows:** modificare `scripts/webOS-run.ps1` affinché conservi stdout e stderr di Trunk in log distinti per Debug e Release, nella directory esterna `windows/web/logs`, mantenendo contemporaneamente l'output visibile nel terminale e preservando il codice di uscita del processo.
2. **DA SISTEMARE — Native desktop Linux, Windows e macOS:** implementare la conservazione dell'output delle compilazioni Cargo in log distinti Debug e Release, nelle rispettive directory esterne `{host}/native/logs`. L'output deve restare visibile nel terminale e stdout/stderr devono essere registrati nei file.
3. **DA SISTEMARE — verifica multipiattaforma dei log:** dopo l'implementazione, esaminare i log Debug e Release di Web Windows e Native desktop Linux/Windows/macOS. Controllare il contenuto effettivo, gli errori, il percorso di destinazione e la corrispondenza tra esito del comando e log; non è sufficiente verificare che i file esistano.

### Componenti già verificati — non da ripetere

- **Linux Web:** Debug e Release concluse con successo. I log `linux/web/logs/trunk-debug.log` e `trunk-release.log` riportano il completamento positivo di Trunk; la distribuzione è stata verificata in `linux/web/dist`. Queste prove sono concluse e non devono essere ripetute per chiudere questa voce.
- **Android:** logging complessivo e logging separato per fase verificati il 19 dicembre 2026. Il launcher conserva l'esecuzione in `android/logs/run-<timestamp>-<pid>.log` e le fasi nei file `rust-debug.log`, `gradle-debug.log`, `rust-release.log` e `gradle-release.log`. Sono stati controllati contenuto e dimensioni di tutti e quattro: Rust Debug e Release riportano rispettivamente `Finished dev profile` e `Finished release profile`; Gradle Debug e Release riportano `BUILD SUCCESSFUL`. Le installazioni APK Debug/Release risultano riuscite. Il warning SDK XML resta tracciato separatamente e non ha bloccato le build. Non sono necessarie altre build Android per questa voce.

### Criteri di chiusura

La voce potrà essere chiusa soltanto dopo aver completato tutte e tre le attività ancora DA SISTEMARE e verificato i log Debug e Release di Web Windows e Native desktop Linux/Windows/macOS, controllandone contenuto, errori e percorso effettivo. **Android e Linux Web sono già verificati: le relative prove non devono essere ripetute.**

## Android — warning SDK XML e libreria nativa non strip-ata

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE** |
| Priorità | Bassa — non bloccante per la build |
| Ambito | Build Android Debug e Release su Kubuntu/Linux |
| Segnalazione | 19 dicembre 2026 |

### Avvisi osservati

Durante le build Android Debug e Release entrambe concluse con successo e APK installato sull'emulatore, sono comparsi due avvisi che non hanno impedito compilazione, packaging o installazione:

1. **Incompatibilità nella lettura SDK XML:** gli strumenti di build dichiarano di supportare SDK XML fino alla versione 3, ma hanno incontrato un file di versione 4. Il messaggio suggerisce un disallineamento tra le versioni di Android Studio, command-line tools e/o componenti SDK installati.
2. **Libreria nativa non strip-ata:** durante il packaging Gradle non è riuscito a eseguire lo strip di `libciao_gui_native.so` e ha incluso la libreria così com'era nell'APK. La build è proseguita regolarmente.

### Interventi da eseguire

- rilevare le versioni effettive di Android Studio, Android SDK Command-line Tools, Build Tools, NDK e Gradle;
- individuare quale componente SDK produce o legge il file XML versione 4 e verificare la compatibilità delle versioni installate;
- diagnosticare perché lo strip di `libciao_gui_native.so` non riesce, acquisendo il dettaglio con l'output Gradle diagnostico;
- verificare se la libreria richiede una configurazione specifica di strip o se l'inclusione non strip-ata è intenzionale e accettabile;
- dopo eventuali correzioni, ripetere Debug e Release e verificare che gli avvisi siano eliminati oppure documentati con una motivazione tecnica.

Non classificare questi avvisi come errori bloccanti: le build Android Debug e Release del 19 dicembre 2026 sono terminate con successo e gli APK sono stati installati sull'emulatore. La voce resta aperta fino alla diagnosi e alla decisione documentata.



## Workspace VS Code — verifica della task aggregativa 22

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — test locale da eseguire** |
| Priorità | Normale — verifica necessaria prima di considerare consolidata la task |
| Ambito | Task VS Code `22 CONTROL - Verifica test e check Rust`, su Kubuntu/Linux |
| Segnalazione | 20 dicembre 2026 |

### Attività da eseguire

Dopo il pull del branch `feature/project-workspace-structure`, eseguire manualmente da VS Code la task:

`22 CONTROL - Verifica test e check Rust`

La task deve essere verificata come aggregazione completa delle seguenti attività:

1. test di `ciao-core`;
2. check di compilazione Native;
3. test del package Native;
4. test del backend Web.

Registrare l'output completo e verificare che:
- tutte e quattro le attività vengano effettivamente avviate nell'ordine previsto;
- un errore in una delle attività venga propagato e renda fallita la task aggregativa;
- l'esito finale corrisponda agli esiti dei singoli comandi;
- non venga presentata come verifica di modularizzazione: la task controlla test e compilazione, non effettua refactoring.

### Criterio di chiusura

Chiudere questa voce soltanto dopo aver eseguito la task 22 su Kubuntu e averne verificato l'output completo. Fino ad allora la task è aggiornata nel repository ma non ancora collaudata localmente.


## Workspace VS Code — avvio automatico della preparazione build

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — verifica pratica multipiattaforma da eseguire** |
| Priorità | Normale — parte del completamento dei workspace |
| Ambito | Task `Ciao-GUI: prepara directory build` nei workspace Kubuntu, Windows e macOS |
| Segnalazione | 20 dicembre 2026 |

### Comportamento configurato

La task è definita in `.vscode/tasks.json` con `runOptions.runOn = "folderOpen"` e richiama lo script specifico per il sistema operativo:
- Kubuntu/Linux e macOS: `scripts/setup-build.sh`;
- Windows: `scripts/setup-build.ps1`.

Gli script dichiarano di creare soltanto directory mancanti sotto `build/`, senza eseguire build o run e senza spostare o cancellare contenuti. La presenza della configurazione e l'analisi statica degli script non costituiscono ancora una verifica pratica sui tre sistemi.

### Vincolo di VS Code

L'esecuzione delle task `folderOpen` dipende dall'autorizzazione alle attività automatiche di VS Code e dalla fiducia nel workspace. Nelle versioni recenti l'autorizzazione è disabilitata per impostazione predefinita e viene gestita dall'utente; non va tentato di aggirare questa protezione tramite una modifica del workspace.

### Verifiche da eseguire

- su Kubuntu, aprire il file workspace versionato e autorizzare le attività automatiche quando VS Code lo richiede;
- verificare che la task parta all'apertura e che vengano create le directory previste sotto `build/`;
- ripetere la verifica su Windows e macOS, usando i rispettivi workspace e script;
- predisporre prima del test alcuni file di prova nelle directory già esistenti e verificare che contenuti e file non vengano modificati, spostati o cancellati;
- verificare il comportamento in presenza di un percorso `build` o di una sottodirectory non valido/a, assicurandosi che lo script si arresti senza alterare dati;
- registrare separatamente l'esito per ciascun sistema operativo.

### Criterio di chiusura

Chiudere la voce soltanto dopo le verifiche pratiche su Kubuntu, Windows e macOS. Fino ad allora l'inizializzazione automatica è configurata ma non certificata.

## Audit strutturale della modularizzazione — concentrazione dei componenti Cloud Native e Web

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE — prima tranche di test aggiunta; esecuzione e copertura completa ancora da verificare** |
| Priorità | Prima baseline in corso; nessuna estrazione di moduli finché i test caratterizzanti non sono completi e superati |
| Ambito | \`sources/apps/native/src/cloud/mod.rs\` e confine tra OAuth, provider Google Drive e adattatori di piattaforma |
| Rilevazione | 19 dicembre 2026 |
| Branch esaminato | \`feature/project-workspace-structure\` |

### Evidenza

Il crate Native mantiene separati i moduli applicativi Ciao, Indovinello e To Do. Il flusso To Do è a sua volta suddiviso in azioni, navigazione, messaggi, storage, trasferimento locale, vista e collegamento Cloud.

Il provider Cloud costituisce invece un unico file \`sources/apps/native/src/cloud/mod.rs\` di circa 34 KB. Nello stesso modulo convivono:
- client HTTP e operazioni Google Drive;
- costruzione e gestione del flusso OAuth;
- lettura della configurazione e delle credenziali;
- access token e refresh token;
- persistenza del refresh token nel portachiavi desktop/iOS;
- integrazione con Google Play Services tramite il modulo Android;
- callback HTTP locale e apertura browser per OAuth desktop;
- codice specifico iOS e chiamate al Portachiavi iOS;
- retry Android dopo HTTP 401.

Le condizioni \`cfg(target_os = ...)\` isolano diversi percorsi di compilazione, ma non eliminano la concentrazione di responsabilità nel singolo modulo. Questa è un'osservazione strutturale del sorgente, non la prova di un malfunzionamento.

### Ulteriore evidenza — backend Web

Anche il backend \`sources/apps/web-server/src/main.rs\` concentra in un unico file di circa 21 KB il listener TCP, il parsing HTTP, i controlli di origine/anti-CSRF, la lettura delle credenziali, il portachiavi, lo scambio e rinnovo OAuth, gli endpoint applicativi e le operazioni Google Drive.

Il package Cargo separa correttamente il backend dal frontend WASM e dal crate di dominio, ma all'interno del backend le responsabilità HTTP, OAuth, configurazione e provider Drive non sono ancora organizzate in moduli distinti. Anche questo è un rilievo di manutenibilità, non un difetto runtime dimostrato.

### Proposta architetturale da valutare

La concentrazione delle responsabilità è stata registrata come rilievo **DA SISTEMARE**. La modularizzazione è stata considerata una buona idea da approfondire e per questo è stata preparata una proposta tecnica nel [Piano di modularizzazione dei provider Google Drive](../architecture/cloud-modularization-plan.md). La proposta non costituisce una decisione di includere il refactoring tra gli obiettivi o i criteri di completamento di questo branch. La suddivisione ipotizzata comprende:
- protocollo/provider Google Drive e operazioni sui file;
- flusso OAuth e rinnovo dei token;
- configurazione e conservazione delle credenziali;
- adattatori desktop, iOS e Android.

La suddivisione non deve duplicare la logica comune, cambiare il comportamento OAuth, alterare i nomi/servizi del Portachiavi o modificare le condizioni di retry. Le API interne e la matrice \`cfg\` sono definite nel piano; i test caratterizzanti devono precedere le estrazioni e le verifiche/build devono accompagnare ogni fase.

### Stato dell'audit

L'audit statico è stato completato per il perimetro descritto. Il rilievo resta **DA SISTEMARE** perché il refactoring modulare non è ancora iniziato. Sono stati aggiunti test caratterizzanti e isolate due funzioni pure di supporto; non è stata modificata intenzionalmente la logica applicativa. La mappa dei moduli è stata aggiornata e il piano di intervento è definito; l'implementazione dovrà seguire la sequenza e i criteri di verifica riportati sotto.

### Avanzamento — baseline dei test

È stata aggiunta una prima tranche di test caratterizzanti nei sorgenti Native e Web, senza chiamate Google reali e senza accesso al portachiavi:
- Native: selezione backup, escape query Drive, vettore PKCE S256, formattazione errore OAuth, parsing e validazione state del callback desktop, risposta callback no-store.
- Web: selezione backup, health prima del controllo Origin, rifiuto Origin non autorizzato, preflight CORS, intestazione anti-CSRF, limite body 1 MiB e risposta 404 con no-store/CORS.

Sono stati aggiunti i task VS Code 24 (test Cloud Native) e 25 (test Cloud Web); il task 22 li esegue ora in sequenza insieme ai test ciao-core e al check Native.

**Verifica locale — 20 dicembre 2026:**

- `ciao-core`: **21/21 test superati**.
- Native: **10/10 test superati**, inclusi 8 test Cloud e 2 test di storage To Do. Il test `drive_query_values_escape_backslashes_and_quotes` è passato dopo la correzione del fixture pubblicata nel commit `fab2c9586868dd8e301d1f188f6a1acf74566751`.
- Web backend: **7/7 test superati**.
- `cargo check --locked -p ciao-gui-native`: completato correttamente.

La prima tranche di baseline è quindi superata. Restano da aggiungere test con trasporto HTTP e storage sostituibili per le operazioni Drive, lo scambio/rinnovo OAuth, `invalid_grant`, il retry Android HTTP 401 e i casi callback iOS. La voce resta **DA SISTEMARE** per la copertura ancora mancante; non dichiarare completata l'intera baseline.


La struttura prevista dal piano è:

- **Native**: `cloud/client.rs`, `cloud/gdrive.rs`, `cloud/credentials.rs`, `cloud/oauth/mod.rs`, `cloud/oauth/desktop.rs` e `cloud/oauth/ios.rs`, mantenendo `cloud/mod.rs` come facciata pubblica e preservando l'integrazione Android tramite Google Play Services.
- **Web backend**: `config.rs`, `credentials.rs`, `oauth.rs`, `gdrive.rs`, `api.rs` e i moduli `http/{mod.rs,request.rs,routes.rs,response.rs}`, lasciando a `main.rs` il bootstrap e l'avvio del server.

L'estrazione deve mantenere invariati i contratti pubblici e HTTP, il comportamento OAuth/PKCE e refresh token, la gestione del Portachiavi, i percorsi specifici desktop/iOS/Android, il retry Android HTTP 401 e i controlli Origin/anti-CSRF del backend Web. Non introdurre dipendenze né un crate condiviso artificiale Native/Web.

**Sequenza obbligatoria:** predisporre prima test caratterizzanti con HTTP e storage sostituibili; poi estrarre i moduli in commit piccoli e compilabili; infine eseguire i controlli e le build per tutti i target coinvolti. Non usare credenziali reali o chiamate live a Google nei test automatici.

**Criterio di chiusura del rilievo DA SISTEMARE:** la voce potrà essere chiusa soltanto se verrà deliberato e realizzato un intervento di modularizzazione, con test e verifiche adeguati. Questo criterio riguarda il rilievo architetturale, non la chiusura del branch `feature/project-workspace-structure`.


## Audit strutturale — duplicazione della normalizzazione dei nomi To Do nelle interfacce

| Campo | Valore |
|---|---|
| Stato | **Aperto — rilievo statico; comportamento corrente coperto dai test di dominio** |
| Priorità | Bassa — manutenibilità e rischio di divergenza |
| Ambito | \`ciao-core/src/todo.rs\`, \`apps/native/src/todo/view.rs\`, \`apps/web/src/todo/view.rs\` |
| Rilevazione | 19 dicembre 2026 |

### Evidenza

Il dominio \`ciao-core\` applica la regola di confronto dei duplicati con \`trim().to_lowercase()\` nella funzione privata \`todo_duplicate_key\`. La stessa trasformazione è reimplementata nelle viste Native e Web per individuare e selezionare il gruppo o l'attività già esistente dopo un tentativo duplicato.

Le tre implementazioni coincidono nel codice esaminato, ma la regola è mantenuta in tre punti. Una futura modifica della normalizzazione nel dominio potrebbe quindi non riflettersi nelle due interfacce.

### Intervento da valutare

Valutare un'API di dominio condivisa per normalizzare o confrontare nomi e testi To Do, oppure un'operazione che restituisca l'identificativo dell'elemento duplicato. Native e Web dovrebbero riutilizzare tale API senza conoscere una seconda copia della regola.

La modifica deve preservare il testo visualizzato, il confronto senza distinzione tra maiuscole/minuscole e la rimozione degli spazi esterni. Aggiungere test unitari mirati e verificare entrambe le interfacce.

Non modificare la regola finché non è stata scelta l'API più semplice: il rilievo riguarda la duplicazione della responsabilità, non un errore funzionale dimostrato.


## Audit strutturale — generazione degli identificativi To Do dipendente dal target dentro ciao-core

| Campo | Valore |
|---|---|
| Stato | **Aperto — scelta architetturale da valutare; nessun difetto runtime dimostrato** |
| Priorità | Bassa — confine del dominio |
| Ambito | \`sources/crates/ciao-core/src/todo.rs\`, generazione degli ID dell'archivio |
| Rilevazione | 19 dicembre 2026 |

### Evidenza

Il crate \`ciao-core\` genera gli identificativi di gruppi e attività al proprio interno. La funzione privata \`new_id()\` usa \`SystemTime\` sui target non WASM e \`js_sys::Date::now()\` più \`js_sys::Math::random()\` su \`wasm32\`.

La compilazione condizionale consente al crate condiviso di funzionare sia su Native sia su Web, ma il dominio incorpora una scelta di generazione legata all'ambiente di esecuzione. Il manifest riflette questa scelta con una dipendenza \`js-sys\` limitata a WASM.

### Valutazione

Valutare se mantenere questa soluzione, esplicitamente documentata, oppure spostare la generazione degli ID negli adattatori e passarli al dominio tramite un'interfaccia/iniezione. La decisione deve considerare:
- unicità e collisioni tra archivi e dispositivi;
- test deterministici;
- semplicità dell'API \`TodoArchive\`;
- disponibilità di una sorgente di entropia affidabile su tutti i target;
- compatibilità con gli archivi JSON già salvati.

Non modificare la generazione degli ID durante il solo audit statico. Il rilievo è una valutazione del confine architetturale, non una vulnerabilità o un malfunzionamento dimostrato.


### Piano di intervento definito

La proposta tecnica è stata formalizzata in [Piano di modularizzazione dei provider Google Drive](../architecture/cloud-modularization-plan.md).

Decisioni di progettazione:
- mantenere separate le implementazioni Native e Web nella prima fase; nessun crate condiviso artificiale;
- mantenere invariata la facciata \`cloud\` usata dall'interfaccia Native;
- isolare client HTTP, operazioni Drive, credenziali e flussi OAuth Native, con adattatori desktop/iOS e delega Android a Google Play Services;
- separare bootstrap, configurazione, credenziali, OAuth, Drive, use case API e trasporto HTTP nel backend Web;
- non sostituire il server HTTP manuale né introdurre dipendenze in questo intervento.

**Copertura test rilevata:** i due file principali esaminati non contengono test inline (\`#[cfg(test)]\`). Prima del refactoring servono test caratterizzanti con trasporto HTTP e storage sostituibili, senza chiamate Google reali.

**Stato:** progettazione completata; implementazione non iniziata. Il primo intervento dovrà essere la baseline di test, seguito da estrazioni in commit piccoli e compilabili.
