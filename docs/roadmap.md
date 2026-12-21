# Roadmap e obiettivi futuri

**Scopo:** offrire una vista sintetica delle direzioni di lavoro conosciute e, in questa fase del branch, una tabella di marcia operativa distinta per ciascun host. La roadmap non sostituisce il registro operativo: per sintomi, criteri di chiusura e verifiche da eseguire, la fonte canonica è [Problemi noti e debito tecnico](operations/known-issues.md).

Le priorità qui riportate sono un ordinamento indicativo ricavato dalle attività già registrate, non una promessa di rilascio o una scadenza.

## Stato attuale del progetto

Ciao-GUI è una applicazione multipiattaforma con interfaccia Native Slint e interfaccia Web Leptos/WASM. Le funzionalità di dominio Ciao, Indovinello e To Do sono condivise nei crate Rust. La persistenza locale è distinta per installazione Native e origine Web; Google Drive fornisce un trasferimento manuale del backup, non una sincronizzazione automatica.

La prima tranche del layout responsive Native, l'icona desktop comune e il miglioramento del dimensionamento dei MessageBox sono integrati nel progetto. Le verifiche grafiche del MessageBox risultano completate sui cinque target Native. Le integrazioni Google Drive e le verifiche responsive hanno ancora differenze di copertura tra piattaforme: consultare le rispettive guide e il registro problemi. La regressione della scrollbar To Do su iPhone con due o più gruppi è stata corretta nella PR #15, integrata nel progetto e provata manualmente dall'utente.

## Tabella di marcia operativa per host

**Regole della fase corrente**
- La fase CONTROLLO su Kubuntu è conclusa; sono state completate anche le verifiche pratiche Native Debug e Release previste per la build/run Linux.
- Non ripetere le verifiche già registrate; proseguire con la prossima attività assegnata all'host, senza avviare task non previste.
- La task `22 CONTROL - Verifica test e check Rust` è stata completata su Windows il 20 dicembre 2026: 38 test superati e `cargo check` Native positivo. Non ripeterla su Windows; l'esito non certifica automaticamente gli altri host.
- La task `23 CONTROL - Controllo ambiente` è non invasiva: controlla prerequisiti e integrità senza installare, aggiornare o riparare componenti.
- Non attribuire a un host una verifica che non sia stata eseguita e confermata su quell'host.
- Le task 20, 21, 24 e 25 sono componenti della task aggregata 22; non vanno rilanciate separatamente per ripetere la stessa baseline.

### Windows — host corrente quando si lavora nella VM Windows

**Repository locale:** `C:\Users\Davide\Desktop\repos\Ciao-GUI`  
**Target assegnati:** Native desktop Windows e Web (client + backend locale). Windows non è host di build Android o iOS.

| Ordine | Task / controllo | Stato registrato | Indicazione |
|---|---|---|---|
| 1 | `20 CONTROL - Test ciao-core` | **Completata su Windows: 21 passed, 0 failed (20 dicembre 2026)** | Esito registrato; non ripetere. |
| 2 | `21 CONTROL - Check ciao-gui-native` | **Completata su Windows: check riuscito (20 dicembre 2026)** | Esito registrato; non ripetere. |
| 3 | `22 CONTROL - Verifica test e check Rust` | **Completata su Windows: 38 test superati, 0 falliti; check Native OK (20 dicembre 2026)** | Baseline aggregata registrata; non ripetere su Windows. |
| 4 | Audit statico workspace, task, launcher e percorsi | Completato su GitHub | Non ripetere l'audit già registrato; resta distinta la prova pratica del launcher sul sistema. |
| 5 | `23 CONTROL - Controllo ambiente` | **Completata su Windows: 19 OK, 0 errori, 2 avvisi (20 dicembre 2026)** | Controllo non distruttivo concluso. Avvisi: DISM/SFC richiedono PowerShell amministratore; `cl.exe`/`link.exe` assenti dal PATH della sessione, pur con MSVC e Windows SDK presenti. `rustup` 1.29.4 disponibile ma non aggiornato. |
| 6 | Controlli statici residui specifici Windows | Da valutare solo se emerge una discrepanza | Nessuna task nuova va inventata: usare esclusivamente etichette presenti in `.vscode/tasks.json`. |

**Fuori perimetro Windows:** build Android e iOS. Android è assegnato a Kubuntu/Linux; iOS a macOS/Xcode.

### Kubuntu / Linux

