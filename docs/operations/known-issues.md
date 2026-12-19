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

Il logger Native esiste e scrive su stderr e su un file distinto per avvio; il callback dei MessageBox in `apps/native/src/lib.rs` registra inoltre il testo del dialogo quando viene emesso. È presente anche una funzione Android dedicata a Logcat. Questi elementi non dimostrano ancora un percorso centralizzato e uniforme end-to-end: occorre verificare che ogni errore significativo venga registrato con contesto e dettaglio originale **prima** della presentazione del MessageBox, senza duplicazioni e su tutti i target.

Sono assenti test d'integrazione dedicati al flusso completo. I test automatizzati presenti sono principalmente unitari e non verificano ordine, contenuto, unicità e comportamento in caso di guasto del logging.

### Evidenze rilevate nell'audit del codice

- `apps/native/src/todo/cloud_transfer.rs` registra esplicitamente alcuni errori in `show_cloud_error`; l'apertura del relativo `AppDialog` attiva anche il callback generale di presentazione. Il flusso può quindi registrare due volte lo stesso errore.
- `apps/native/src/logging.rs` scrive su `stderr` e, quando disponibile, su un file per avvio. Gli errori di scrittura/flush del file non vengono restituiti al chiamante: attualmente non è possibile verificare dal chiamante che la registrazione persistente sia riuscita.
- `apps/native/src/android.rs` contiene una scrittura specifica in Logcat per alcuni eventi Android; la sua relazione con il logger comune deve essere resa uniforme e verificabile.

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
| Stato | **Aperto — problema riprodotto su iPhone quando sono presenti due gruppi** |
| Priorità | Da valutare |
| Ambito | Elenco dei Gruppi nella schermata To Do; scrollbar verticale |
| Segnalazione | 19 dicembre 2026 |

### Problema riprodotto

Su iPhone il comportamento della scrollbar dipende dal numero di gruppi presenti:

- con **due gruppi**, in prossimità della fine corsa si presenta un'anomalia;
- con **un solo gruppo**, la scrollbar funziona correttamente.

La verifica precedente su iPhone va quindi precisata: il caso con un solo gruppo è regolare, ma il caso con due gruppi non è risolto.

### Verifiche da eseguire

- riprodurre il caso su iPhone mantenendo due gruppi nell'elenco;
- osservare separatamente trascinamento della scrollbar, scorrimento con gesto e raggiungimento del fondo;
- confrontare il comportamento con un solo gruppo e con più di due gruppi;
- verificare se il problema cambia quando il gruppo selezionato o il contenuto delle attività viene modificato;
- individuare la causa e verificare la correzione su iPhone e sugli altri target Native.

Non considerare la voce risolta finché lo scorrimento fino a entrambi gli estremi non è corretto anche con due o più gruppi.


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

La grafica unica è il PNG canonico `assets/branding/Robot italiano sorridente in primo piano ritagliato.png`. Tutti i target usano la stessa illustrazione; i sistemi mobili mantengono i cataloghi e i ritagli nativi già configurati.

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

I file di log non venivano sempre scritti nella struttura esterna `Ciao-GUI-build`, separata per target e operazione. È stato individuato un log di un'esecuzione **Windows x86_64** nella directory interna al repository:

```text
W:\repos\Ciao-GUI\target\logs\ciao-gui-1797528026233-1456.log
```

Il contenuto del log conferma `sistema=windows | architettura=x86_64`. La destinazione attesa per quell'esecuzione, secondo la struttura documentata, è:

```text
Ciao-GUI-build/windows/native/logs/
```

La presenza del file in `Ciao-GUI/target/logs` indica che quella build/esecuzione ha utilizzato il target directory Cargo predefinito del repository, anziché la directory esterna prevista. La branch `fix/log-directory-structure` aggiorna script, task e configurazioni di build per usare esclusivamente `Ciao-GUI-build`. La verifica pratica deve ancora dimostrare che nessun entry point ricada nel `target` interno al repository.

### Causa tecnica da verificare

Il logger in `apps/native/src/logging.rs` deve usare la directory `logs` dell'operazione/target corrente. Gli script desktop e le configurazioni VS Code impostano `CIAO_GUI_LOG_DIR`; il fallback ricava `native/logs` dalla posizione dell'eseguibile Cargo. Per Android e iOS i log runtime del dispositivo restano nei rispettivi sistemi nativi (Logcat e console Xcode); eventuali log esportati per l'analisi vanno conservati in `android/logs` e `ios/logs`.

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
| Stato | **Aperto — logging corretto nello script; nuova verifica Debug/Release necessaria** |
| Priorità | Alta — completamento della verifica delle directory di build |
| Ambito | `scripts/webOS-run.sh`, Web Debug e Release su Kubuntu/Linux |
| Segnalazione | 19 dicembre 2026 |

### Evidenze precedenti