**Repository locale Kubuntu:** `/home/davide/My_Workspace/repos/Ciao-GUI` (clone indipendente).  
**Target assegnati:** Native desktop Linux, Web (client + backend locale) e Android.

| Ordine | Task / controllo | Stato registrato | Indicazione |
|---|---|---|---|
| 1 | Struttura locale `build/` e directory di output | Verificata su Kubuntu | Non ripetere la semplice verifica di creazione/inizializzazione già completata. |
| 2 | Audit statico workspace, task, launcher e percorsi | Completato su GitHub | Non ripetere l'audit già registrato. |
| 3 | `22 CONTROL - Verifica test e check Rust` | Baseline eseguita; host da non presumere se non indicato nel rapporto originale | Non ripetere la task aggregata nella fase corrente. |
| 4 | `23 CONTROL - Controllo ambiente` | **Completata su Kubuntu: 30 OK, 0 avvisi, 0 errori (21 dicembre 2026)** | Controllo non distruttivo concluso; prerequisiti e integrità verificati. |
| 5 | `01 RUN - Desktop Debug` e `02 RUN - Desktop Release` | **Completate su Kubuntu il 21 dicembre 2026** | Entrambi i profili compilati ed eseguiti tramite `scripts/build/linux-native-cargo.sh`; finestre Slint create, ciclo eventi terminato regolarmente, Cargo OK. Eseguibili in `build/linux/native/cargo/debug/ciao-gui` e `build/linux/native/cargo/release/ciao-gui`. |
| 6 | UI E2E Native Desktop e Android AVD | **Completati il 21 dicembre 2026** | Desktop Slint e Android su `Medium_Phone_API_37.0`: navigazione, moduli, Indovinello vinto in 7 tentativi, CRUD To Do, completamento/riapertura e persistenza dopo riavvio. Entrambi `PASS=1 FAIL=0 BLOCKED=0 SKIP=0`. Esiti dettagliati in `operations/known-issues.md`; non ripetere. |
| 7 | UI E2E Web Playwright | **Completato su Kubuntu il 21 dicembre 2026** | 15 controlli browser PASS; apertura/navigazione, Ciao, CRUD To Do, IndexedDB dopo reload, import/export JSON, eliminazioni persistenti e zero errori JavaScript. `PASS=1 FAIL=0 BLOCKED=0 SKIP=0` (3.653 s). Report in `build/linux/test-reports/`; non ripetere. |

**Fuori perimetro Kubuntu:** build iOS. Android è assegnato a questo host.

### macOS

**Repository locale:** clone indipendente nella VM macOS, sincronizzato con `Dave2K/Ciao-GUI` tramite Git.  
**Target assegnati:** Native desktop macOS, iOS tramite Xcode e Web frontend. Il backend Google Drive Web non è avviato dallo script macOS attuale.

| Ordine | Task / controllo | Stato registrato | Indicazione |
|---|---|---|---|
| 1 | Audit statico workspace, task, launcher e percorsi | Completato su GitHub | Non ripetere l'audit già registrato. |
| 2 | `22 CONTROL - Verifica test e check Rust` | Baseline eseguita; esecuzione specifica macOS non attestata | Non ripetere la task aggregata nella fase corrente. |
| 3 | `23 CONTROL - Controllo ambiente` | **Completata su macOS: esito OK (20 dicembre 2026)** | Controllo non invasivo concluso; esito confermato dall'utente. |
| 4 | Verifica statica dei riferimenti Xcode/iOS e dei launcher macOS | Configurazioni e percorsi già inclusi nell'audit statico | Non lanciare Xcode o build iOS in questa fase CONTROLLO. |

**Fuori perimetro macOS:** build Android. iOS è assegnato esclusivamente a macOS/Xcode.

### Regola di avanzamento tra host

La tabella dell'host attivo determina il prossimo controllo. Quando si cambia sistema, si passa alla tabella di quel sistema senza trasferire automaticamente gli esiti di build, test runtime o controlli d'ambiente da un host all'altro. Ogni esito va registrato indicando host, task esatta, data e risultato. Le task già completate non si ripetono solo per uniformare le tabelle.

## Priorità operative successive — Windows, macOS e iOS

Dopo il completamento della fase Android, la priorità passa ai test automatici su Windows, macOS e iOS. Gli esiti Kubuntu non certificano questi target. Le anomalie Android non bloccanti, incluso il warning SDK XML, restano nel backlog e non devono rallentare questa sequenza.

### Backlog Kubuntu/Linux e Android AVD — non bloccante

La tabella seguente conserva le attività e le evidenze della fase Kubuntu/Android; non costituisce la sequenza prioritaria corrente.

| Ordine | Attività | Gravità | Priorità | Azione |
|---:|---|---|---|---|
| 1 | Google Drive Android — bridge AuthorizationClient e rinnovo HTTP 401 | S2 | P2 | Primo strato gateway Java e test JVM Mockito aggiunti su `da-sistemare` (non ancora eseguiti); completare i test del coordinamento Activity per PendingIntent, annullamento, errori Task e timeout. I 3 test Rust host e la prova offline AVD sono già conclusi. Nessun account/token reale. |
| 2 | Native — gestione centralizzata errori/logging | S3 | P2 | Test Rust, write/flush simulati e logger runtime Kubuntu PASS il 21/12; resta verifica visiva MessageBox e conferma pratica dei guasti filesystem. Non ripetere i test superati. |
| 3 | Android — strip libreria nativa Release | S4 | P3 | **TESTATO E VERIFICATO** su AVD Medium_Phone_API_37.0 (x86_64), 21/12: libreria nell'APK stripped e SHA-256 identico allo staging; non ripetere. |
| 4 | Android — warning SDK XML versione 4 | S4 | P4 | Identificare il componente che emette il warning con diagnostica mirata; non ripetere build già riuscite. |

### Attività trasversali non inserite nella sequenza Kubuntu

- **Scrollbar To Do al fine corsa — S3/P2:** attività in “Tutte”, perché il problema è trasversale ai target.
- **Tastiera e focus — S3/P3:** revisione trasversale.
- **Rotazione log, audit dipendenze, multilingua e toolchain su VM pulite — S4/P3–P4:** manutenzione o obiettivi futuri.

Le verifiche già concluse su Kubuntu non vanno ripetute: test backend Web server (36/36), UI E2E Web, UI E2E Native Desktop, UI E2E Android AVD, logging Logcat e test host Android HTTP 401 sono già registrati. I dettagli e gli stati ufficiali restano in [Problemi noti e debito tecnico](operations/known-issues.md).

## Obiettivi di prodotto e valutazioni future

Queste iniziative sono idee o valutazioni già annotate nel repository. Non sono funzionalità implementate né decisioni tecniche definitive.

### Opzioni e impostazioni applicative

Valutare una schermata generale Opzioni/Impostazioni per preferenze applicative e configurazione del logging. L'idea già registrata include abilitazione/disabilitazione, file distinti per sessione, conservazione e rotazione dei file precedenti. Il comportamento dovrà essere progettato prima di modificare il logger attuale.

### Progressive Web App

Valutare la trasformazione della UI Web in PWA: manifest, icone, service worker, caching, comportamento offline, installazione e aggiornamenti. L'eventuale offline mode deve distinguere le funzioni locali da quelle che richiedono backend o Google Drive.

### Pubblicazione Web

Valutare GitHub Pages per il solo frontend statico. Il backend Google Drive attuale ascolta su loopback: non è utilizzabile da un frontend pubblico. La pubblicazione richiede quindi un backend remoto HTTPS, protezione delle credenziali, CORS/origini OAuth coerenti, routing e percorso base. Non pubblicare il Client Secret nel frontend.

### Cloud Browser e provider aggiuntivi

La prova Google Drive attuale è limitata a un singolo archivio JSON gestito nella root del Drive. Dopo il completamento dei flussi OAuth/trasferimento e la stabilizzazione delle integrazioni, valutare un Cloud Browser e un'interfaccia comune per più provider. Non anticipare la navigazione del Drive, il supporto multi-provider o la sincronizzazione automatica come funzionalità già disponibili.

## Obiettivi di qualità e manutenzione

- Mantenere README, guide architetturali, script e manifest allineati.
- Aggiornare il registro problemi quando emerge un comportamento non verificato o una regressione.
- Registrare incidenti e correzioni con evidenze e PR.
- Mantenere la separazione tra sorgenti e directory build esterna per host.
- Non dichiarare una piattaforma supportata o verificata sulla sola base della compilazione.

## Come aggiornare la roadmap

Quando un obiettivo viene implementato, non rimuoverlo semplicemente: aggiornare lo stato con PR/commit e prova effettuata. Quando diventa un problema operativo concreto, registrarne sintomo e verifiche in operations/known-issues.md. Mantenere una sola fonte canonica per i dettagli e usare questa roadmap come riepilogo.