La precedente esecuzione Web aveva prodotto il log del backend Google Drive e gli artefatti nella directory esterna `Ciao-GUI-build/linux/web/dist`. Non erano però disponibili log persistenti dell'output di Trunk distinti per Debug e Release. Durante il controllo era inoltre stata rilevata la presenza di `Ciao-GUI/target`; la sua origine non è stata identificata e non va attribuita a Trunk senza ulteriori evidenze.

### Intervento pubblicato

Lo script `scripts/webOS-run.sh` crea la directory esterna dei log e conserva l'output combinato stdout/stderr di Trunk, mantenendolo visibile nel terminale, in due file distinti:

- `Ciao-GUI-build/linux/web/logs/trunk-debug.log`
- `Ciao-GUI-build/linux/web/logs/trunk-release.log`

Ogni avvio azzera il solo log del profilo avviato. Il backend Google Drive continua a usare il proprio file `google-drive-server.log`.

### Verifiche ancora necessarie

- eseguire nuovamente Web Debug e Web Release sullo stato aggiornato del branch;
- esaminare entrambi i log Trunk e verificare gli errori effettivi;
- verificare gli artefatti in `Ciao-GUI-build/linux/web/dist`;
- verificare che `Ciao-GUI/dist` non venga creato;
- verificare che `Ciao-GUI/target` non venga creato durante le prove e, se compare, identificare il processo responsabile prima di attribuirne la causa.

Non dichiarare Linux Web Debug/Release completati finché queste verifiche non sono state eseguite.


## Logging build — lacune individuate nella verifica multipiattaforma

| Campo | Valore |
|---|---|
| Stato | **DA SISTEMARE** |
| Priorità | Alta — completare la tracciabilità delle build |
| Ambito | Web Windows, Android e build Native desktop |
| Segnalazione | 19 dicembre 2026 |
| Branch di riferimento | `fix/log-directory-structure` |

### Problemi concreti individuati

1. **Web Windows — output Trunk non conservato:** `scripts/webOS-run.ps1` non registra in file distinti l'output completo di Trunk per Debug e Release. Va allineato al comportamento di `scripts/webOS-run.sh`, mantenendo l'output visibile nel terminale e salvando stdout/stderr nei log esterni `windows/web/logs`.
2. **Android — log globale verificato; log di fase non ancora verificati:** il launcher aggiornato registra l'intera esecuzione in `android/logs/run-<timestamp>-<pid>.log`. I log forniti per le esecuzioni del 19 dicembre 2026 comprendono l'output delle fasi Rust, Gradle e installazione APK. Debug e Release sono terminate con successo e l'installazione di entrambi gli APK è riuscita. Non è invece ancora stata accertata la presenza e la completezza dei quattro file separati `rust-debug.log`, `gradle-debug.log`, `rust-release.log` e `gradle-release.log`.
3. **Native desktop — log persistenti delle build:** gli script impostano `CARGO_TARGET_DIR` e `CIAO_GUI_LOG_DIR`, ma l'output delle compilazioni Cargo non risulta conservato sistematicamente in log Debug e Release distinti. Va definito un comportamento uniforme per Linux, Windows e macOS, con file nella rispettiva directory esterna `{host}/native/logs`.

### Interventi da eseguire

- implementare la conservazione dei log Trunk Debug/Release nello script Web Windows;
- **Android:** controllare, senza ripetere le build già riuscite, quali dei quattro log di fase siano stati effettivamente creati e contengano l'output completo; il log globale è già verificato e costituisce evidenza delle build Debug/Release e delle installazioni riuscite;
- se i log Android separati non esistono o sono incompleti, correggere il logging per fase; ripetere una build soltanto se indispensabile per verificare la correzione;
- implementare la conservazione dei log Cargo delle build Native desktop, separando Debug e Release per host;
- mantenere l'output dei comandi visibile nel terminale e registrare stdout e stderr nei file;
- verificare contenuto, errori e percorso effettivo dei log, senza limitarsi alla loro esistenza;
- aggiornare questa voce e le guide operative soltanto dopo le verifiche effettive.

### Evidenze già acquisite

- **Linux Web:** Debug e Release concluse con successo. I log `linux/web/logs/trunk-debug.log` e `trunk-release.log` riportano il completamento positivo di Trunk; la distribuzione è stata verificata in `linux/web/dist`. Queste prove sono concluse e non devono essere ripetute per chiudere questa voce.
- **Android:** il log globale `android/logs/run-<timestamp>-<pid>.log` è stato letto e verificato; contiene le esecuzioni Debug e Release, l'output Rust e Gradle e le installazioni APK riuscite. I quattro log distinti di fase restano da controllare. Il warning SDK XML è registrato separatamente nella voce dedicata agli avvisi Android e non indica un fallimento delle build.

### Criteri di chiusura

La voce potrà essere chiusa dopo aver verificato i log Debug e Release per Web Windows, Android e Native desktop Linux/Windows/macOS, controllandone contenuto, errori e percorso effettivo. Per Android è sufficiente prima controllare i quattro file di fase già previsti: non va ripetuta una build soltanto per ricontrollare il log globale già acquisito. Le verifiche Linux Web già concluse devono restare registrate come evidenza completata e non essere ripetute.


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
